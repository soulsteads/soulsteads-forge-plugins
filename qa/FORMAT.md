# Extend the test plan without changing recorded expectations

The pinned [run-record proposal](https://github.com/nullbog/soulsteads-test-plan/pull/6) already pairs every numbered action with an expected result and separates variants, preflight receipts, observed results and independent review. Keep the canonical Markdown in the plan repository. The [execution file](execution.json) adds machine-readable bindings for four observations across three cases.

Each binding names a test, step, exact action and expected result, a reviewed runner, an assertion and the evidence to retain. The build checks the source text and rejects stale bindings, duplicate step mappings, unsupported runner and assertion pairs, human gates, ordered prerequisites and variant cases. These restrictions apply to the four automatic checks. All cases and variants remain available for scoped records and review.

To extend this format, assign stable observation IDs in the canonical plan and distinguish true fixture dependencies from reading order. Keep separate records for each platform, model and build. Add explicit fixture setup and cleanup ownership, allowed lanes and an evidence schema before automating more checks. A visual comparison can support a semantic review but cannot grant one. Runner selection belongs to the reviewed package. Keep shell commands, provider credentials and arbitrary execution paths out of the plan.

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
