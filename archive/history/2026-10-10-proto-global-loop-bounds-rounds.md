# Global loop bounds — retained report

Commands retain their original repository working-directory context.

## Original README

# Caller loop bounds across a global BPF call

**Question:** Does a caller's masked or constant count bound help the stock verifier when the loop is in a separately verified global function?

**Setup:** Six small source fixtures, LLVM 18.1.3/O2/BPF v3, canonical stock Linux 7.1.8 #10 (`2d3e88d9f`) in one-vCPU KVM, 4 GiB. A noinline callee repeats unsigned `x = x * 1664525 + 1013904223` for `n` iterations, with unrolling disabled. Caller either passes `data.count & 63` or constant 63. Callee linkage is global or static. Two additional globals explicitly bound their own source: return the seed when `n > 63`, or use `n & 63`. Each object has ordinary program BTF and one raw `sys_enter` entry filtered to `getpid`; no optional BTF fallback or verifier change.

Global/static masked-count callees emitted **identical eight-slot loop bytes**. LLVM specialized the static constant-count callee to a fixed countdown and removed its count parameter; the global retained both scalar parameters. Thus the masked pair isolates the verification-boundary difference more closely than the constant pair.

**Result:** Four objects loaded; each matched 2,048 native C++ oracle cases in KVM, 8,192 total. Counts cover 0–63 and large raw values whose low bits cover the same range, crossed with sixteen seeds including wraparound values. The harness also checks that input count/seed remain unchanged. Rejected objects were not executed.

| Callee / caller count | Emitted slots, whole object / callee | Stock verdict | Processed instructions | Total / peak states | Native matches |
|---|---:|---|---:|---:|---:|
| Global / masked | 19 / 8 | Reject, instruction-work limit | 1,000,001 | 10,003 / 10,003 | 0 |
| Static / masked | 19 / 8 | Load | 336 | 8 / 8 | 2,048 |
| Global / constant 63 | 18 / 8 | Reject, instruction-work limit | 1,000,001 | 10,003 / 10,003 | 0 |
| Static / constant 63 | 17 / 8 | Load, LLVM specialization | 327 | 9 / 9 | 2,048 |
| Global, own source guard / masked | 20 / 9 | Load, named global safe | 332 | 7 / 7 | 2,048 |
| Global, own source mask / masked | 20 / 9 | Load, named global safe | 332 | 6 / 6 | 2,048 |

Accepted translated counts equal emitted counts; JIT sizes are 121/113/127/125 bytes in table order. Maximum states per instruction are 4 for both rejects/static constant, 3 for the other accepted cases.

Initial level-one logs filled their 32 MiB buffers for both rejects: `load_rc=-28` (`ENOSPC`), despite retained tails showing the 1,000,001-instruction limit. Only these two objects were re-loaded in a second stock KVM guest with `BPF_LOG_STATS` (level 4), a 1 MiB log and identical object bytes. Both returned `-7` (`E2BIG`), explicitly reporting the same processed count and states. Original buffer failures remain in raw evidence. Logging changed; program/verifier budgets did not.

**What it teaches:** Ordinary scalar global prototypes did not carry either caller bound into independent loop verification. The same loop instructions passed in static caller context. Bounds visible in a global's own source also passed. This measures a compilation/verification partition constraint, not a proposed scalar-range contract or kernel admission gain. The guard/mask fixtures define different behavior for out-of-range callee inputs; inserting them into arbitrary kernel code would change semantics. They are source controls, not product lowerings or WK fixes. [Lesson](../lessons/px2-global-loop-caller-bounds.md).

**Raw:** [results/proto-global-loop-bounds-20261010/](../../results/proto-global-loop-bounds-20261010) (~8.3 MiB, compressed): exact sources, optimized IR, objects/symbols/disassembly, loader builds, both KVM serial/archive sets, original and statistics-only verifier logs, every native comparison and summaries. Canonical image/library read in place; no canonical IR/BTF/image copy or whole-image batch.

```sh
python3 experiments/proto/archive/loops/global-loop-bounds/run.py --out results/proto-global-loop-bounds-rerun
```

Next: for repeated calls to the same static bounded loop, how does stock proof work grow compared with one independently bounded global callee?
