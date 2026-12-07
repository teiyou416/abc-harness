# Skills

A skill is your own instruction to the agent, kept in `~/.abc/skills/`: a preferred way of running an
experiment, a tone for answers, or settings and a method that must stay fixed. The harness's own rules
stay as they are; a skill adds to them.

Your skills are yours, like your papers, so they live in `~/.abc` with them, never in the harness's
code. This folder holds only this guide and `example/`, a template the harness never loads. The
dashboard's Manage page creates and edits skills too.

## Create a skill

1. Copy the template (from `~/.abc/app/skills/example` once installed) and name the folder after the skill:

   ```bash
   mkdir -p ~/.abc/skills
   cp -r skills/example ~/.abc/skills/fixed-sm-setup
   ```

   The name uses lowercase letters, digits, and hyphens, such as `formal-tone` or `fixed-sm-setup`.

2. Edit `~/.abc/skills/fixed-sm-setup/SKILL.md`. It starts with front matter, then the instructions:

   ```markdown
   ---
   name: fixed-sm-setup
   description: Use for any selfish mining experiment in SimBlock
   ---
   Always use 300 nodes and 10 seeds. Measure gamma from the runs instead of assuming it.
   Validate the strategy against Eyal and Sirer's closed form before the sweep.
   ```

   - `name` must match the folder's name.
   - `description` says **when** the skill applies. The agent sees only this line until it reads the
     skill, so write it as a condition: "Use for any selfish mining experiment in SimBlock" is found;
     "selfish mining notes" may not be.
   - The instructions are what the agent follows, up to 20,000 characters. Write them as you would
     brief a colleague: concrete values, the method, what to avoid.

   Or do both on the dashboard (`uv run abc-harness dashboard`): Manage, Skills, New skill. It checks
   the file before saving it.

3. Check it: run `uv run abc-harness chat` and type `/skills`. The skill appears with its description,
   or the chat says what is wrong with the file.

## Use a skill

| How | What happens |
|---|---|
| Do nothing | Every task lists your skills by name and description. The agent reads one with `read_skill` when your request matches its description. |
| `/skills <name>` in chat, then your request | That request gets the skill whole in the agent's system prompt, so the agent does not have to choose it. It applies to that one request; pin it again for the next. `/skills off` unpins before you send. |
| `uv run abc-harness ask --skill <name> "..."` | The same for one `ask` task. Repeat `--skill` for several. |

Pin a skill when it must be followed, such as a fixed setup or a tone; leave it unpinned when it is a
reference the agent may need.

For example, the agent searches all venues and preprints by default. To have it look in the blockchain
venues first, keep a skill `venues-first` whose description is "Use whenever you search for papers" and
whose instructions say: "Search with venues FC, AFT, and ICBC first; search all venues only when those
give nothing relevant."

## What a skill cannot do

- It cannot change approval, the limits, the approved source snapshot, or the validation check. The
  harness enforces those in code. A skill that asks otherwise is reported to you, not followed.
- It does not enforce itself. Check the plan against your skill when you review it.

## Where it is recorded

Each task's `manifest.json` lists the skills it used, pinned or read, with the SHA-256 of each file,
and `report.md` names them. If you edit a skill later, the hash shows which version a task ran with.
Tuning runs (`abc-harness tune`) load no skills.
