# Native tail-call cost

**Question.** How much does retaining the dispatcher's call and return cost
in the native baseline used by the closed-target dispatch prototype?

**Setup.** One real KVM guest, one vCPU, `-cpu host` (AMD EPYC 7R12), stock
canonical Linux image at `/workspaces/canonical/20261006-2d3e88d9f/image.bzImage`
(source `2d3e88d9f`, guest reports 7.1.8). Clang 18.1.3 builds the unchanged
[XOR fixture](../../dispatch/closed-dispatch/work.c) twice at `-O2`, with and without
`-fno-optimize-sibling-calls`. The dispatcher calls one target directly or
selects uniformly from 2, 8 or 64 native function pointers. Target bodies
remain out of line. Disassembly confirms a jump versus push/call/pop/return;
the indirect table remains an actual native indirect call.

The C++ harness tests every byte input against the XOR oracle, warms both
variants, and alternates their order over 101 pairs of 4,096 calls. Hardware
CPU-cycle counts include this task's user and kernel execution and exclude
the hypervisor. Absolute medians subtract an empty measurement bracket;
the median of each pair's difference measures the extra cost. Virtual TSC
ticks are retained separately in raw output. All inputs and timed sums match.

**Result (2026-10-10).** Hardware cycles per dispatch:

| Dispatch | Native tail jump | Native call/return | Paired extra | Extra, middle 50% |
|---|---:|---:|---:|---:|
| Direct | 5.702 | 8.705 | 3.003 | 2.981–3.019 |
| Indirect, 2 targets | 8.239 | 10.247 | 2.001 | 1.979–2.043 |
| Indirect, 8 targets | 9.425 | 11.397 | 1.985 | 1.937–2.045 |
| Indirect, 64 targets | 9.918 | 11.974 | 2.058 | 2.020–2.116 |

**What it teaches.** Call structure alone accounts for a measurable 2–3
cycles in this native control. The earlier BPF/native comparison must retain
native tail-call optimization as a legitimate optimization and identify this
structural difference. These numbers cannot be subtracted from an earlier
guest's timings to claim a corrected BPF gap. No BPF tail-call optimization
is implemented or measured here; native userspace dispatch also does not
establish a kernel component's cost. Scheduling and frequency remain host
controlled, and some individual pairs are noisy.

**Raw path.** `results/proto-native-sibling-calls-20261010/`: compressed guest
serial, 404 sample pairs, result JSON, compiler commands, both native object
sets and disassemblies, and the exact measured binary (about 1.7 MiB total).
The canonical image is read in place; no canonical IR or BTF is used.

Run from the repository root with a fresh output directory:

```sh
python3 archive/experiments/proto/archive/native-abi/native-sibling-calls/run.py --out results/proto-native-sibling-calls-NEW
```

Next question: how much of the stock BPF dispatch cost comes from register
saves and stack alignment around its actual JIT call sites?
