# Run a QA campaign with Forge

Find which features changed, review the expected result of each action, collect screenshots and turn failed observations into reproducible defect reports. Three independent Forge plugins share this workflow.

| Plugin | What it does | Requirement |
| --- | --- | --- |
| `qa-suite` | Profiles committed checkouts, prepares scoped records, and evaluates submitted evidence | Python 3.11+, Git, Linux |
| `qa-visual` | Compares two images pixel by pixel, preserving both inputs and a difference image when applicable | Pillow 10 or newer for the service’s Python 3 |
| `qa-advisor` | Asks a configured model to draft missing tests or analyze a defect | A configured Forge model alias named `qa` |
| `qa-review` | Previews a failed observation for diagnosis; the separate Harness workflow is deferred | Local evidence; future qualified Harness profile |

This preview uses [the proposed test plan](https://github.com/nullbog/soulsteads-test-plan/pull/6) at `a1061dd`. It preserves **313 cases, 1,651 action and expected-result pairs, and 506 separately reported variants**. The earlier [qa-plan proposal](https://github.com/soulsteads/soulsteads-forge-plugins/pull/8) covers repository validation and an older plan. Keep their campaign data separate.

## First run

The current evidence-only pilot can prepare and assess records offline without launching products, opening a browser, or contacting Forge. The separate packaged Forge workflow definitions (including advisor, review and visual comparison) remain default-disabled. Manually enabling those workflows can submit model requests or process imported images; the offline CLI preview does not disable those independent service functions. Do not enable them until runtime isolation, evidence transfer and approval boundaries are independently qualified.

From the Forge Plugins repository root:

```bash
root="$HOME/src"
qa="$PWD/qa/packages/qa-suite/qa-suite"
"$qa" prepare release-01 "$root"
"$qa" run release-01
```

Expect 506 unreported variants and a blocked verdict with exit 2. A recorded failure returns 1. Counts describe submitted observations; even complete recorded passes do not certify release readiness because the local review names are declarations rather than authenticated decisions.

An optional `--build-declarations FILE.json` on `prepare` pins artifacts or non-product fixture identities before recording anything. Each entry contains `product`, `revision`, and an immutable `identity`. Product entries must refer to the exact tracked Git source revision in the profile; external fixture entries have null product and revision. For example, a Forge binary's SHA-256 can be declared with product `soulsteads-agent-forge` and that exact checkout revision. A plain tag such as `latest` is not accepted. Artifact-to-source provenance is operator-attested here, not independently authenticated. The initial profile digest is stored using exclusive, no-clobber creation; assessment rejects a modified profile even when a new snapshot is computed from it. Start a new campaign for changed builds or scope. This is an accident-detection control inside one trusted OS account, not authenticated evidence: an actor able to replace both files can change both.

## Find coverage and changes

```bash
dir="$HOME/.soulsteads/forge/qa-suite/release-01"
jq '.products["soulsteads-agent-home"]' "$dir/profile.json"
jq '.[] | select(.test_id == "HOME-01")' "$dir/index.json"
```

The operator reads committed Git trees named `soulsteads` or `soulsteads-*` under the chosen root. It samples up to 30 documentation files per project for headings, flags and links, finds example configurations and maps product names to cases. This is a starting inventory. Check the inferred matches and uncovered products against actual use. Ten generic plan cases currently have no inferred product association even with the known product set; retain them as pending or blocked until the mapping is explicitly reviewed in a future revision. Uncommitted edits are excluded.

After a change, use `"$qa" prepare release-02 "$root" --previous release-01` to compare commits and list affected cases and prerequisites. The full plan stays in scope. Generated files in `templates/` retain the plan’s action text, expected observations, checks, variant, role requirements and cleanup. Names and file paths stay local during assessment.

## Record a reviewed fixture

Fill the generated template with the actual fixture, lane, roles, device, and exact prepared build identities. Attach redacted evidence with `"$qa" attach release-01 evidence.txt` and use the returned digest in each record. The receipt evaluator checks that the exact scope and declared approval material match; it does not authenticate reviewers or prove runtime isolation. Verify the evidence and independent reviewer separately.

The static inventory check for HARNESS-RUN-01 can compare the locked plan's committed identifiers using read-only Git commands. Supply `builds.plan` equal to the pinned plan revision and the corresponding scoped receipts. Product execution, browser automation and service-backed visual import are deferred; the package rejects their execution flags. You can attach independently captured images and record observations manually. A screenshot or pixel match does not prove that the expected behavior was satisfied.

The prototype Home fixture, [Forge browser journey](BROWSER.md) and [Model Router journey](ROUTER.md), visual and review workflow source remain available for later independently qualified execution. The local foreground command writes an immutable-by-digest record snapshot and a private full report; it does not dispatch Forge work.

## Review results and defects

Fill the remaining observations and checks in a copy of a record. Record what happened, an outcome and evidence digests for every completed row. Use `attach` for each redacted file. Preserve exact scope, actions and criteria. A failed observation requires a defect reference. A blocker needs the missing prerequisite and next step. Human gates require explicit approvals; local metadata is only an assertion, not an authentication mechanism. Only ordering decisions support a documented waiver. Keep all variants independent. Reviewers must verify evidence provenance and identities. A file digest alone establishes neither.

```bash
"$qa" record release-01 reviewed.json
"$qa" run release-01 > summary.json
snapshot=$(jq -r .snapshot summary.json)
jq '.defects' "$dir/reports/$snapshot.json"
```

Failures retain the reproduction sequence, scope, severity, expected and actual outcomes, proof references and related changed files when available. Preserve the first failure in its campaign. Reports and snapshots can contain sensitive local information. Keep them private. Evidence files and the combined record snapshot are each limited to 16 MB. Attach large diagnostics separately.

## Review a snapshot offline

After assessing submitted records, export a private HTML report:

```bash
snapshot=$(jq -er .snapshot summary.json)
"$qa" report release-01 "$snapshot"
```

Open the returned local path. Expand a step to compare expected and observed results; pending and unreported checks remain distinct. The report revalidates the initial prepared profile, snapshot and evidence digests and embeds bounded PNG observation evidence. Keep exports private. It cannot establish independent review authority.

## Preview the optional advisor

Prepare a small redacted JSON object of selected observations. `"$qa" advise release-01 facts.json --mode diagnose` previews the exact facts without submitting a model request. Model workflow activation remains deferred until the provider boundary is independently reviewed. A draft can never certify a test, provide independent human approval, or authorize filing an issue.

See [the format and build guide](FORMAT.md) for extending coverage.
