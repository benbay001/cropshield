# Agensi skill package — Crop Disease Triage

This folder is a **separate experiment**, not part of the CropShield product.
It packages a thin, standalone skill for the Agensi marketplace without exposing
the CropShield backend, corpus, credentials or user data.

## Package contents

```
crop-disease-triage/
├── SKILL.md
├── README.md
├── references/
│   └── triage-checklist.md
└── examples/
    └── example-report.md
```

The zip must contain **one top-level folder** named `crop-disease-triage`, with
`SKILL.md` at the root of that folder (not at the zip root). The prepared
`crop-disease-triage.zip` follows this structure.

## Listing copy (suggested)

**Title:** Crop Disease Triage for AI Agents

**Short description:**
Structured crop-health triage from field notes and photos: ranked differential
hypotheses, evidence, low-risk actions and escalation criteria. No API keys.

**Long description:**
Turn messy field observations into a structured triage. This skill collects the
right context, guides systematic observation, ranks plausible causes (fungal,
bacterial, viral, pest, nutrient, abiotic), and tells the agent when to escalate
to a human expert. It never prescribes pesticide doses and always states what is
missing.

**Price:** start free or at $5–$9 for an initial test; adjust after feedback.

**Tags:** agriculture, agritech, crop-disease, plant-health, triage, farming,
agronomy, plant-diagnosis.

## Publish checklist

1. Verify frontmatter: `name: crop-disease-triage` matches the folder name.
2. Zip the `crop-disease-triage` folder (single top-level folder).
3. Submit at https://www.agensi.io/dashboard/submit.
4. Connect a payout method (KYC required before paid skills go live).
5. Review usually takes 24–48 hours; the security scan checks for secrets,
   hidden behaviour and unsafe intent.

## Safety

This is a triage aid, not a diagnosis. It does not provide pesticide dosing.
Confirm with a local agronomist or plant-health lab before major interventions.

## Relationship to CropShield

The skill is a derived, standalone checklist. It does **not** include CropShield
code, prompts, RAG documents, database content, API keys or credentials.
