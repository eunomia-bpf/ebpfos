# Cold error outlining — retained report

Commands retain their original repository working-directory context.

## Original README

# Outlining a cold error path

**Question.** Does putting a cold path in its own function reduce stock
verifier work, or improve the hot worker's stack use and cycles?

**Setup.** Two small source variants, each loaded separately in one real KVM
guest with one vCPU and `-cpu host`. Canonical stock Linux image
`/workspaces/canonical/20261006-2d3e88d9f/image.bzImage` (source `2d3e88d9f`,
guest reports 7.1.8), Clang/LLVM 18.1.3, BPF v3, `-O2`. A raw syscall tracepoint
calls a global worker for each input. The worker returns `x ^ 1`, except for
low byte 255, where it fills and folds a volatile 128-byte local array through
two bounded 16-iteration loops. That error path is either always inlined into
the worker or retained as a global direct callee. The branch has an LLVM
unlikely hint; the verifier still checks both paths.

The C++ harness loads one entry at a time from the same object to retain an
individual verifier log. It then alternates the two entries over 101 pairs
per cohort: hot-only inputs, one error in 256 inputs, and all-error inputs.
Each measured entry processes 4,096 inputs. Hardware cycles count task
user/kernel execution, exclude the hypervisor, and subtract an unattached
`getpid` baseline; paired differences cancel that baseline. All 606 timed
sums match the native arithmetic oracle. Virtual TSC ticks remain separate.

**Result (2026-10-10).** Both versions passed unchanged stock verification:

| Placement | Processed verifier instructions | Total/peak states | Worker BPF stack | Worker JIT bytes | Total JIT bytes |
|---|---:|---:|---:|---:|---:|
| Error path inside worker | 49,427 | 596/589 | 128 bytes | 137 | 252 |
| Separate error function | 49,445 | 596/589 | 0 bytes | 55 | 284 |

Maximum states per instruction were four; the processed-instruction limit
remained 1,000,000. The outlined error function retains the 128-byte BPF frame
and 114 JIT bytes. The inline worker uses the stock private stack and sets its
per-CPU `%r9` frame pointer even on the hot branch. The outlined worker needs
no local stack storage; its cold callee sets that pointer only when called.
Neither worker saves other preserved registers. Both still keep a machine
frame pointer and return through `leave; ret`.

| Execution cohort | Inline cycles/input | Outlined cycles/input | Paired saving from outlining, median (middle half) |
|---|---:|---:|---:|
| Hot only | 11.448 | 11.491 | −0.024 (−0.224 to +0.095) |
| One error in 256 | 12.035 | 12.011 | +0.015 (−0.055 to +0.118) |
| All errors | 106.691 | 135.460 | −27.845 (−29.688 to −21.583) |

**What it teaches.** Outlining moved stack storage and shrank the worker but
did not reduce explored states or establish a hot-path speedup. The worker was
already independently verified; moving its small bounded loops into another
global function changed total proof work by only 18 instructions. Total code
grew by 32 JIT bytes, and the all-error workload became slower.

The initial 512-input run also matched all 606 sums. Its hot/rare timing
spreads included zero, and its paired all-error penalty was 4.396 cycles rather
than 27.845. Batch size, actual code/private-stack addresses, and measurement
windows changed between guests. These results do not isolate a universal
call price or establish which of those factors caused the changing penalty.
Host scheduling/frequency remain uncontrolled. This synthetic control does
not predict verifier gains for large Linux functions.

**Raw paths.** `results/proto-cold-error-outlining-long-20261010/` and
`results/proto-cold-error-outlining-20261010/` retain both guests, individual
verifier logs, all 1,212 timing samples, LLVM stack metadata, optimized IR,
BPF objects, exact JIT bytes/disassembly and result JSON, compressed (about
3.6 MiB together). Canonical image and library stay in place.

```sh
python3 experiments/proto/archive/native-abi/cold-error-outlining/run.py --out results/proto-cold-error-outlining-NEW
```

Next question: how much do JIT loop alignment, private-stack placement and
branch prediction contribute to the changing all-error cost?
