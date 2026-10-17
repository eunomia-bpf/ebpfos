# Frequency resolution retains its retry and final cache stores

**Question.** Can the unchanged generic LLVM cut admit Linux `__resolve_freq`,
including its real unsorted-search callee, six sorted searches and efficiency
retry, while keeping cache writes after search completion? WK `140427Z`
records a jump-limit rejection behind **841 overlapping BusyBox paths**.
[Selection](priority.csv) retains that reach, not an isolated gain prediction.
The earlier [unsorted-table prototype](../cpufreq-unsorted-verified-steps/README.md)
does not measure this containing caller, its sorted paths or publication.

**Setup.** Extract `__resolve_freq` and actual
`cpufreq_table_index_unsorted` from canonical LLVM 18.1.3 IR in place. Native
retains the original ordinary call. C++ inlines that same body for observation
and BPF, then applies the parser's
[unchanged loop cut](../integer-parser-verified-steps/shape.cpp). Separate
native/eBPF four-vCPU KVM guests test 3,270 plans: 1/2/7/17/63/257 records,
unsorted/ascending/descending order, all three relations, duplicates, invalid
entries, efficient/inefficient flags, target clamping and NULL tables. Native
runs both the original caller/callee and an observed clone. An independent
candidate-ranking model checks result, index and cached target. No assembly,
new KOperation, native-set addition, product change or full-image batch.

**Result.** Unsplit rejects at **8,193 jumps**, after **90,110** processed
instructions. Step/group admit independently at **1,906/1,969** with the
**1,000,000** limit unchanged. All **6,540 compiled comparisons** match
3,270 separate-native original calls, **361,834 ordered accesses** and complete
source bytes, zero errors. Every pending prefix matches native and preserves
both cache fields and the result sentinel. Histories include **451 efficiency
retries**, all reproduced by the single-step phase counts. Original WK
admission gain stays **zero**. [Measurements](measurements.csv),
[comparisons](cases.csv), [native edge counts](native-edges.csv).

## Exact compiler shape for U

Cut these eight taken backedges after all predecessor PHI stores. For rows
2–8, the pointer has already advanced by 12 bytes and the 32-bit index by one;
resume at the named header to read the next frequency. Initial loop entry
keeps its normal source edge. Prefixes below refer to the retained `PRE_CUT`
listing and [boundary CSV](boundaries.csv).

| Phase | Source latch → header | Saved PHI words | Meaning |
|---:|---|---|---|
| 1 | `__resolve_freq.bb.51` → `.bb.5` | 69 | Set efficiencies false and redispatch the captured relation. Restart its scan at the sampled table base. |
| 2 | `__resolve_freq.bb.31` → `.bb.27` | 86/87/88 | Descending H: next pointer/index/best index. |
| 3 | `__resolve_freq.bb.26` → `.bb.20` | 80/81/82 | Ascending H: next pointer/index/best index. |
| 4 | `__resolve_freq.bb.18` → `.bb.12` | 74/75/76 | Descending L: next pointer/index/best index. |
| 5 | `__resolve_freq.bb.11` → `.bb.7` | 70/71/72 | Ascending L: next pointer/index/best index. |
| 6 | `__resolve_freq.bb.48` → `.bb.41` | 97/98/99 | Descending closest: next pointer/index/best index. |
| 7 | `__resolve_freq.bb.40` → `.bb.33` | 90/91/92 | Ascending closest: next pointer/index/best index. |
| 8 | `cpufreq_table_index_unsorted.bb.18.i` → `.bb.4.i` | 58–63 | Inlined unsorted search: next index/pointer, fallback index/score, best index/score. |

H means highest at/below target; L means lowest at/above target. The sorted
closest search keeps the previously visited side on equal distance:
ascending keeps the lower frequency, descending the higher. The unsorted
helper's equal-distance comparison instead freshly reads the previous best
frequency and prefers the higher frequency. These source differences remain.
Invalid entries advance without reading flags. Efficient scans read flags
only for valid entries; inefficient rows advance without candidate updates.
An exact match or directional crossing exits before the advance.

Capture the policy, arguments, clamped target, table pointer, sorting choice
and ascending predicate once. Preserve them across every cut. The retry edge
stores **false** into the efficiencies PHI; it must not resample availability,
re-enable filtering or retain the previous scan's best index. It re-enters
the selected header with index zero and best index -1. Source permits at most
one efficiency retry because false cannot become true on this edge. This
measurement cuts that edge too; it does not measure omitting it via bound
recovery. The unsorted helper separately samples its own table pointer, as
the original call does; keep both original ordered reads.

The original return path is `__resolve_freq.bb.52`: write the selected index,
write the clamped target, then read the selected frequency through the
caller's sampled table pointer. No store moves ahead of a cut. The source IR
already retains that table pointer; it does not resample it after the stores.
A NULL table reads only the table field, returns the clamped target and
leaves both cache fields untouched. The real policy offsets are table 472,
sorting 480, availability 635, cached target 644 and cached index 648.

The existing representation is **140 words/1,120 bytes**, with 134 saved
source cells. [saved-state.csv](saved-state.csv) maps every word to its source
stores. Words 0–3 hold policy/target/minimum/packed maximum+relation; 4 is
phase, 5 completed frequency, 6–10 captured arguments. Words 11/12 retain
clamped target/caller table; 13–17 retain masked relation, sorting, sorted
target, ascending predicate and initial efficiency choice; 18 retains the
helper's sampled table. The remaining cells are conservative SSA/PHI spills,
including the header values above. There is no slot-sharing or encoding change.

Phase 0 captures arguments, 1–8 resume their headers, 9 is complete. Status is
pending 0, complete 1, invalid 2. Done/invalid-phase re-entry preserves all
bytes. The sixteen-call group stops on source completion or returns pending
after sixteen finite calls; it sets no table length cap. Maximum pending
returns are **515/32**. All eight source phases execute in the tested plans.

**What it teaches.** A containing caller needs its captured search inputs and
policy pointer for final stores as well as each scan's cursor/best candidate. Disabling
efficiency filtering restarts the search; it is not another ordinary row
advance. Cache publication belongs to source completion. The generic cut
already handles this combination, with a larger conservative frame.

[Short analysis](analysis.md), [attempts](attempts.csv), [native results](native.csv).
Compressed raw: `results/proto-frequency-resolution-20261013-preflight/`
and `results/proto-frequency-resolution-20261013-01/`; the first pair succeeds.
Image: existing dirty Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63, GCC 13.3.0;
SHA256 `af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
Its verifier/JIT and limits are unchanged; it differs from WK's L1 image.
BPF compilation is LLVM 18.1.3/v3. Private checked accesses do not establish
live policy-object typing/lifetime, concurrent mutation, real caller admission
or compiled runtime completion. No CPU frequency is changed.

```sh
python3 experiments/proto/archive/loops/frequency-resolution-verified-steps/run.py --out results/<fresh-run> --source results/proto-frequency-resolution-20261013-preflight/leaf.bc.gz
python3 experiments/proto/archive/loops/frequency-resolution-verified-steps/extract.py --raw results/<fresh-run>
```

Omit `--source` to extract these two actual functions using the available
WK linker; `--linker` selects its path. Canonical inputs and images stay in place.
