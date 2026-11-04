# Contiguous visit-count bounds for a branching circular walk

**Question:** Does the stock verifier admit adjacent bounds 31 through 36
for the same branching circular walk, and how does verification work change?
The [preceding prototype](../bpf-loop-branch-count-range/README.md) tested
bit masks, which cannot express every contiguous upper bound.

**Setup:** Six ordinary C entries capture `records = data.records & 255`
and return zero before any record work when `records > MAX_VISITS`.
Otherwise they execute exactly the requested visits. Each uses a separate
unit-step visit counter and an unsigned circular cursor, changed by a
per-visit command byte choosing `(index - 1) & 255` or `(index + 1) & 255`.
Eight shared recurrence bodies perform volatile writes. Bodies compile
once; entries differ only in their source guard constant (31–36).
This is a fixture input contract, not a proposed bound on Linux work.
The guard adds control flow compared with the earlier mask fixture, so
that fixture's verification counts are not an isolated bound comparison.

Ordinary Clang 18.1.3/LLVM 18, BPF v3 `-O2 -g`, entries
`-fno-jump-tables`, unrolling disabled; C++/libbpf C API harness.
One one-vCPU, 4-GiB KVM guest boots the unchanged canonical image in place.
Each entry loads once against the stock verifier and JIT, budgets unchanged.
The native C entries run separately from BPF, untimed, in the same guest.
For each entry, every requested count from zero through its guard bound
runs with four command patterns (forward/backward/alternating/random),
two recurrence counts (0/112) and dominant targets 0/7. Actual seeds,
inputs, permutations and command bytes are retained. A single-step
recurrence oracle sums signed steps and masks only when reading records.
It emits 0–255 once; execution comparisons cover the valid guarded domains.
Out-of-range return behavior is not executed in this prototype.

Every admitted BPF case restores the map, attaches raw `sys_enter`, calls
`getpid`, detaches and checks sum, final observed and unchanged inputs,
count and commands. Extraction also checks empty sentinels and oracle
periodicity. Final snapshots do not prove every volatile store, fault,
concurrent mutation or Linux behavior. No timing or WK admission gain.

**Result:** One KVM run on Linux 7.1.8 #10 rejected all six entries with
`rc=-7`, `errno=7` (E2BIG). Each first reports
`BPF program is too large. Processed 1000001 insn` against the unchanged
1,000,000 limit ([admission.csv](admission.csv)). These are budget-stopped
counters, not completed verification costs.

| Source bound | Processed instructions | Total states | Peak states | Max states/instruction |
| ---: | ---: | ---: | ---: | ---: |
| 31 | 1,000,001 | 32,349 | 566 | 56 |
| 32 | 1,000,001 | 32,348 | 565 | 56 |
| 33 | 1,000,001 | 32,348 | 565 | 56 |
| 34 | 1,000,001 | 32,348 | 565 | 56 |
| 35 | 1,000,001 | 32,348 | 565 | 56 |
| 36 | 1,000,001 | 32,348 | 565 | 56 |

The [guard-state extract](guard-ranges.csv) explains the limitation. At
bound 31, slot 8 narrows `w1` to 0–31 and slot 9 excludes zero. But the loop
uses the original `r7`, independently masked to 255 at slot 12; its logged
range is still 0–255. The first loop branch retains maximum 255. The log
later explores `R8=32` with `R7` ranging 33–255, beyond the source guard.
All variants show the same separate loop-count range; their first logged
counter beyond the source bound is respectively 32/33/34/35/36/37.
These are abstract verification states, not executed visits.

All six unlinked entries contain 544 bytes, 68 slots, 64 instructions and
eight calls in the same order. Bound 31 has 12 conditionals: separate
upper-bound and zero tests. LLVM combines the other guards into a 32-bit
subtract/unsigned-compare range test; they have 11 conditionals. The
31-to-32 pair differs in 11 bytes; subsequent adjacent pairs differ in two
immediate bytes. All 12 relocation records match
([bound-bytes.csv](bound-bytes.csv)). All 14 LLVM-reported BPF frames are zero.
Native entries are each 289 bytes, with eight calls and ten conditionals.
No entry admitted, so there are no public translated/JIT measurements
and **zero BPF executions**. All [3,312 native checks](native-checks.csv)
match the [oracle](oracle.csv), including 96 empty cases.

**What it teaches:** A source upper bound can constrain a guard temporary
while leaving the actual loop-count register broad after code generation.
This run does not locate an admission threshold between 31 and 36: it
measures lost range information. The earlier mask-31 admission does not
transfer to this guarded form. A next control can compare narrow and wide
captured counts and inspect whether the guard and loop use the same value.
No new runtime guard or work cap is proposed for Linux.

**Data/raw:**
[results/proto-bpf-loop-contiguous-count-bound-20261010/](../../../../../results/proto-bpf-loop-contiguous-count-bound-20261010)
retains 80 gzip files (4,488,941 bytes): compiler output, seven executed
source snapshots, KVM output, full stock verifier logs and generated work,
plus a separate post-run inspection script and its output. The six complete
rejection logs are 664,816 bytes (bound 31) and 664,867 bytes each (32–36).
The archive preserves 24 generated files (4,349,224 uncompressed bytes).
The adjacent 19 CSVs total 383,935 bytes, each below 1 MB. Alongside linked
extracts, [checks.csv](checks.csv), [functions.csv](functions.csv) and
[jit-entries.csv](jit-entries.csv) explicitly have zero data rows;
[execution.csv](execution.csv) records the executed scope.
[proof-delta.csv](proof-delta.csv), [code.csv](code.csv), [elf.csv](elf.csv),
[ir.csv](ir.csv), [frontend.csv](frontend.csv), [stack.csv](stack.csv),
[native-functions.csv](native-functions.csv), [inputs.csv](inputs.csv),
[permutations.csv](permutations.csv) and [walks.csv](walks.csv) retain code
and input details. Raw remains; byte-exact archived work retires only after
this analysis and CSVs are pushed. No canonical IR/BTF/image copy, kernel/product change,
bytecode rewriting or whole-image batch. WK's guest helper transports
only this small fixture.

```sh
python3 experiments/proto/archive/loops/bpf-loop-contiguous-count-bound/run.py --out results/proto-bpf-loop-contiguous-count-bound-NEW
python3 experiments/proto/archive/loops/bpf-loop-contiguous-count-bound/extract.py --out results/proto-bpf-loop-contiguous-count-bound-NEW --csv-dir archive/experiments/proto/archive/loops/bpf-loop-contiguous-count-bound
python3 experiments/proto/archive/loops/bpf-loop-contiguous-count-bound/inspect-bound.py --out results/proto-bpf-loop-contiguous-count-bound-NEW --csv-dir archive/experiments/proto/archive/loops/bpf-loop-contiguous-count-bound
```
