"""Skills: the researcher's own instructions, listed for the agent, read on demand, or pinned whole."""

from __future__ import annotations

import json

import pytest
from doubles.fake_runner import FakeRunner
from doubles.scripted_model import ScriptedModel, last_tool_result, text_turn, tool_turn

from abc_harness.agent.loop import run_agent_task
from abc_harness.interfaces.chat import SkillControl, _skills_command, completions
from abc_harness.tools.read_skill import SkillError, load_skills, parse_skill, skill_name, skills_prompt


def write_skill(root, name, description="Use for selfish mining in SimBlock", body="Always use 10 seeds."):
    folder = root / name
    folder.mkdir(parents=True)
    (folder / "SKILL.md").write_text(f"---\nname: {name}\ndescription: {description}\n---\n{body}\n")
    return folder / "SKILL.md"


def test_a_skill_is_read_from_its_front_matter_and_body(tmp_path):
    skill = parse_skill(write_skill(tmp_path, "sm-setup"))
    assert (skill.name, skill.description, skill.body) == ("sm-setup", "Use for selfish mining in SimBlock",
                                                           "Always use 10 seeds.")  # fmt: skip
    assert len(skill.sha256) == 64


@pytest.mark.parametrize(("text", "reason"), [
    ("no front matter", "front matter"),
    ("---\nname: other\ndescription: d\n---\nbody", "must match its folder"),
    ("---\nname: bad\n---\nbody", "description"),
    ("---\nname: bad\ndescription: d\n---\n", "1 to"),
])  # fmt: skip
def test_a_broken_skill_says_what_to_fix(tmp_path, text, reason):
    (tmp_path / "bad").mkdir()
    (tmp_path / "bad" / "SKILL.md").write_text(text)
    with pytest.raises(SkillError, match=reason):
        load_skills(tmp_path)


def test_skill_names_are_accepted_as_a_name_a_file_or_a_path():
    assert {skill_name(t) for t in ("tone", "tone.md", "skills/tone/SKILL.md", "skills/tone/")} == {"tone"}


def test_the_prompt_holds_pinned_skills_whole_and_lists_the_others(tmp_path):
    write_skill(tmp_path, "sm-setup")
    write_skill(tmp_path, "formal-tone", "Use for every answer", "Write formally.")
    text = skills_prompt(load_skills(tmp_path), ["formal-tone"])
    assert "Pinned skill `formal-tone`" in text and "Write formally." in text
    assert "- `sm-setup`: Use for selfish mining in SimBlock" in text and "Always use 10 seeds." not in text
    assert skills_prompt({}, []) == ""


def run(tmp_path, steps, pinned=()):
    model = ScriptedModel(steps)
    result = run_agent_task("Simulate selfish mining.", model, FakeRunner(), lambda q: "", lambda p: ("approve", ""),
                            runs_root=tmp_path / "runs", skills_dir=tmp_path / "skills",
                            pinned_skills=pinned)  # fmt: skip
    return result, model


def test_a_pinned_skill_is_in_every_system_prompt_and_in_the_record(tmp_path):
    write_skill(tmp_path / "skills", "formal-tone", "Use for every answer", "Write formally.")
    result, model = run(tmp_path, [text_turn("Done.")], pinned=["formal-tone"])
    assert all("Write formally." in r["system"] for r in model.requests)
    manifest = json.loads((result.artifact_dir / "manifest.json").read_text())
    assert [(s["name"], s["how"]) for s in manifest["skills"]] == [("formal-tone", "pinned")]
    assert "Skills: `formal-tone` (pinned" in (result.artifact_dir / "report.md").read_text()


def test_the_agent_reads_a_listed_skill_and_the_record_says_so(tmp_path):
    write_skill(tmp_path / "skills", "sm-setup")
    result, model = run(tmp_path, [tool_turn("read_skill", {"name": "sm-setup"}), text_turn("Done.")])
    assert "Always use 10 seeds." not in model.requests[0]["system"] and "`sm-setup`" in model.requests[0]["system"]
    assert "Always use 10 seeds." in str(last_tool_result(model.calls[1])["content"])
    manifest = json.loads((result.artifact_dir / "manifest.json").read_text())
    assert [(s["name"], s["how"]) for s in manifest["skills"]] == [("sm-setup", "read")]


def test_an_unknown_skill_is_a_tool_error_listing_the_real_ones(tmp_path):
    write_skill(tmp_path / "skills", "sm-setup")
    _, model = run(tmp_path, [tool_turn("read_skill", {"name": "nope"}), text_turn("Done.")])
    assert "no skill named 'nope'" in str(last_tool_result(model.calls[1])["content"]) and "sm-setup" in str(last_tool_result(model.calls[1])["content"])


def test_without_skills_the_prompt_has_no_skills_section(tmp_path):
    _, model = run(tmp_path, [text_turn("Done.")])
    assert "researcher's skills" not in model.requests[0]["system"]


def control(tmp_path):
    write_skill(tmp_path, "sm-setup")
    write_skill(tmp_path, "formal-tone", "Use for every answer", "Write formally.")
    return SkillControl(lambda: {n: s.description for n, s in load_skills(tmp_path).items()}, [])


def test_chat_pins_lists_and_unpins_skills(tmp_path):
    skills = control(tmp_path)
    assert "formal-tone" in _skills_command(skills, "") and "*" not in _skills_command(skills, "").split("\n")[1]
    assert _skills_command(skills, "formal-tone.md") == ("formal-tone will be used for your next request. After that "
                                                         "request it turns off; type /skills formal-tone again to "
                                                         "use it again.")  # fmt: skip
    assert skills.pinned == ["formal-tone"] and "* formal-tone" in _skills_command(skills, "")
    assert _skills_command(skills, "nope").startswith("! no skill named nope")
    assert _skills_command(skills, "off sm-setup") == "! not pinned: sm-setup"
    assert _skills_command(skills, "off") == "formal-tone will not be used for your next request."
    assert skills.pinned == []


def test_chat_completes_skill_names_and_off(tmp_path):
    skills = control(tmp_path)
    skills.pinned.append("sm-setup")
    names = [c[0] for c in completions("/skills ", skills=skills)]
    assert set(names) == {"sm-setup", "formal-tone", "off"}
    assert completions("/skills fo", skills=skills)[0][:1] == ("formal-tone",)
    assert completions("/skills off ", skills=skills) == [("sm-setup", "pinned", 0)]


def test_the_example_skill_is_a_valid_template_that_is_never_loaded(tmp_path):
    from pathlib import Path

    assert parse_skill(Path("skills/example/SKILL.md")).name == "example"
    assert "example" not in load_skills(Path("skills"))
    write_skill(tmp_path, "example")
    assert load_skills(tmp_path) == {}
    assert _skills_command(SkillControl(dict, []), "").startswith("No skills yet")


def test_a_pinned_skill_applies_to_the_next_request_only(tmp_path):
    from test_chat import Inputs

    from abc_harness.agent.session import ChatSession
    from abc_harness.interfaces.chat import run_chat

    skills = control(tmp_path / "skills")
    model = ScriptedModel([text_turn("First."), text_turn("Second.")])
    seen = []

    def turn(session, text):
        seen.append(list(skills.pinned))
        return session.run_turn(text, model, FakeRunner(), lambda q: "", lambda p: ("approve", ""),
                                skills_dir=tmp_path / "skills", pinned_skills=list(skills.pinned))  # fmt: skip

    out = []
    run_chat(lambda: ChatSession(tmp_path / "runs"), turn,
             Inputs("/skills formal-tone", "first request", "second request", "/quit"), out.append,
             skills=skills)  # fmt: skip
    assert seen == [["formal-tone"], []]
    assert "Write formally." in model.requests[0]["system"] and "Write formally." not in model.requests[1]["system"]


def test_without_skills_the_model_is_not_offered_read_skill(tmp_path):
    _, model = run(tmp_path, [text_turn("Done.")])
    assert "read_skill" not in model.requests[0]["tools"]
    write_skill(tmp_path / "skills", "sm-setup")
    _, model = run(tmp_path, [text_turn("Done.")])
    assert "read_skill" in model.requests[0]["tools"]
