# Review a request-routing journey

[UI-ACCEPT-12](https://github.com/nullbog/soulsteads-test-plan/blob/a1061dd/tests/UI-ACCEPT-12.md) covers configuring and observing a local model route. This preview supports offline evidence assessment. The Router browser runner remains deferred until its runtime, immutable build and dependency identities, isolation and cleanup have been independently qualified. Do not enable the separate service workflows yet.

## Expected functional observations

Prepare a campaign using the [offline guide](README.md#first-run). Attach authorized, redacted measurements from a disposable fixture; retain exact build identities, roles and actual observed results. The intended journey uses a real Router, two deterministic local response fixtures, and a separate inference client, not a paid model.

| Step | Evidence |
| --- | --- |
| 1 | Empty first-endpoint instructions are visible. |
| 2 | Saved endpoint and route health agree with the exact approved alias and policy. |
| 3 | Actual client response markers and live route/alias agree before and after an approved route change and restart. |
| 4 | Navigating and canceling a draft retains saved configuration and response. |
| 5 | Unknown alias and endpoint outage produce meaningful errors, only configured fallback is used, and recovery restores the next request. |
| 6 | Compact keyboard navigation, sign-out and separate inference authority work; the old browser session is invalidated. |

A correct response marker does not prove policy association, attempted external fallback exclusion, or session invalidation. Successful partial observations 2, 3, 5 and 6 remain pending unless all their expected results are witnessed. The evidence remains available; genuine failures still fail. Subjective clarity remains independently reviewed.

## Inspect the private evidence

```bash
"$qa" run "$campaign" > summary.json
snapshot=$(jq -er .snapshot summary.json)
"$qa" report "$campaign" "$snapshot"
```

Open the returned private HTML report and inspect the actual observations, pending criteria, and unreported variants. The report revalidates captured evidence against the exact initial prepared profile and snapshot. It does not authorize submission or publication.

See [the first-workflow evidence and defect preview guide](BROWSER.md) for reviewing a recorded failure without contacting a model.
