# Run a Soulsteads QA campaign in Forge

Use one campaign to check a set of committed product versions and track all 235 cases in the [Soulsteads test plan](https://github.com/nullbog/soulsteads-test-plan). A quick rehearsal shows which repositories are ready and which journeys still need evidence. The full run adds each project's validation suite and data recovery checks.

## Install and rehearse

Use a Linux machine with Python 3.11+, Git, Bash and a working [Agent Forge](https://github.com/soulsteads/soulsteads-agent-forge/blob/main/docs/plugins.md) v2 plugin host. This workflow was tested with Forge 0.5.1 built from source. Run the CLI and Forge service as the same OS user with the same home. Have a Forge administrator grant the operator the usual workflow, read, register, execute and plugin management permissions. In the stopped service's private config, keep existing permissions and include `plugins` in the actor's `capabilities` and both `workflow` and `plugin.qa-plan` in its `types`. Start Forge and use its authenticated CLI.

From the root of this repository, verify and install the reviewed package once.

```bash
pkg="$PWD/qa-plan/package"
qa="$pkg/qa"
soulsteads-forge plugins check --offline "$pkg"
soulsteads-forge plugins check "$pkg"
soulsteads-forge plugins install "$pkg"
soulsteads-forge plugins enable qa-plan
soulsteads-forge work enable plugin.qa-plan.full-data
```

Set `root` to the directory containing your sibling Soulsteads Git checkouts. Review the printed commit IDs. A null entry means a checkout is missing. Use a new lowercase campaign ID for each build or retest.

```bash
root="$HOME/src"
"$qa" prepare rehearsal "$root" --quick
"$qa" run rehearsal
soulsteads-forge plugins run qa-plan report rehearsal
soulsteads-forge plugins run qa-plan report rehearsal HARNESS-RUN-01
```

Expect two Forge run IDs and a JSON summary. A clean rehearsal shows `source: preflight` and `verdict: blocked` with exit 2. Each missing case starts blocked. A successful Forge workflow means Forge recorded the assessment. Use the **verdict** for QA.

## Run the full suite

Prepare a disposable runner with each project's Linux build and test dependencies, including Rust, Node, Python packages and any required services. Allow space for a clean build of the largest project. Check out the [15 standard repositories](src/coordinator.py) by their GitHub names, including the suite website, Platform and Forge Plugins. Initialize pinned platform submodules or provide the corresponding commits in the sibling Platform clone. Add any additional products with one `--extra soulsteads-...` per checkout on **prepare**. The project's name will appear in the Forge report.

```bash
"$qa" prepare rc-01 "$root"
"$qa" run rc-01
"$qa" export rc-01 ./rc-01-tasks
```

The worker takes each checkout's committed HEAD, clones into private scratch space, checks out the pinned platform revision, and runs `bash validate.sh`. Extra Python projects with a Rust lockfile under `rust/` and no validator use pytest and locked Cargo tests. Quick mode requests `--quick` or pytest collection. Full mode also runs Workboard recovery and Gateway audit and recovery drills with disposable data. Default timeout is two hours per project after checkout. Override it with `run rc-01 --timeout 10800`. Optional `QA_CARGO_HOME` should point to a dedicated absolute cache directory without credentials.

Forge queues and reports. The foreground command owns the long-running worker so builds can exceed the plugin call timeout. A dashboard or scheduled run of `plugin.qa-plan.full-data` with parameters `{"campaign":"rc-01"}` queues the same request. After preparing, use `"$qa" worker rc-01` on the host and `"$qa" refresh rc-01` to journal the verdict. Keep the worker running until it returns. Repeating `run` resumes unfinished work and skips previous attempts. An interrupted attempt stays blocked for inspection.

## Execute the cases and review evidence

The export contains `index.json` in prerequisite order, links to the exact case instructions and a `packets/TEST-ID.json` template for each case. Follow the linked steps, failure conditions, evidence requirements and cleanup instructions. Use an authorized, disposable fixture. Human judgments, browser and phone journeys, accounts and external effects require suitable operators and approvals. The package includes one automatic case adapter for manifest integrity. Supply reviewed observations for the other cases manually or with your own case runners.

1. Check `soulsteads-forge plugins run qa-plan report rc-01 TEST-ID` for requirements. Create a scope file for the actual run. For the manifest case, place the clean locked plan checkout at `$root/soulsteads-test-plan` as described below. This example uses its exact revision.

   ```bash
   python3 - <<'PY' > scope.json
   import json
   with open("qa-plan/plan.lock.json") as f:
       rev = json.load(f)["revision"]
   print(json.dumps({"run_id":"rc-01","fixture_id":"local-plan-clone",
       "baseline":"source","builds":{"plan":rev},"lane":"local",
       "roles":{"operator":"qa-operator"},"device":"cli"}))
   PY
   "$qa" template rc-01 HARNESS-RUN-01 --scope scope.json > case.json
   ```

2. Verify the fixture and attach each **redacted** proof with `"$qa" attach rc-01 path/to/evidence`. Put the printed digest in the corresponding `evidence` array. Each receipt needs its own reviewer identity and the exact scope. Use `pass` for successful preflight and required fixtures, `approved` for an explicit human decision and `pass` for a passed dependency. Only an ordering receipt can use an owner's documented `waived` decision. Remove the `result` field for preflight alone. Save that packet as `ready.json`.

   ```bash
   "$qa" record rc-01 ready.json
   "$qa" dispatch rc-01 qa-plan/adapters/HARNESS-RUN-01.py
   ```

3. The adapter prints the path to a proposed packet. Inspect its sibling `output.json` and the evidence. For manually executed cases, fill the original template's result with observed outcomes and evidence. Preserve every criterion in order. Use `pass`, `fail` or `blocked` for each criterion and the overall result. Record `executed_by`, a distinct `reviewed_by` and `cleanup` set to `complete` after verification. Record P0 or P1 findings in `severity`. Save the reviewed packet as `reviewed.json`.

   ```bash
   "$qa" record rc-01 reviewed.json
   "$qa" refresh rc-01
   ```

   For bulk import, pass a directory containing only completed `TEST-ID.json` packets to `record`. Import processes dependencies first, stops on invalid input and preserves earlier records. Identical records can be resubmitted. A different scope or a retest of a reviewed pass or failure requires a new campaign.

Local adapters are trusted Python scripts named after an ungated test ID. Only the local operator can invoke them, after preflight. They receive the case, scope, plan revision, count and checkout root as JSON on stdin. They emit a JSON object with a `criteria` array of outcomes in plan order and redacted observations. An adapter never approves its own proposal. See [the manifest adapter](adapters/HARNESS-RUN-01.py).

## Interpret and protect results

| Exit from run, worker or refresh | Meaning |
| --- | --- |
| 0 | Every pinned full source check and every reviewed case passed. |
| 1 | A source check failed, a reviewed case failed, or the command encountered an error. Inspect the summary or stderr. |
| 2 | Incomplete coverage, missing evidence, interrupted work or rehearsal. |

Private state lives in `~/.local/state/soulsteads/qa-plan/CAMPAIGN/`. Read `source.json` and the project logs for failing commands. Read `report.json` for every case and blocker after a refresh. Proof files are content-addressed, up to 16 MB each. The plugin verifies file digests and declared scopes. Reviewers must confirm identities, provenance and what the observations actually show. Protect this directory, exports and logs. Keep credentials and production data out of fixtures. Only bounded summaries go into the workflow journal.

Packages, repository scripts, virtual environments and adapters run with the operator's OS permissions. Use a dedicated machine or container and trusted checkouts. Fresh clones, temporary homes and a limited environment reduce accidental reuse of local state. They provide no OS sandbox. Forge input accepts a campaign name only.

## Rebuild the package

The committed executable is a Python zipapp. It includes reduced case metadata, the upstream readiness checker, license and attribution. To inspect or rebuild from the locked Apache-2.0 plan, run these commands from the repository root with a fresh destination for the clone.

```bash
git clone https://github.com/nullbog/soulsteads-test-plan.git "$root/soulsteads-test-plan"
rev=$(python3 -c 'import json; print(json.load(open("qa-plan/plan.lock.json"))["revision"])')
git -C "$root/soulsteads-test-plan" checkout --detach "$rev"
python3 qa-plan/build.py "$root/soulsteads-test-plan" --dest qa-plan/package
./validate.sh
```

A local build with `--state /absolute/private/path` pins an alternative state directory into the executable. Use the same build for both the service and worker. Keep custom builds outside the tracked package.
