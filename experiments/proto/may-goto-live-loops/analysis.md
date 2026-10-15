# Three live loops complete without stock-budget exhaustion

`results/proto-may-goto-live-20261015-08/` retains both actual KVM guests,
all selected source/compiled inputs, commands, raw verifier output, workload
output and stress results, compressed. The adjacent CSVs are reconstructed by
`report.py`. Native and instrumented workloads have identical output and
counts: 596 `strnlen`, 2,854 `strcmp`, 7,118 `strlen`; all **10,568** result
comparisons match. Instrumented calls perform 123,689 byte reads and 97,381
taken back edges, at most 33 per invocation, with **zero exhaustion**.
The fourth admitted candidate, `strncmp`, has zero workload calls.

The compiler inserts the stock branch only on each taken back edge. It
preserves source exits and PHIs; no state is suspended or source iteration
count invented. A widened diagnostic result carries `-ETIMEDOUT` on escape.
Actual x86 `may_goto` uses periodic counter/time checks, not a fixed total
iteration allowance. The selected image and all normal budgets are unchanged.
The final retained program log has 281 processed instructions under 1,000,000;
object-load success and eight successful links establish the other loads,
not a fabricated sum of their unavailable individual proof counts.

A distinct stress phase executes three actual native functions on valid
8-MiB strings. Each instrumented loop escapes at 65,536 taken edges and
returns -110, while native results are 8,388,608 / 0 / 8,388,608. The report
checks exactly one exhaustion per exercised function, the matching error
result, the original results and no other comparison errors. This proves
that the diagnostic handles an observed escape; it also supplies a concrete
valid-input counterexample to unconditional source equivalence. Workload
non-exhaustion does not justify silent admission of arbitrary loops.

Attempts `-01` through `-07` remain with honest outcomes in attempts.csv:
a Twine conversion build error; independent byte-reader nullability refusal;
all fexit links returning EBUSY; paired probes with an unavailable /bin/sh
launcher; two initially exercised candidates; the first successful three-loop
workload; and a stress-controller build error. Fork/exec and paired x86 entry/
return registers repair observation without changing the measured image.
There is no failed-load execution. Native module-loading comparisons in the
stress phase are separate from the workload. Staged observer reads and paired
probes do not establish arbitrary concurrent-memory equivalence or cost of an
unobserved loop. No whole-image run, product change or new L1 primitive occurs.
