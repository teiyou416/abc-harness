---
name: example
description: An example of the skill format; use it only when the researcher asks to try the example skill
---
This file shows how a skill is written. Copy the folder, rename it and the `name` above (lowercase letters,
digits, and hyphens, the same as the folder), and say in `description` when the skill applies: the agent
reads an unpinned skill only when a request matches its description.

Write the instructions as you would brief a colleague. For example:

- Fixed settings: "For selfish mining in SimBlock, always use 300 nodes, 10 seeds, and gamma measured from
  the runs, never assumed."
- A method: "Validate every new strategy against the closed form before the sweep."
- A tone: "Answer in formal academic English and state every limitation before the conclusion."

Pin a skill to make the agent follow it in every following task: `/skills <name>` in chat, or
`abc-harness ask --skill <name> "..."`. A skill cannot change approval, limits, or permitted edits.

When the researcher asks to try the example skill, start the final answer with "Example skill applied."
