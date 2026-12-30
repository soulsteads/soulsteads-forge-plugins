## DBOS Rust durable workflows

Apply the DBOS 0.6 rules to relevant Rust workflows. Check the project's
pinned version before making API-specific claims.

- Trace a fresh run and a replay across every changed durable call. Check
  deterministic order and stable step identity. Look for branches driven by
  wall time, random values, unordered iteration or racing futures. Check what
  happens to in-flight workflows when step order or serialized results change.
- Place a crash just before dispatch, after an external system accepts work,
  and before the local receipt commits. Explain which evidence survives each
  crash. A checkpoint cannot by itself deduplicate a remote side effect.
- Trace idempotency keys through redelivery, cancellation and manual retries.
  Different operations need distinct keys. An ambiguous write needs evidence
  before resubmission. Check queue limits, deadlines and recovery of partial
  progress under restart. Identify a specific double action or lost action.
