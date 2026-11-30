---
name: example
description: A template to copy; the harness never loads this folder (see skills/README.md)
---
This file is a template: the harness never loads `skills/example/`, so it never reaches the agent or `/skills`.
skills/README.md explains every part. Copy the folder, rename it and the `name` above (lowercase letters,
digits, and hyphens, the same as the folder), and say in `description` when the skill applies: the agent
reads an unpinned skill only when a request matches its description.

Write the instructions as you would brief a colleague. For example:

- Fixed settings: "For selfish mining in SimBlock, always use 300 nodes, 10 seeds, and gamma measured from
  the runs, never assumed."
- A method: "Validate every new strategy against the closed form before the sweep."
- A tone: "Answer in formal academic English and state every limitation before the conclusion."

Pin a skill to give it whole to the next request (`/skills <name>` in chat, or
`abc-harness ask --skill <name> "..."`). A skill cannot change approval, limits, the approved source snapshot, or the validation check.
