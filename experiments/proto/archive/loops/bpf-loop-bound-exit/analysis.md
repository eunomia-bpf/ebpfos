# A runtime loop bound versus a constant bound with an early exit

**Question:** With the same requested length of 1–256 records, does a
constant-bounded loop with an early exit change stock verifier work versus
the runtime countdown from the [batch-size prototype](../../dispatch/bpf-dispatch-batch-size/analysis.md)?

**Setup:** Two ordinary C source forms use
`records = (data.records_minus_one & 255) + 1`:

```c
for (unsigned i = 0; i < records; ++i) { body; }
for (unsigned i = 0; i < 256; ++i) { if (i >= records) break; body; }
```

Each combines with tree/unhinted target-0 guard/probability-0.890625 hinted
guard dispatch, and inline/shared eight-step recurrence bodies: 12 entries.
Body IR compiles once per style. Each recurrence step writes a volatile
field; its count is masked to 0–127. Only the loop-form macro differs within
a matched pair. No opaque operations or bytecode rewriting preserve a
source distinction that ordinary optimization removes.

A 64-record block has 57 hot-target selections and one per other target;
hot7 swaps 0/7 while preserving counts/seeds. Four seeds each occur 16 times
in the whole block. Counts are 0 or 112. Each count's Fisher–Yates order uses
`mt19937_64`, `uniform_int_distribution` and seed
`0x72616e646f6d0701 + cohort_index`. The same block order repeats four times
in the 256-record input map and is shared by both distributions and all
entries. Every requested length **1 through 256** is checked once for each
count/distribution/entry; a shorter prefix need not preserve target frequency.

Clang 18.1.3, `-O2 -g`, ordinary LLVM 18 BPF v3; entries use
`-fno-jump-tables`, loops disable unrolling. C++/libbpf C API harness, canonical
static library. One one-CPU, 4-GiB KVM guest boots the canonical image in
place: Linux 7.1.8 #10 SMP PREEMPT Tue Oct 6 18:08:32 UTC 2026, x86-64.
Stock verifier/JIT/budgets are unchanged. Every entry loads once; public
program information supplies loaded code, function lengths and addresses.

The raw `sys_enter` fixture runs its body only for `getpid`. Native C
versions of both guard/inline loop forms run separately against an
independent C++ single-step oracle. Each admitted BPF entry gets a restored
input map, one attached call, detachment and a final-value check. Checks
cover sum, final observed value and unchanged inputs/length field. Extraction
also checks complete repeated-block sums modulo 2^64 and final observed
values. This is a toy source control, not original Linux functions; bounded
matches do not prove all intermediate stores, faults or concurrent behavior.
**No timing is measured.** Rejections remain verdicts; only admitted entries
are executed.

**Result:** **12 stock admissions, 12,288 BPF checks and 2,048 native
checks**, all matching the oracle's 1,024 count/distribution/length cases.
No execution timings were collected. All loads returned rc=0; the retained
errno=22 is a leftover value, not a rejection.

The optimized runtime form has one loop comparison; the early-exit form
retains both the constant and requested-length comparisons. All pairs
change from **47 to 51 ELF slots**, **45 to 49 instructions**, **nine to ten
conditional branches**, with eight direct calls. Entry JIT text grows
**242→274 bytes**, with one extra preserved register (four→five pushes,
three→four pops, one leave). BPF stack metadata stays zero bytes for all
29 emitted functions. Complete inline programs grow **639→643 slots,
3,786→3,818 JIT bytes**; shared grow **483→487 slots, 2,749→2,781 bytes**.
Call ordering and relocation positions change too. This does not isolate
the extra branch's cost.

| Style / dispatch | Runtime processed | Early exit processed | Change | Total states runtime→early | Peak runtime→early |
|---|---:|---:|---:|---:|---:|
| Inline / tree or guard | 35,511 | 34,891 | −620 | 2,197→2,434 | 156→215 |
| Inline / hint | 52,084 | 52,142 | +58 | 2,247→2,248 | 242→244 |
| Shared / tree or guard | 32,850 | 32,230 | −620 | 2,201→2,437 | 157→218 |
| Shared / hint | 49,423 | 49,481 | +58 | 2,250→2,251 | 242→244 |

Instruction budget remains **1,000,000**. Maximum states per instruction
increase 26→29 for tree/guard and remain 31 for hints. Thus fewer processed
instructions coexist with higher total/peak state counts in the unhinted
forms. The hint's processed-instruction penalty increases 16,573→17,251
per style; the early exit does not restore the preceding constant-length
fixture's hint saving. These are whole-program stock statistics, not
verification time, memory bytes, cycles or a demonstrated pruning cause.

A post-run reporting bug initially counted one fewer push per JIT entry:
operand-free `endbr64` let the multiline whitespace regex consume the next
instruction. The parser is repaired; [inspect.py](inspect.py) regenerates
JIT/native CSVs from saved disassembly. Original executed `run.py.gz` and
`results.json.gz` remain unchanged; the corrected runner, inspection script,
correction table and inspection JSON are saved separately. Branch/call/pop
counts and native-function counts did not change; no guest rerun was needed.
[Parser lesson](../../../../../archive/lessons/px2-disassembly-operandless-lines.md).

**What it teaches:** This explicit constant bound survives optimization
and trades extra code/register state for slightly less processed work only
in unhinted dispatch. Total and peak states move in the opposite direction.
No single one of those counts defines a better generic loop form, nor does
this finite control establish a runtime or WK gain.
[Lesson](../../../../../archive/lessons/px2-loop-exit-proof-work-versus-states.md).

**Data/raw:** Compressed raw output:
[results/proto-bpf-loop-bound-exit-20261010/](../../../../../results/proto-bpf-loop-bound-exit-20261010).
**17 adjacent CSVs total 569,243 bytes**:
[checks.csv](checks.csv) (12,288 compact matches),
[native-checks.csv](native-checks.csv) (2,048), [oracle.csv](oracle.csv)
(1,024 expected sums/final fields), [inputs.csv](config.csv) (256 base
records), [permutations.csv](permutations.csv) (two),
[admission.csv](admission.csv) (12), [proof-delta.csv](proof-delta.csv) (six),
[functions.csv](functions.csv) (114), [native-functions.csv](native-functions.csv)
(ten), [ir.csv](ir.csv) (12), [frontend.csv](frontend.csv) (12),
[code.csv](code.csv) (six), [elf.csv](elf.csv) (12),
[jit-entries.csv](jit-entries.csv) (12 corrected), [stack.csv](stack.csv)
(29), [execution.csv](execution.csv) (one),
[inspection-correction.csv](inspection-correction.csv) (12).

Raw is **4,318,347 bytes in 218 compressed files**: seven executed sources,
compiler/IR/objects/loader, full KVM serial/archive, every checked value,
verifier logs, public JIT/native code, initial report, post-run inspection
and repaired runner snapshots. Raw work retires only after analysis/extracts are pushed; compressed
evidence remains. No canonical IR/BTF/image copy, product/kernel edit or
whole-image batch. WK's existing guest helper carries only this fixture.

```sh
python3 experiments/proto/archive/loops/bpf-loop-bound-exit/run.py --out results/proto-bpf-loop-bound-exit-NEW
python3 experiments/proto/archive/loops/bpf-loop-bound-exit/extract.py --out results/proto-bpf-loop-bound-exit-NEW --csv-dir experiments/proto/archive/loops/bpf-loop-bound-exit
python3 experiments/proto/archive/loops/bpf-loop-bound-exit/inspect.py --out results/proto-bpf-loop-bound-exit-NEW --csv-dir experiments/proto/archive/loops/bpf-loop-bound-exit
```

**Next:** Does replacing the early-exit comparison `i >= records` with
`i == records` let LLVM simplify the loop or change stock proof work?
