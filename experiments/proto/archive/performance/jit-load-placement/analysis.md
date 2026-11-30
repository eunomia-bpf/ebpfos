# Repeated resident JIT loads

**Prototype; zero image-function admission credit.** Canonical KVM Linux 7.1.8
#10 from `2d3e88d9f`, one vCPU, `-cpu host`, 4 GiB; AMD EPYC 7R12 host.
Clang/LLVM 18.1.3, BPF v3, `-O2`, one linked object without post-link optimization/
bytecode changes. [Cold-error fixture](../../native-abi/cold-error-outlining/analysis.md):
worker returns `x ^ 1`; low byte 255 fills/folds volatile 128-byte array in two
bounded loops, in worker or global error callee.

Load eight copies per variant separately, retaining all 16, each with its own
map/verifier log. For hot-only, one-error-in-256 and all-error cohorts, rotate
replica/alternate entry order over 101 rounds; four warm batches, then 4,096
calls per timed `getpid`. Hardware task cycles include user/kernel, exclude
hypervisor; subtract unattached baseline; pairing cancels baseline. Attach/
detach/map operations excluded; TSC ticks separate.

All 16 loads pass stock limits; all 4,848 sums match native unsigned arithmetic.
Inline/outlined processed counts: 49,427/49,445; states 596, peak 589, max four,
limit 1,000,000. Inline: 47 BPF slots/252 JIT bytes/128-byte worker frame.
Outlined: 51 slots/284 bytes/zero worker frame, 128-byte error frame.
Both use stock private array storage. Instruction shapes/function sizes match
within variants after normalizing local branch offsets/address operands;
exact bytes retained. Code/loop/private-frame/map addresses differ.

| Replica | Inline all-error cycles | Outlined | All-error paired saving (middle half) | Hot paired saving |
|---|---:|---:|---:|---:|
| 0 | 120.615 | 111.716 | +8.871 (+8.706 to +9.186) | +0.996 |
| 1 | 105.814 | 111.724 | −5.900 (−6.134 to −5.611) | +1.028 |
| 2 | 120.641 | 110.739 | +9.918 (+9.699 to +10.248) | +0.994 |
| 3 | 106.802 | 110.765 | −3.980 (−4.127 to −3.609) | +2.012 |
| 4 | 106.794 | 125.591 | −18.793 (−19.260 to −18.655) | +2.037 |
| 5 | 106.805 | 125.602 | −18.758 (−19.063 to −18.575) | +1.992 |
| 6 | 105.844 | 111.732 | −5.919 (−6.109 to −5.627) | −1.008 |
| 7 | 106.783 | 109.761 | −3.002 (−3.230 to −2.841) | +1.001 |

Cycles/input; positive savings favor outlining; ranges are middle halves of
101 pairs. Rare-error medians: −0.978 to +1.991. Each replica excludes zero in
all cohorts, yet hot/all-error signs change across copies; all-error spread
28.712 cycles exceeds within-copy spreads without compiler/verifier changes.

**Open:** code alignment/prediction, private-stack/map placement and temporal
causes are not separated; host scheduling/frequency uncontrolled. One load's
narrow timing spread establishes neither stable outlining gain nor product performance.

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Prototype resident-load timing control | 0 image functions | All 4,848 sums match native oracle |

[Raw compressed KVM/verifier logs, samples, IR/stack/object/JIT/address diagnostics](../../../../../results/proto-jit-load-placement-20261010)
(about 2 MiB); `results.json.gz` includes paired spreads/backedges/shapes.
Canonical inputs stay in place.
[Full record, command and alignment follow-up](../../../../../archive/history/2026-10-10-proto-jit-load-placement-rounds.md).
[Preservation audit](../../../../../results/docs-cleanup-jit-load-placement-20261010.tar.gz).
