# Extend the test plan without changing recorded expectations

The pinned [run-record proposal](https://github.com/nullbog/soulsteads-test-plan/pull/6) already pairs every numbered action with an expected result and separates variants, preflight receipts, observed results and independent review. Keep the canonical Markdown in the plan repository. The [execution file](execution.json) contains four individual bindings and two six-step journeys. These cover 15 distinct observations across four cases. The visual comparison and browser journey both target the empty Overview. Choose one per campaign.

Each binding names a test, step, exact action and expected result, a reviewed runner, an assertion and the evidence to retain. The build checks the source text and rejects stale bindings, duplicate step mappings, unsupported runner and assertion pairs, human gates, ordered prerequisites and variant cases. For a journey, the build also pins every action, expectation, recovery check, pass and fail criterion and cleanup instruction. Each journey has its own isolated fixture, build digest and attempt marker. The operator validates all requested browser records before launch. Checks are recorded separately and subjective decisions remain open for review. All cases and variants remain available for scoped records and review.

To extend this format, assign stable observation IDs in the canonical plan and distinguish true fixture dependencies from reading order. Keep separate records for each platform, model and build. Add explicit fixture setup and cleanup ownership, allowed lanes and an evidence schema before automating more checks. A visual comparison can support a semantic review but cannot grant one. Runner selection belongs to the reviewed package. Keep shell commands, provider credentials and arbitrary execution paths out of the plan.

The bundled [release-readiness example](release-readiness.json) comes from [Forge](https://github.com/soulsteads/soulsteads-agent-forge/blob/b24c1a8/examples/release-readiness/import.json) under Apache-2.0. Keep this fixture limited to the two local echo actions. Never substitute arbitrary workflow input from the plan.

## Reproduce the plugin packages

Use a new destination for the upstream checkout. From the Forge Plugins repository root run the following commands with Python 3.11+, Git and Pillow available.

```bash
plan="$HOME/src/soulsteads-test-plan-preview"
git clone https://github.com/nullbog/soulsteads-test-plan.git "$plan"
git -C "$plan" fetch origin refs/pull/6/head
git -C "$plan" checkout --detach "$(python3 -c 'import json; print(json.load(open("qa/plan.lock.json"))["revision"])')"
python3 -B qa/build.py "$plan" --dest dist/qa
diff -qr qa/packages dist/qa
./validate.sh
```

The build runs the plan validators and its Python tests, generates the manifest and embeds the pinned upstream evaluator, readiness checker, parser, license and attribution in a Python zipapp. Each package declares its script and workflow digests in a Forge v2 manifest. Check the generated packages and changed workflow on a disposable host before updating the tracked copies. Use a new campaign after any plan change.

## Evidence-only profile binding

Every submitted record's nonempty build identities must match the source profile or an artifact declaration prepared before recording. Product aliases resolve to exact committed source revisions; an explicit immutable artifact identity requires its source association. A record with only an unrelated product or an external fixture cannot establish evidence for a product case. Unmapped cases remain pending until their relevant profile is recorded. The pinned static inventory case uses the exact test-plan revision. The initial profile and digest are created exclusively, and every record or assessment rechecks that pinned profile before accepting evidence. Recomputing a snapshot against a modified profile is rejected. This protects against accidental reassociation, not a writer with access to both files. Snapshot assessment rechecks the profile digest and change/impact inventory. Ten generic cases with no inferred product association stay pending or blocked pending a reviewed mapping. Receipt and reviewer strings are asserted metadata, not authenticated authority. Counts and recorded passes remain useful, but overall verdict remains blocked without an independently qualified review boundary. Product/browser runners and external handoff remain deferred.
