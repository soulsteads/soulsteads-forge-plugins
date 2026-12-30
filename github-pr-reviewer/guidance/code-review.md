## Code review

Establish what the changed behavior promises and who relies on it. Compare the
old and new paths for the same input. Look for caller-visible regressions in
return values, stored state, API compatibility, side effects and resource use.

- Trace one normal request, an empty or boundary case, and a failure or retry.
  Check for lost errors, partial writes presented as success, stale state and
  work that grows without a bound. Follow errors through cleanup and logging.
- Compare tests to the behavior at risk. Identify the smallest assertion that
  would catch a demonstrated regression. Distinguish tests visible in this
  packet from any tests you cannot see. Never infer a passing build.
- Before reporting a defect, try to disprove it using nearby guards, existing
  callers and tests. Tie each blocker to an added line, a reachable trigger,
  the observed consequence and a practical remedy. Group duplicate symptoms.
- Keep style preferences out of the verdict. When evidence is incomplete,
  name the missing fact and its effect on confidence in the summary.
