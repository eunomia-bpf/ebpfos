# Per-CPU writes and callback effects

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Consume the existing complete per-CPU store/arithmetic footprint with execution-image descriptors and native source spans | Pending WK; 42 false callback-write effects removed in four CORE bodies | Five actual bodies LLVM-verified with unchanged printed instructions; 47 native-record, 11 static-call and 51 indirect-suite pass groups (overlap); no KVM |

Clock/APIC remain the leading [CORE/image call barriers](PRIORITY.md).
WK `081925`'s three largest CORE opaque-call groups are per-CPU arithmetic:
**1,340 CORE sites / 3,531 image sites**, counted by exact callee identity.
These are source effects, not distinct blocked roots or predicted admissions.
The scoped query inspects only `__schedule`, `__mutex_lock`,
`trace_buffer_unlock_commit_regs`, `handle_mm_fault` and `ktime_get_with_offset`
from WK's prepared IR in place. False writers fall by **2, 16, 8, 16, 0**
respectively. Missing helper bodies in this extract keep its unknown counts
separate from WK's linked-image counts. Clock's remaining write stays unknown.

The existing footprint covers the operation's destination, width and offset;
its store argument is a value, while arithmetic also reads the old word.
Callback overlaps, erased code values, overruns, wrong widths/descriptors and
missing footprints remain unresolved. Source instructions and ordering are
unchanged. No frozen mutable targets, new descriptor semantics or byte matching.

[Key CSV](cpu-write-effects-20261011.csv). Raw
`results/sc-cpu-write-effects-20261011/`, compressed after publication to
`results/sc-cpu-write-effects-20261011.tar.gz`, retains the frozen source pair,
query, paired JSON, comparison, identities, commands and compiler-suite logs.
The first pair included unfinished foreign footprint extensions (43 sites);
the final pair uses committed headers (42). Initial cache-diagnostic failure
and interrupted suite are retained; passing retries determine final results.
WK admission/closure counts and native/eBPF differential remain pending.
