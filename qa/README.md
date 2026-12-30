# Run a QA campaign with Forge

Find which features changed, review the expected result of each action, collect screenshots and turn failed observations into reproducible defect reports. Three independent Forge plugins share this workflow.

| Plugin | What it does | Requirement |
| --- | --- | --- |
| `qa-suite` | Profiles checkouts, prepares scoped records, runs selected local checks and evaluates submitted evidence | Python 3.11+, Git, Linux |
| `qa-visual` | Compares two images pixel by pixel, preserving both inputs and a difference image when applicable | Pillow 10 or newer for the service’s Python 3 |
| `qa-advisor` | Asks a configured model to draft missing tests or analyze a defect | A configured Forge model alias named `qa` |

This preview uses [the proposed test plan](https://github.com/nullbog/soulsteads-test-plan/pull/6) at `a1061dd`. It preserves **313 cases, 1,651 action and expected-result pairs, and 506 separately reported variants**. The earlier [qa-plan proposal](https://github.com/soulsteads/soulsteads-forge-plugins/pull/8) covers repository validation and an older plan. Keep their campaign data separate.

## First run

Use a trusted, disposable Linux runner with a [Forge build containing PR #133](https://github.com/soulsteads/soulsteads-agent-forge/pull/133), PostgreSQL and the authenticated CLI. Use the same OS account and home for the foreground operator and service. Prefer a dedicated account per trust domain. Review the code before installing it. Plugins and product checks execute with the service or operator account’s permissions.

While the service is stopped, have the administrator keep the existing actor grants and add `plugin.qa-suite` to the operator’s allowed types. Retain `workflow` and the normal read, register, execute and plugins capabilities. For optional packages add `plugin.qa-visual` or `plugin.qa-advisor` as appropriate. The advisor also needs the `model` type and a configured `qa` alias. Start Forge and use its authenticated CLI.

From the Forge Plugins repository root, set `root` to the local directory containing sibling Soulsteads checkouts.

```bash
root="$HOME/src"
qa="$PWD/qa/packages/qa-suite/qa-suite"
install_qa_workflow() {
  local package="$PWD/qa/packages/$1"
  soulsteads-forge plugins check --offline "$package" &&
    soulsteads-forge plugins check "$package" &&
    soulsteads-forge plugins install "$package" &&
    soulsteads-forge plugins enable "$1" &&
    soulsteads-forge work enable "plugin.$1.$2"
}
install_qa_workflow qa-suite assess
"$qa" prepare release-01 "$root"
"$qa" run release-01
```

Expect a Forge run ID, 506 unreported variants and a blocked verdict with exit 2. A successful workflow means Forge evaluated the snapshot. Read the QA verdict for coverage. A complete pass returns 0. A detected failure or command error returns 1. Keep the summary and stderr to distinguish these outcomes.

## Find coverage and changes

```bash
dir="$HOME/.local/state/soulsteads/qa-suite/release-01"
jq '.products["soulsteads-agent-home"]' "$dir/profile.json"
jq '.[] | select(.test_id == "HOME-01")' "$dir/index.json"
```

The operator reads committed Git trees named `soulsteads` or `soulsteads-*` under the chosen root. It samples up to 30 documentation files per project for headings, flags and links, finds example configurations and maps product names to cases. This is a starting inventory. Check the inferred matches and uncovered products against actual use. Uncommitted edits are excluded.

After a change, use `"$qa" prepare release-02 "$root" --previous release-01` to compare commits and list affected cases and prerequisites. The full plan stays in scope. Generated files in `templates/` retain the plan’s action text, expected observations, checks, variant, role requirements and cleanup. Names and file paths stay local during assessment.

## Run a reviewed fixture

Start with the [Agent Home case](https://github.com/nullbog/soulsteads-test-plan/blob/a1061dd/tests/HOME-01.md). The two creation steps run together. These examples require jq.

```bash
rev=$(git -C "$root/soulsteads-agent-home" rev-parse HEAD)
jq --arg rev "$rev" '.scope += {
  fixture_id:"private-home-pair",baseline:"source",lane:"local",
  roles:{worker:"worker",reviewer:"reviewer"},device:"linux-cli",builds:{home:$rev}
}' "$dir"/templates/???-HOME-01.json > home-scope.json
"$qa" receipts release-01 home-scope.json > home-ready.json
```

Inspect the recorded build, disposable environment, roles and prerequisites. Attach redacted proof with `"$qa" attach release-01 path/to/preflight.txt`. Enter the returned digest in the relevant receipt’s `evidence` array in `home-ready.json`, record the real `reviewed_by` identity and set its `status` to `pass` only after review. Record and execute the approved fixture.

```bash
"$qa" record release-01 home-ready.json
"$qa" run release-01 --home-checkout "$root/soulsteads-agent-home"
```

The worker clones the pinned local source into temporary storage, creates separate worker and reviewer Homes, verifies selected Git-tracked editable files and removes the fixture. It never launches a model runtime. Expect two recorded observations with the remainder still pending. Check the updated record in `records/` before continuing. Run again with the same inputs to skip recorded observations. Use a new campaign for a retest or change of scope.

Other reviewed checks follow the same receipt process.

- For `HARNESS-RUN-01` set `builds.plan` to the locked plan revision and use `run release-01 --plan-checkout "$plan"`. Step 2 compares source headings, standalone concepts and the reference index to the bundled manifest.
- For `FORGE-01` prepare a real disposable test instance, create a reviewed preflight and capture the expected and actual empty Overview at the same viewport. After installing the visual workflow, use `run release-01 --baseline baseline.png --actual observed.png`. Step 3 gets evidence and stays pending for semantic review.
- Combine these flags to run multiple prepared checks. Each requested check needs a corresponding preflight record. For one observation without updating stored records, use `execute release-01 home-ready.json --step 1 --checkout "$root/soulsteads-agent-home"` and save the JSON output for review.

The local operator owns checkout paths and long-running work. The installed `plugin.qa-suite.assess` workflow receives a campaign name and snapshot digest. A scheduled assessment of a previous snapshot cannot launch new checkout commands. The workflow checks the plan revision, snapshot, stored profile and evidence then returns a bounded summary. The foreground command writes the full report in `reports/`.

## Compare images separately

```bash
install_qa_workflow qa-visual compare
soulsteads-forge images import qa-visual baseline.png > baseline.json
soulsteads-forge images import qa-visual observed.png > actual.json
jq -n --slurpfile a baseline.json --slurpfile b actual.json \
  '{forge_images:{baseline:$a[0],actual:$b[0]}}' > inputs.json
soulsteads-forge work run plugin.qa-visual.compare --key first-comparison --params inputs.json
```

Set `run_id` to the returned ID and inspect the finished run.

```bash
soulsteads-forge runs inspect "$run_id" | jq '.output.output.report'
soulsteads-forge images list "$run_id"
soulsteads-forge images export "$run_id" "$sha256" evidence.png
```

Choose a digest from the list for `sha256`. Import accepts a PNG or JPEG up to 4 MiB and 12 megapixels, with a maximum side of 8,192 pixels. The normalized PNG must fit 4 MiB. Redact secrets and personal information **before** import. The comparison reports identical pixels, changed dimensions or a changed pixel count and bounding rectangle. The difference mask is a preview up to 640 pixels per side. Counts refer to full resolution. Freeze animations and use the same browser, viewport, fonts and fixture data.

## Review results and defects

Fill the remaining observations and checks in a copy of a record. Record what happened, an outcome and evidence digests for every completed row. Use `attach` for each redacted file. Preserve exact scope, actions and criteria. A failed observation requires a defect reference. A blocker needs the missing prerequisite and next step. Human gates require explicit approvals. Only ordering decisions support a documented waiver. Keep all variants independent. Reviewers must verify evidence provenance and identities. A file digest alone establishes neither.

```bash
"$qa" record release-01 reviewed.json
"$qa" run release-01 > summary.json
snapshot=$(jq -r .snapshot summary.json)
jq '.defects' "$dir/reports/$snapshot.json"
```

Failures retain the reproduction sequence, scope, severity, expected and actual outcomes, proof references and related changed files when available. Preserve the first failure in its campaign. Reports and snapshots can contain sensitive local information. Keep them private. Evidence files and the combined record snapshot are each limited to 16 MB. Attach large diagnostics separately.

## Ask the optional advisor

Review the selected facts before sending them. The input, prompt and reply become part of the Forge run and the configured provider receives the prompt. Supply a redacted JSON object up to 24 KB. Include only relevant excerpts when adding logs and source context.

```bash
install_qa_workflow qa-advisor suggest
jq '.products["soulsteads-agent-home"] | {features,options,integrations,cases}' "$dir/profile.json" > facts.json
"$qa" advise release-01 facts.json --mode plan
```

For a failed run select one item from `.defects`, review it, save it as `bug.json`, then use `"$qa" advise release-01 bug.json --mode diagnose`. The model drafts hypotheses, a discriminating check and a suggested fix. Verify the diagnosis before filing an issue. Drafts have no execution, approval, publication or plan-editing authority.

See [the format and build guide](FORMAT.md) for extending coverage.
