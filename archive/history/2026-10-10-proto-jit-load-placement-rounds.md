# Jit load placement — retained report

Commands retain their original repository working-directory context.

## Original README

# Repeated resident JIT loads

**Question.** Does the cold-path comparison give a consistent cycle cost
across repeated stock JIT loads of the same BPF object in one guest?

**Setup.** The [previous cold-error control](../../experiments/proto/archive/native-abi/cold-error-outlining/analysis.md)
retained its source bodies: a direct worker returns `x ^ 1`, except when the
low byte is 255, when two bounded loops fill and fold a volatile 128-byte
array. The array/loops are either inlined into the worker or placed in a
global error callee. Clang/LLVM 18.1.3, BPF v3, `-O2`; one linked object,
no post-link optimization or bytecode edits. The C++ harness loads eight
copies of each entry separately and keeps all 16 resident. Each has its own
map and stock verifier log. Native unsigned arithmetic computes expected sums.

One real KVM guest: canonical stock image
`/workspaces/canonical/20261006-2d3e88d9f/image.bzImage`, source `2d3e88d9f`,
Linux 7.1.8 #10, one vCPU, `-cpu host`, 4 GiB; host AMD EPYC 7R12. For each
of hot-only, one-error-in-256 and all-error inputs, 101 rounds rotate the
replica visited first and alternate the entry measured first. Each timed
`getpid` runs 4,096 worker calls, after four warm batches. Task hardware
cycles include user/kernel time, exclude the hypervisor and subtract an
unattached syscall baseline; paired savings cancel that baseline. Attach,
detach and map operations are outside the timing bracket. TSC ticks are
retained separately. This is a synthetic compiler control.

**Result (2026-10-10).** All 16 loads passed unchanged stock verification;
all 4,848 timed sums matched. Every inline entry processed 49,427 verifier
instructions; every outlined entry processed 49,445. Both explored 596
states, peak 589, maximum four per instruction, limit 1,000,000.

Copies within each variant had identical function sizes and instruction
sequences after reporting local branch targets as offsets and ignoring map,
private-frame and external-call address operands. Exact bytes are retained.
Inline: 47 translated BPF slots, 252 JIT bytes, worker frame 128 bytes.
Outlined: 51 slots, 284 JIT bytes, worker frame zero, error frame 128 bytes.
Code addresses, loop alignment, private-frame addresses and map addresses
varied across copies. Both variants use stock private storage for the array.

Cycles per input below; positive paired saving means outlining was faster.
The parenthesized range is the middle half of the 101 paired samples.

| Replica | Inline, all errors | Outlined, all errors | All-error paired saving (middle half) | Hot-only paired saving |
|---|---:|---:|---:|---:|
| 0 | 120.615 | 111.716 | +8.871 (+8.706 to +9.186) | +0.996 |
| 1 | 105.814 | 111.724 | -5.900 (-6.134 to -5.611) | +1.028 |
| 2 | 120.641 | 110.739 | +9.918 (+9.699 to +10.248) | +0.994 |
| 3 | 106.802 | 110.765 | -3.980 (-4.127 to -3.609) | +2.012 |
| 4 | 106.794 | 125.591 | -18.793 (-19.260 to -18.655) | +2.037 |
| 5 | 106.805 | 125.602 | -18.758 (-19.063 to -18.575) | +1.992 |
| 6 | 105.844 | 111.732 | -5.919 (-6.109 to -5.627) | -1.008 |
| 7 | 106.783 | 109.761 | -3.002 (-3.230 to -2.841) | +1.001 |

Rare-error paired medians ranged from −0.978 to +1.991 cycles. Within each
replica, middle-half paired ranges excluded zero for all three cohorts.
Across replicas, even the sign of the hot and all-error comparisons changed.

**What it teaches.** Holding the guest, object, input count and measurement
recipe fixed did not produce one call cost. The all-error paired result
spanned 28.712 cycles across resident copies, much wider than each copy's
middle-half range. That variability did not require different compiler output
or different verifier work. A narrow timing range for one load does not
establish a stable compiler speedup. This control does not separate code
alignment, branch prediction, private-stack/map placement or temporal effects;
host scheduling and frequency remain uncontrolled. It establishes neither a
universal outlining gain nor a product performance result.

**Raw path.** `results/proto-jit-load-placement-20261010/` (about 2 MiB,
compressed): KVM serial/archive, 16 verifier logs, 4,848 timing samples,
optimized IR, LLVM stack metadata, object/harness, exact JIT bytes and
addressed disassembly. `results.json.gz` reports paired spreads, function
addresses, loop backedges and instruction shapes. Canonical inputs stay in place.

```sh
python3 experiments/proto/archive/performance/jit-load-placement/run.py --out results/proto-jit-load-placement-NEW
```

Next question: can native source-level loop alignment controls separate
instruction fetch/branch effects from memory placement without changing stock BPF?
