# Development plan

Milestones below record what was demonstrated at the time. Historical commands,
formats and measurements describe those revisions. For current usage see the
[README](../README.md), [specification](project-spec.md) and [open checks](status.md).

## M1: SimBlock execution path without an LLM (done 2026-11-19)

**Acceptance (passed)**

- Approving the plan runs the simulation and prints the task directory (since then, a task folder in a session folder).
- Rejecting the plan exits without starting a container.
- Following the README reproduces the example (since trimmed to install and use; the steps to reproduce a measurement are in [architecture](architecture.md#what-a-task-folder-holds)), and the recalculation script reproduces a run's metrics from saved raw output.
- `make check` and `make test-docker` pass.

## M2: Agent loop plans a SimBlock experiment (done 2026-11-19)

**Acceptance**

- The "Plan approval" row with the scripted model: approval runs, rejection ends the task, a revised plan needs fresh approval and the old version is refused.
- The call limit stops a task under a budget of 2, and secrets stay out of traces.
- `make test-live` passes: the real model drafted a valid plan in 2 calls.
- A real `abc-harness ask` run (task `20261119-122555-5402e5`) planned 2 configurations x 10 seeds, ran 20 SimBlock runs, and wrote a summary whose numbers match the Results table and `scripts/recompute_metric.py`. It used 4 model calls and about 16,000 input tokens.

## M2.5: Context management (done 2026-11-19)

**Acceptance**

- A task with a small soft limit compresses, archives `Window 1` in `history.md`, and continues.
- The task-state block matches the harness records even when the summary contains a wrong number.
- An oversized tool result is cut to its limit; a task that still exceeds the hard limit after compression stops with reason `context`.
- Changing `SOUL.md` or `rules.md` changes the hashes in the manifest.

All four pass in `tests/test_context.py`. `make test-live` also forces one real compression: the real summary kept to its three sections without numbers or versions, and the agent went on to propose a plan in the new window. Prompt caching now serves the system prompt and tools from cache, leaving 2 to 4 uncached input tokens per call.

## M3: BlockSim and simulator selection (done 2026-11-19)

**Acceptance (passed)**

- Simulator integration: the real example ran 10 BlockSim runs in 18 seconds. A seed reproduces a run exactly, and the recalculation script matches the harness.
- Simulator selection, with the real model in `make test-live`: a t90 question chose SimBlock and cited BS-N1; a 40% hash-power question chose BlockSim and cited SB-M3 and SB-N3; a selfish-mining question proposed no plan and cited SB-N1 and BS-N2.

**Notes for the demonstration.** BlockSim has no selfish mining (BS-N2), as expected. `node0_block_share` is the reward-share measurement a selfish-mining study needs once node 0 can run a selfish strategy.

## M4: Literature retrieval (done 2026-11-19)

**Acceptance (passed)**

- Literature retrieval, with the real model and services in `make test-live`: asked to use the published mean Bitcoin block propagation delay, the agent searched, broadened, read the full text of arXiv 1505.05343, and set `Bdelay` to 12.6 s with the quote "the mean was 12.6 seconds"; it also cited Decker and Wattenhofer (P2P 2013) for propagation delay causing forks. The harness found every quote.

**Not verified yet.** The Semantic Scholar path, including its venue names for FC, AFT, and ICBC, has run only against the hand-written fixture. Check it once a key is in `.env`.

## M4.1: Figures (done 2026-11-19)

**Acceptance (passed)**

- With the real model in `make test-live`, the agent found the paper, viewed Figure 1 of arXiv 2007.05614, and read 0.954 ± 0.002 for a point at about 0.954. This is one sample; rerun it when the model or prompt changes.

## M4.2: Papers as PDF (done 2026-11-19)

**Feasibility measurements** (2 CPUs unless noted)

- 17-page arXiv 1311.0243: 80 s, 3.9 GB peak memory; Eq. 8 recognized exactly.
- 19-page arXiv 2007.05614: 343 s with 2 CPUs and 155 s with 8 CPUs, identical output; 4.2 to 4.9 GB. Formula recognition (361 formulas) took most of the time.
- Against arXiv HTML, 96% and 98% of body sentences matched exactly once citation styles were ignored. Table 1 lost its decimal points ("0 370 77"); its cropped image is exact.
- The "flash" tier (text layer only) took 9 s but matched 72% of sentences and recognized no formulas, so it is not used.

**Acceptance (passed offline and with Docker)**

- `tests/test_pdf.py`: supplied PDFs are cited, table quotes are refused, parse failures end the task, parse time is excluded, and the cache is reused. `tests/test_docker.py` parses a hand-written PDF with the real image and checks the timeout cleanup.
- With the real model (2026-11-19 and 2026-11-20): Claude Opus 5.5, Claude Sonnet 5.5, and both DeepSeek models read `thesis/common_anchestor.pdf`. In task `20261119-225238-2fe4d9` (`deepseek-flash`), all 14 citations of the plan came from the supplied paper, the report labelled each quote as machine-recognized, and two were figure readings of its Figure 5. No table value has been cited from a real PDF yet.

## M5: Agent-written code in the task workspace (done 2026-11-19)

**Acceptance (passed)**

- Permitted edits: writes outside the permitted files, before approval, or outside the source tree are refused; a change slipped into the edited source behind the harness's back blocks the run; a failed validation check stops the task before any configuration and the report says why. Docker tests confirm that the sandbox cannot write the source, has no network route, and gets no API key.
- With the real model, real source, and real literature search in `make test-live`, the selfish-mining question now produces a plan instead of a refusal: it permits one file (`Models/Bitcoin/BlockCommit.py`), cites Eyal and Sirer with checked quotes, and validates against their closed form at alpha 0.4 and gamma 0.5 (0.5256 ± 0.02, which a wrong gamma would miss).

**Notes for the demonstration.** The live plan above is a good starting point for the demonstration. The first end-to-end run with the real model was task `20261119-225238-2fe4d9` (`deepseek-flash`, 2026-11-19): it added the L-stubborn attack and a fork-choice rule to BlockSim, passed its validation check (0.4003 against an expected 0.4 ± 0.02, 5 seeds), ran all 8 configurations, and drew the revenue figure.

## M5.1: Working tools (done 2026-11-20)

**Acceptance (passed)**

- Offline tests cover each item: `tests/test_search_files.py`, `test_figures.py`, `test_chat.py`, `test_metrics.py`, and `test_console.py`. `make test-docker` draws a real figure in the plot image.
- Chat with the real model: a second task answered from the first one's results, with 8,052 of 8,380 input tokens served from the prompt cache.
- Custom metrics fixed a real failure: a task that relabelled `orphan_rate` as the attacker's revenue share failed because the unused `t90_ms` could not be computed.
- DeepSeek with real chat tasks (2026-11-19): 88 `deepseek-flash` calls and 61 `deepseek-v4-pro` calls returned thinking, tool calls, and the cache usage fields the cost estimate reads; `deepseek-v4-pro` averaged about 29 s per call.
- The 30-minute limit stopped two paper reproductions (tasks `20261119-231750-318e68` and `20261120-102217-6a74bc`); the second had completed 132 of 216 runs.

## M5.2: Judge (added and done 2026-11-22)

**Acceptance (passed)**

- Offline tests (`tests/test_judge.py`) cover input building, refusal of an unexecuted task, parsing, one retry then `no_verdict`, a timeout recorded as an error, the record, the summary line, the cost prompt, and `/judge` in chat.
- Live (`test_real_judge_tells_an_overstated_answer_from_a_faithful_one`, 2026-11-22): `claude-sonnet-5-5` scored the overstated answer 2 and the faithful one 9, for about $0.007.
- Judge evaluation (`make eval-judge`, `tests/test_judge_eval.py`, 2026-11-23): 26 gold cases in `tests/fixtures/judge/cases.json`, labelled good, bad, or grey; drafted by the agent, reviewed blind by a second agent (21 of 22 agreed; its one change, M1 to grey, was taken), and confirmed by the maintainer. A good case agrees at 6 or more and a bad one at 5 or less, the rubric's own bands; the first threshold, 7 and 4, was set before the rubric was compared and was changed after the first run, then checked with a second judge model. Agreement on the 24 scored cases: claude-sonnet-5-5 23 (the miss was a fixture that carried the original answer's evidence check, since fixed), deepseek-v4-pro 23 (it scored H3 6 while its reason named the fault). deepseek-v4-pro gave no verdict on the longest case: its thinking filled the 4,096-token output cap twice, so the cap is now 16,384 and a cut reply says so; it then scored that case in one call with 9,700 output tokens.
- A real task (`20261121-233655-dc17ae`, judged on a copy): 6/10, faulting a comparison with a paper value the judge cannot see and a break-even claim made with five seeds, for about $0.018. The reason came back in English for a Chinese answer, against the rubric; not fixed yet.

## M5.4: Cloud runner (done 2026-11-25)

**Acceptance (passed)**

- Offline tests: every container kind runs through the fake client with `block_network=True`, the planned CPU and memory, and the task tag; every exit path terminates the task's sandboxes; the spend limit stops a task and keeps partial results; parallel runs keep plan order; no key reaches a sandbox.
- Offline: a plan has no `execution_image`, an old plan.json that has one still loads, and the manifest names the image used and its versions.
- Live: the SimBlock and BlockSim examples give the same raw output on both runners, apart from SimBlock's wall-clock line.
- The tuning tasks run on Modal, and their scores, runtime, and cost go into [tuning](test/tuning.md) next to the Docker baseline.

All four passed. Live equality on 2026-11-25 (SimBlock's wall-clock line and the timestamps inside BlockSim's Excel file apart). Tuning on Modal (`tune-20261125-001238`, C2 rerun in `tune-20261125-011454`): mean score 9.6 as on Docker, $0.51 per task against $0.49. The first Modal run found a stdin buffer limit and the second a sandbox lifetime too short to move a 1.3 GB scratch/; both are fixed and in [gotchas](context/gotchas.md).

## M6: MVP demonstration (dropped 2026-11-25)

The maintainer dropped the standalone MVP demonstration on 2026-11-25. Tuning tasks C1 (BlockSim) and C2 (SimBlock) cover the planned selfish-mining comparison. [Tuning records](test/tuning.md)

## M7: Lightweight harness (done 2026-11-25)

**Acceptance**

- Offline (`make check`, 345 tests): a metric value names its script's hash, and rerunning the script on the saved raw output gives the same value; plans run on simulators defined by TOML files; a selection outside the plan is refused and a recorded run is not repeated; changed edited source is validated again before it runs; a fifth plan is refused; unrun planned runs are `missing`; old tasks still report, judge, and export.
- Live: after step 2, SimBlock and BlockSim gave identical raw output on Modal and Docker (`make test-modal`, `make test-docker`); `make test-modal` (12) and `make test-docker` (11) passed again on the merged steps 3 and 4. The judge eval with the new swapped-values case S10 scored S10 at 0 every time; agreement was 0.92 and 0.84 (floor 0.85), the gap from two cases on the 5/6 boundary.
- Tuning: step 1 (`tune-20261125-135447`) mean 9.6, 0.6 tool errors, $0.43 per task, against 9.6 and $0.51; step 2 (`tune-20261125-145750`, with C1 and C2 from the rerun `tune-20261125-161158`) mean 9.4, 0.2 tool errors, $0.42 per task.
- **Not verified:** a deliberately wrong selfish-mining strategy failing a validation check the agent wrote; the isolated cost of agent-selected pilots. Later tuning exercised steps 3 and 4. [Run record](test/tuning.md#tune-20261125-174625)

## M7.1: Validation check scripts (done 2026-11-25)

**Acceptance.** Offline tests reproduced the old mean-within-tolerance verdict using a script. A script exiting 1 blocked configuration runs and recorded its reason; an old plan loads as legacy. Live scripts subsequently ran in tuning. Testing a deliberately incorrect strategy remains open. [Run record](test/tuning.md#tune-20261125-174625)


### Agent-selected batches and remeasurement

The agent chooses when to run a batch, stop, request a follow-up plan, or analyze selected saved runs. A local Docker comparison replayed the same scripted tool calls on `b9ec89b` and the new implementation. Both ran six SimBlock simulations across two approved fixture plans. The agent changed the metric script for plan B and then revised one B measurement. Final metric values matched. There were 16 metric computations before and 7 after. One run per version took 7.07 s and 5.53 s respectively. Modal timing and live model choices were not measured.

## M8: Experiment index and resuming a chat session (done 2026-12-07)

**Work item 1, experiment index (merged into `dev` 2026-12-06).** Offline (`tests/test_experiment_index.py`): the index is rebuilt from a runs folder holding a kept task with a failed run, a chat reply, a rejected plan, a crashed session without `session.md`, a session without a recorded kind, and a tuning run that does not appear; deleting the index and rebuilding gives the same rows, and deleting a task folder removes its rows; `query_experiments` answers a query over the JSON columns, refuses `INSERT`, `DELETE`, `ATTACH`, pragmas and two statements, and caps rows and time; `sessions/` reads a kept task of another session and refuses `..`, `session.md`, `replies/`, `tuning/` and `.cache/`. **Not verified:** a real model answering from an earlier session's result (acceptance 3).

**Work item 2, resume (merged into `dev` 2026-12-07).** Offline (`tests/test_chat_resume.py`): a session with one kept task and one chat reply is resumed; the session summary names both, the kept task is readable under `previous/<task_id>/`, a new kept task is numbered `02-`, the folder keeps its name, the trace keeps its old events and gets the new ones, and `session.md` keeps the earlier requests word for word with the new ones after them and the right counts; an active session, an `ask` session, a tuning run and a `session.md` without its counts are refused and nothing is written; an `unknown` session resumes and becomes a chat session; a crashed session gets `session.md` from the trace first; `/resume` lists the sessions, and a refused choice leaves the current session open. **Not verified:** resuming a real session with a real model (acceptance 6).

## M9: Dashboard

A local web page that does what `chat` does, next to the terminal: `abc
dashboard` serves it on `127.0.0.1` and opens the browser. Decisions and their
reasons: [dashboard.md](dashboard.md); how it works:
[architecture](architecture.md#dashboard). Four steps, each its own branch:

1. Shared session logic: the terminal's behaviour is unchanged and the
   existing chat tests pass unchanged. Done (`interfaces/common/session_loop.py`).
2. Server and reading: sessions, `session.md`, reports and figures; Host,
   Origin and file guards. Done.
3. Chat in the page: request, live progress, clarification, approve, revise
   and reject, Stop, new and resume, auto mode, model and effort. Done offline.
4. Keys page: per provider key and Modal token, set or not set, default model. Done offline.

**Acceptance**

- Offline (`make check`): `tests/test_dashboard.py` starts the server on a free port with a scripted model
  and a fake runner and drives it over HTTP: a request and its events over SSE, a clarification, approve,
  revise and reject, Stop with a report, one request at a time, a resume refused for a session another
  process holds, keys saved and never returned, a value with a space saving nothing, a wrong `Host`, a
  foreign `Origin`, a non-JSON `POST`, and paths outside the allowlist. Done.
- Live, once per step from step 2: the real page in a browser, with a real
  model, runs a SimBlock task on Docker through clarification, approval and
  report; Stop removes the task's containers and keeps its report; a session
  open in `chat` cannot be resumed from the page; a key saved on the page is
  used by the next task and never appears in a response, the trace or the page.
