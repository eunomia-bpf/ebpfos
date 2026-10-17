# Proc tree and comparison evidence

`results/proto-proc-subdir-20261013-preflight/` records one recursive canonical
leaf extraction and configured source inspection. The physical first argument
is the tree root after whole-program optimization. The embedded tree node is
at entry offset 128; name/length are at 152/163, left/right links at 144/136.
The complete debug layout is 168 bytes. Host inspection establishes those
fixture bindings, not verifier admission or Linux execution.

`results/proto-proc-subdir-20261013-01/` contains a partial source snapshot:
the controller file was absent when the runner tried to capture it. No compiler
or guest runs. `-02/` completes 699 original/native model results and
observation calls. All returned entries agree, but five one-sided 256-node
walks exceed its 4,096-event trace. Native control returns 3; those traces
cannot serve as complete oracles. No BPF guest runs. `-03/` stops before
compilation because the published WK `212637Z` archive was retired.

`results/proto-proc-subdir-20261013-04/` reads the selected WK row, trace-root
row and checked caller path captured in `-02/selection.json.gz`. It increases
only the observation capacity to 8,192 events, records the same source/cut,
and reruns both separate guests. Native and BPF controls return zero.
[attempts.csv](attempts.csv) retains all earlier failures and the 4,923-event
maximum. No truncated trace is counted as a final comparison.

[measurements.csv](measurements.csv) records an uncut infinite-loop refusal,
two named independent primitive admissions, the named sixteen-call group,
347/410 processed instructions and the unchanged 1,000,000 limit. All
1,398 JIT comparisons preserve 144,768 ordered reads and unchanged inputs.
[The extractor](extract.py) reconstructs length-only visits, wide-word
comparisons, their transition into byte comparison and each child-link read
from the actual native trace. Its derived three backedge counts agree with
the single-step phases and the grouped total, without guessing from total
read counts. All pending prefixes and result sentinels pass.

The 2,890 mismatching wide pairs are deliberately checked: unsigned ordering
must come from the first differing byte, so a different wide integer order or
a skipped byte pass would be wrong. Byte-aligned word reads, pointer aliasing,
zero lengths, high unsigned byte values and embedded NULs preserve the source.
One-sided fixtures exercise search semantics beyond a balanced tree's usual
height; they do not establish valid live red-black invariants. Read adapters
and userspace re-entry leave live pointer/lifetime/lock obligations open.

The image/compiler identities are in the README and raw context. This is
source transformation/admission/execution evidence in the reused diagnostic
stock-verifier image, not a product integration, timing measurement or new
whole-image closure result. The 843-path WK count is overlapping graph reach;
the directly observed source caller has six events.
