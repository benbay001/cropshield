# Crop Disease Triage

A structured triage skill for AI agents. It helps turn messy field observations
and photos into ranked differential hypotheses, low-risk immediate actions, and
a clear decision on whether to escalate to a human agronomist.

## What it does

- Collects the minimum useful context (crop, stage, weather, distribution, inputs).
- Guides systematic observation (leaves, stem, fruit, roots, distribution, pests).
- Produces a ranked differential across fungal, bacterial, viral, pest, nutrient,
  abiotic and genetic causes.
- Shows evidence for and against each hypothesis and states what is missing.
- Suggests immediate low-risk cultural actions only.
- Flags escalation triggers such as rapid spread or suspected regulated pests.

## What it does not do

- It does not give pesticide doses, tank mixes, or application intervals.
- It does not replace a local agronomist, extension officer, or plant-health lab.
- It does not guarantee a diagnosis, yield, or treatment outcome.

## How to use

Invoke the skill when a user describes crop symptoms or shares a field photo.
Ask for the missing context, then follow the output format in `SKILL.md`.

Example prompts:

- "My maize leaves have long grey lesions, what could it be?"
- "Triage this tomato problem before I call the extension officer."
- "Why are the lower leaves of my cassava turning yellow?"

## Contents

- `SKILL.md` — the skill instructions and output format.
- `references/triage-checklist.md` — symptom matrix, crop notes, red flags.
- `examples/example-report.md` — a worked example.

## Requirements

None. No API keys, no external services, no account required.

## Safety

This is a triage aid. Confirm with a local agronomist or plant-health lab before
major interventions. Always follow locally approved product labels and
regulations.

## License

MIT. You may use, modify and redistribute this skill with attribution.
