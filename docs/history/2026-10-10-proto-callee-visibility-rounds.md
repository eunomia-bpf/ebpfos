# Callee visibility — retained report

Commands retain their original repository working-directory context.

## Original README

# Callee visibility and inlining

**Question.** Does seeing a real callee before optimization remove the
call-boundary spills measured in the live-value prototype, while retaining
the call? How much more does ordinary LLVM inlining recover?

**Setup.** Six small source programs, one real KVM guest, one vCPU,
`-cpu host`, canonical stock Linux image
`/workspaces/canonical/20261006-2d3e88d9f/image.bzImage` (source `2d3e88d9f`,
guest reports 7.1.8). Clang/LLVM 18.1.3, BPF v3, `-O2`. Reuse the
[live-value fixture](../../experiments/proto/archive/performance/call-live-values/work.bpf.c) with four and sixteen
volatile inputs. The callee writes an observable field and returns `i ^ 1`;
all inputs contribute to unsigned arithmetic after the return.

For each input count: an opaque declaration with the real callee linked after
caller optimization; the same callee body visible at O2 but marked `noinline`;
and the visible body with ordinary O2 inlining allowed. All callers use the
same frontend optimization pipeline and no later optimizer after linking.
Compiler remarks confirm the retained calls and ordinary inlining. No hand
effect annotations, bytecode changes or verifier changes are used.

The C++ harness rotates groups and variants over 101 rounds of 1,024 iterations,
subtracting an unattached `getpid` baseline from task hardware CPU-cycle counts
(user/kernel included, hypervisor excluded). Comparisons are paired within each
round. All 606 timed sums and final field writes matched the native arithmetic
oracle. The stock verifier admitted every program. Exact loaded JIT bytes and
lengths, optimized IR and LLVM stack metadata are retained.

**Result (2026-10-10).**

| Live inputs | Callee | Cycles per iteration | BPF stack bytes | Spill stores/loads | JIT bytes |
|---|---|---:|---:|---:|---:|
| 4 | Opaque | 14.924 | 16 | 2/2 | 222 |
| 4 | Visible, call retained | 14.795 | 16 | 2/2 | 222 |
| 4 | Inlined | 7.088 | 0 | 0/0 | 141 |
| 16 | Opaque | 40.822 | 120 | 15/15 | 477 |
| 16 | Visible, call retained | 41.053 | 120 | 15/15 | 477 |
| 16 | Inlined | 31.104 | 0 | 0/0 | 290 |

The opaque and visible callers have identical emitted BPF bytes before
relocation, despite stronger inferred function attributes in the visible IR.
Paired visibility savings were +0.034 and −0.039 cycles; their middle-half
ranges straddle zero. Inlining saved **7.777 and 10.058 cycles** per iteration
(middle halves 7.146–8.268 and 9.409–10.772). Both sixteen-input call variants
used the stock private stack; inlining removed its spill storage and pointer
save around calls.

**What it teaches.** Body visibility and removal of a call boundary are
different optimizations. Here, keeping the call kept the return dependency,
preserved-register allocation and spills. Inlining removed those constraints
and changed scheduling. This volatile, effectful fixture does not establish
that visibility never benefits retained calls, a price per spill, or whole
kernel performance. Frequency, scheduling and final code addresses remain
host controlled; retained-call timing differences do not establish a gain.

**Raw path.** `results/proto-callee-visibility-20261010/`: compressed commands,
inlining remarks, optimized IR, BPF stack sizes/object/disassembly, exact JIT
bytes/disassembly, KVM serial/output, 606 samples and result JSON (about 1.8 MiB).
The canonical image and library are read in place; no canonical IR/BTF is used.

```sh
python3 experiments/proto/archive/performance/callee-visibility/run.py --out results/proto-callee-visibility-NEW
```

Next question: how does outlining a cold error path change stock verifier
proof work and the hot path's registers and stack?
