# Repeated loop calls — retained report

Commands retain their original repository working-directory context.

## Original README

# Repeated bounded-loop calls and verifier work

**Question:** How much stock verifier work do repeated call sites add when the same bounded loop is static, compared with an independently verified global callee?

**Setup:** Ten small source programs: static/global pairs with 1, 2, 8, 32 and 128 call sites. LLVM 18.1.3, O2, BPF v3, ordinary program BTF; canonical stock Linux 7.1.8 #10 (`2d3e88d9f`) in one-vCPU KVM, 4 GiB. A noinline callee masks its count to six bits, then repeats unsigned `x = x * 1664525 + 1013904223`, with loop unrolling disabled. The caller sums results for seeds `seed + i`; its fixed loop is fully unrolled by Clang. Volatile input loads keep the source calls present. Each entry attaches to raw `sys_enter`, filtered to `getpid`. Level-one verification uses an 8 MiB buffer; every retained log is complete and under 200 bytes.

Disassembly confirms the requested number of calls, a **single identical nine-slot callee body in all ten objects**, and identical caller instruction bytes within each pair before ELF relocations. Static/global BTF linkage and call relocation metadata differ. This uses source compilation, with no bytecode rewriting or verifier change.

**Result:** All ten objects loaded, with named independent `recurrence` success for every global version. Each matched 2,048 native C++ oracle cases executed in KVM: **20,480 matches**. Inputs cover counts 0–63 and large raw counts with the same low-bit range, crossed with sixteen seeds including unsigned wraparound. Count and seed fields also remained unchanged.

| Call sites | Emitted / translated slots, either linkage | Processed instructions, static / global | Total / peak states, static | Total / peak states, global | JIT bytes, either linkage |
|---:|---:|---:|---:|---:|---:|
| 1 | 19 | 338 / 330 | 7 / 7 | 6 / 6 | 121 |
| 2 | 25 | 676 / 337 | 13 / 13 | 7 / 7 | 148 |
| 8 | 61 | 2,684 / 373 | 54 / 54 | 10 / 10 | 294 |
| 32 | 205 | 10,708 / 517 | 214 / 214 | 22 / 22 | 846 |
| 128 | 781 | 42,804 / 1,093 | 854 / 854 | 70 / 70 | 3,054 |

Maximum states per instruction were 3 for every global, 3 for the two smallest statics, and 4 for the remaining statics. Across measured counts 2, 8, 32 and 128, each additional call site adds exactly 334 processed instructions for static linkage, versus six for global linkage. At 128 sites the static proof uses about 39 times the instruction work. Neither reaches the stock 1,000,000 processed-instruction limit. These are verifier work counts, not execution cycles or wall-clock load timings; no universal growth law or limit-crossing extrapolation is claimed.

**What it teaches:** Sharing emitted callee code does not by itself share caller-context proof work. An independently bounded global makes repeated verification much cheaper in this fixture, while both versions still execute all calls and have equal emitted/JIT sizes. This complements the [caller-bound prototype](../../experiments/proto/archive/loops/global-loop-bounds/analysis.md): independent verification helps only when the callee itself has enough information to prove its operations. The count mask defines this toy operation; imposing it on arbitrary Linux loops would change semantics. No Linux function admission or product compiler fix is claimed. [Lesson](../lessons/px2-repeated-loop-proof-work.md).

**Raw:** [results/proto-repeated-loop-calls-20261010/](../../results/proto-repeated-loop-calls-20261010) (~2.9 MiB, compressed): exact executed sources/runner, optimized IR, objects, symbols/disassembly, caller byte comparisons, loader builds, KVM serial/archive, complete verifier logs, all native comparisons and summary. The canonical image/library were read in place; no canonical IR/BTF/image copy or whole-image batch.

```sh
python3 experiments/proto/archive/loops/repeated-loop-calls/run.py --out results/proto-repeated-loop-calls-rerun
```

Next: if a loop and its caller are static, do several execution paths that reach one common call site share more verifier work than distinct call sites with the same input ranges?
