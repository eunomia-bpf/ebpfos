# Outlining a cold error path

**Prototype; zero image-function admission credit.** One-vCPU KVM, `-cpu host`,
canonical `/workspaces/canonical/20261006-2d3e88d9f/image.bzImage`, Linux 7.1.8
from `2d3e88d9f`; Clang/LLVM 18.1.3, BPF v3, `-O2`. Raw syscall tracepoint
calls a global worker returning `x ^ 1`; low byte 255 instead fills/folds a
volatile 128-byte array in two bounded 16-iteration loops. Error path is
always inlined or a global direct callee. LLVM unlikely hint does not exempt
either path from verification.

Load entries separately from the same object for individual logs. Alternate
entries over 101 pairs per cohort; each processes 4,096 inputs. Task hardware
cycles include user/kernel, exclude hypervisor; subtract unattached `getpid`;
paired differences cancel baseline. Virtual TSC ticks remain separate.
Both variants pass stock verification; all 606 sums match native arithmetic.

| Placement | Processed instructions | Total/peak states | Worker BPF stack | Worker JIT bytes | Total JIT bytes |
|---|---:|---:|---:|---:|---:|
| Inside worker | 49,427 | 596/589 | 128 | 137 | 252 |
| Separate error function | 49,445 | 596/589 | 0 | 55 | 284 |

Max states/instruction: four; limit unchanged at 1,000,000. Outlined error
callee retains 128-byte frame/114 JIT bytes. Inline worker sets stock private
`%r9` frame pointer even hot; outlined worker leaves setup to cold callee.
Neither saves other preserved registers; both retain frame pointer/`leave; ret`.

| Cohort | Inline cycles/input | Outlined | Paired saving, median (middle half) |
|---|---:|---:|---:|
| Hot only | 11.448 | 11.491 | −0.024 (−0.224 to +0.095) |
| One error in 256 | 12.035 | 12.011 | +0.015 (−0.055 to +0.118) |
| All errors | 106.691 | 135.460 | −27.845 (−29.688 to −21.583) |

Outlining shrinks worker/moves stack, but keeps explored states, adds 18
processed instructions/32 JIT bytes, and establishes no hot speedup.
Initial 512-input guest also matches 606 sums; hot/rare spreads include zero,
all-error penalty 4.396 cycles versus 27.845. Batch size, code/private-stack
addresses and measurement windows differ; causation is unresolved.

**Open:** alignment, prediction, memory placement and temporal effects.
Uncontrolled host frequency/scheduling and synthetic inputs establish neither
universal call/spill prices nor verifier gains for large Linux functions.

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Prototype cold-path outlining control | 0 image functions | All 1,212 sums across both guests match native oracle |

[4,096-input raw logs/diagnostics/samples](../../../../../results/proto-cold-error-outlining-long-20261010);
[512-input raw records](../../../../../results/proto-cold-error-outlining-20261010)
(compressed, about 3.6 MiB together). Image/library stay in place.
[Full record and command](../../../../../archive/history/2026-10-10-proto-cold-error-outlining-rounds.md).
[Proof-work lesson](../../../../../archive/lessons/px2-cold-outlining-proof-work.md).
[Preservation audit](../../../../../results/docs-cleanup-cold-error-outlining-20261010.tar.gz).
