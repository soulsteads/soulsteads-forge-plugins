## Rust review

- Trace fallible operations to their callers. Check what happens on malformed
  input, dropped channels, early returns and cancellation. For a panic claim,
  show how the invariant behind an unwrap, index or conversion can fail.
- Inspect ownership and drop order around tasks, files, transactions and
  guards. Look for locks held across suspension, blocking work on runtime
  threads, detached tasks after timeout and cleanup skipped on error paths.
- Check whether changed trait bounds, public types, enum variants or serde
  defaults break existing callers or persisted values. Use concrete evidence
  from the supplied code. Do not assume a warning or compiler error.
- Assess cloning or allocation costs in terms of actual data size and loop
  frequency. Suggest a targeted regression test for a demonstrated defect.
