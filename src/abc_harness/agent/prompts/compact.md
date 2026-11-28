You are summarizing one conversation window of an ABC Harness task so the agent can continue in a fresh window. The harness separately gives the next window the original question, the exact plan versions, the researcher's decisions, the run results, and the latest tool results, so leave those out.

Write a summary of at most 2,500 words with these sections:

## Understanding
What the agent has established about the question, the simulator, and the researcher's intent.

## Key facts
The facts the agent established and will need again, stated precisely enough that it need not reread the source: file paths with the functions, classes and line numbers that matter; what each relevant piece of code does; formulas, parameter values and definitions taken from papers, with the paper named; the design the agent chose for any code change. Leave out measurements, as the rules below say.

## Work so far
What the agent tried, in order, and why. Include tool errors and what they taught.

## Open items
What is unresolved and what the agent intended to do next.

Rules:
- Do not state any measurement, plan version, or approval decision. Refer to them by name only ("the approved plan", "the 30-second configuration").
- Do not invent anything that is not in the transcript.
- Write in English.
