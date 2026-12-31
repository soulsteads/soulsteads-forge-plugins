# Review the first-workflow journey

[FORGE-01](https://github.com/nullbog/soulsteads-test-plan/blob/a1061dd/tests/FORGE-01.md) checks whether a new Forge operator can reach the first useful workflow run. The current preview supports **offline evidence assessment**. The browser runner, Forge/Harness diagnosis workflow and Workboard publication are retained as prototype source, but are not available through the supported local CLI while their isolation, provenance and approval boundaries remain unqualified. Do not enable the separate service workflows yet.

## Prepare reviewed evidence

Follow the [offline campaign guide](README.md#first-run). Prepare a campaign with the exact committed Forge source and a separately declared immutable binary identity if applicable. Use a disposable, independently reviewed fixture and attach redacted observations captured by an authorized operator. Record the lane, role, environment, build identity, and exact expected versus observed result. The receipt identities are local declarations, not authenticated decisions.

The intended browser journey checks:

| Step | Evidence to collect |
| --- | --- |
| 1 | A dedicated empty Forge/database fixture reaches readiness. |
| 2 | The authorized operator reaches Overview. |
| 3 | Create workflow and Import workflow are in the initial viewport, before a click scrolls. |
| 4 | The actual Import workflow link leads to dry-run preview, with no changes written. |
| 5 | Workflows exposes Open and Run; invalid parameters start no run; corrected run has a stable ID. |
| 6 | The run detail shows the same ID, exact steps, captured output, terminal status and report digest. |

Requiring both first-workflow actions in the initial viewport is a stricter Forge-specific check than the canonical plan's create-or-import criterion. Geometry alone does not prove hit-testing or usability, and opening the Transfer URL directly cannot substitute for an absent Import link. A screenshot alone cannot establish the expected behavior.

## Inspect submitted observations

Attach redacted evidence and record the measured results, leaving incomplete observations and independent criteria pending. Run the offline assessment and inspect the recorded report:

```bash
"$qa" run "$campaign" > summary.json
snapshot=$(jq -er .snapshot summary.json)
jq '{verdict,counts,unreported,review_status}' summary.json
jq '.defects | to_entries' "$dir/reports/$snapshot.json"
```

Exit 1 means a recorded failure or command error; exit 2 means coverage or qualification remains incomplete. Keep the report and evidence private. A completed step count is not independent qualification.

## Preview a defect without contacting a provider

For an actual failed assessment, select the zero-based defect index and preview the exact review facts:

```bash
index=0
"$qa" review "$campaign" "$snapshot" --defect-index "$index"
```

The preview rechecks the pinned profile, original snapshot and proof references. It uses the original recorded failure, not editable report text. An optional `--context` may refer to a locally attached, redacted text excerpt (up to 6,000 bytes). Review the exact facts; a future matching model quote would prove only that the quoted text appeared, not a correct diagnosis. The preview does not submit a model request, authorize a fix, or publish a Workboard issue. Model submission (`--submit`) and all `file` actions are refused in the evidence-only pilot.

## Remaining qualification

Before activating the prototype runtime, independently verify the immutable binary, browser, module and database inputs, actual containment and cleanup, and the complete evidence/credential boundary. Require genuine browser checks and a separate authenticated decision for any external publication. Forge image support is tracked in [Forge #133](https://github.com/soulsteads/soulsteads-agent-forge/pull/133).
