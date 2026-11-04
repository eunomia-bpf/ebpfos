# Successful printing masked a failed report expression

A shell command that prints the result of a failed command substitution can itself succeed. The report then contains empty values while orchestration records successful analysis.

## What happened

The August 2 [Spindle preflight 6](https://github.com/eunomia-bpf/ebpfos/blob/4673c1fa/docs/tmp/2026-08-02-w6-spindle-preflight-attempt-6.md) completed the guest and valid summary.json/summary.csv, but its human report over-escaped two nested jq strings. jq failed, printf printed two empty lines and returned success. The completed root stayed unchanged; the source recipe moved the entire report into one fallible jq command, and the later formal run used a fresh root. Raw: results/experiments/spindle-staging-preflight/20260802T113854Z-spindle06/. This was a derived-report defect, not a failed guest or invalidation of the correctly computed summaries.

The October 11 [WK queued-image readback/CSV](../history/wk-runs/wk-20261011T115921Z-queued-image-readback.md) retains another nested-quoting failure: the host Python wrapper used the same triple-quote delimiter around its recipe and an embedded Markdown string. Parsing stopped with `SyntaxError: invalid decimal literal` before any statement ran. Here the nonzero status propagated, so no publication was attempted. The corrected recipe joins paragraph strings without nested delimiters; its compressed recipe, diagnostic and successful image/configuration readback are under `results/wk-20261011T115921Z/queued-image-readback/`. This changes no compiler or KVM outcome.

## Root cause

The [132432 WK nonleaf checkpoint and CSV](../history/wk-runs/wk-20261010T132432Z-early-closed-nonleaf.md)
record a related 2026-10-10 recurrence: `git diff --check` flags the CSV's
default CRLF record endings, but a following shell command still commits the
cleanup report. The combined command returns the later successful status.
The repair retains the original CSV and failed check output, writes LF record
endings, and confirms all 339 original parsed records are unchanged; the new
diff check passes. No compiler/KVM call or verdict changes. Explicit checked
subprocess calls now stop publication if the check fails. This differs from
the historical jq substitution, but has the same masked-failure mechanism.

The shell exposed the outer printf status instead of the failed substitution status. Nested quoting caused the inner failure; successful output concealed it.

## Options and trade-offs

Generate the report with one command whose failure is propagated, simplifying quoting at small implementation effort. Explicitly assign and check each substitution also works but adds shell branches. Parsing structured summaries in Python is allowed reporting work and avoids layered shell quoting. Mutating a completed raw run to repair prose destroys the original observation; publishing a new derived report can preserve it. These alternatives change no Linux behavior or stock acceptance and supply no performance gain.

## Decision and rule location

[AGENTS.md Execution evidence](../../AGENTS.md) and [design Measurement](../../docs/design.md) own actual outcomes and bounded claims. The historical report recipe was repaired and exercised by a later fresh run. [Raw collection and analysis](analysis-failure-versus-collected-run.md) separates valid guest evidence from fallible derived presentation.

## Notice it early

Inject malformed report input and inspect both the output and exit status of the actual command. A nonempty report or successful print alone is insufficient.
