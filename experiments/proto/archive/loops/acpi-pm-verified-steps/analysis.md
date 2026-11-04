# PM-timer retry result

Raw: `results/proto-acpi-pm-verified-steps-20261012-01/`,
`results/proto-acpi-pm-verified-steps-20261012-02/` and
`results/proto-acpi-pm-verified-steps-20261012-03/`. Attempt 1 emits all
selected objects, then controller compilation returns 1 for a duplicated
port-global definition and misleading loop indentation. No guest runs.
Attempts 2 and 3 each complete separate native and stock-JIT KVM guests,
both controller returns zero. Frozen sources, the reused cut, selected IR,
objects, native disassembly, stack sizes, complete sample/read streams,
verifier logs, commands and serial output remain compressed.

The [fixed priority list](../../../../../archive/experiments/proto/archive/loops/integer-parser-verified-steps/priority.csv) ranks
`acpi_pm_read_verified` seventeenth: WK `20261011T175901Z`, ID 20259,
loop-bound rejection, 12,263 overlapping compiled callers. Other blockers
remain, so there is no predicted isolated admission gain. Existing prototype
READMEs did not measure this root. Its distinctive question is a retry over
three device samples, not a traversal bound. The input is this one leaf from
`/workspaces/canonical/20261006-2d3e88d9f/linked-ir.bc`, read in place.
The later prepared WK module is already pruned; this is a selected
canonical-original comparison, not a compiler-wide prepared-pipeline delta.

The source loads the 32-bit port global before each read, truncates the port
to sixteen bits, takes three 32-bit samples, masks each to 24 bits and retries
on its original strict ordering predicate. It returns the second masked
sample of the first accepted triple. There are no real callees. LLVM MC
decodes the original selected native object: three `IN32rr` instructions,
using DX and defining EAX. No assembly-text matcher or bytecode patch is used.
The observation clone retains those actual instructions, adding event calls
after each source global load and port read. The profiling entry attribute
is removed for standalone native execution.

Native discovers PIIX4 PM device `0000:00:01.3`, vendor/device `8086:7113`,
from PCI configuration: PM base 0x600, timer port 0x608. It enables userspace
port access in this private guest. The uninstrumented original runs 128 times;
its separate values are retained in [native.csv](native.csv). The observation
clone runs another 128 times on the real emulated timer. Its full 384 samples
and corresponding source-global reads feed native and BPF replay comparisons.
All recorded hardware triples accept immediately. The uninstrumented original
reads at different times; its numeric return is only checked for the source
24-bit result range, not claimed equal to a later observed return.

The replay clone replaces just the decoded input primitive and port-global
loads with finite diagnostic providers. Its masks, comparisons, branches and
return remain the source's. The 846 scripted cases cover all 27 orderings
and ties over each of two three-value sets, three upper-byte patterns and
three port words. Longer streams exercise each rejecting comparison,
ascending and wrapping accepted triples, and retry counts
0, 1, 2, 15, 16, 17, 255, 256, 257 and 1,024. Upper port bits are discarded
as in the original sixteen-bit operand. These scripted runs test the source
CPU algorithm with supplied device inputs; they do not execute broken hardware.

The reused C++ cut returns at the actual backedge, after the whole triple and
retry decision. Five conservative saved values plus six adapter slots make
an 88-byte record; the step has no loop. Groups make up to sixteen finite
calls and stop on completion. All BPF functions have zero reported stack bytes.
No retry cap or verifier change is added to the source. Diagnostic providers
bound access to their 4,096-sample and 8,192-event arrays; no exhaustion occurs.

| Calls per entry | BPF slots / JIT bytes | Processed / states | Port / global reads | Pending | Test-run calls |
|---:|---:|---:|---:|---:|---:|
| 1 | 162 / 822 | 196 / 16 | 202,128 / 202,128 | 66,402 | 69,324 |
| 16 | 225 / 1,107 | 271 / 22 | 202,128 / 202,128 | 4,068 | 6,990 |

Unsplit rejects with `-22`, `infinite loop detected at insn 8`, after 46
processed instructions and five states. Failed-load sizes are unavailable,
recorded as zero; its construction record is 48 bytes. Accepted logs verify
`pm_step` and both providers independently; the group also verifies
independently. Every processed-instruction limit is 1,000,000. Work/code
include replay and observation; the private map is 296,008 bytes.

Attempt 2 had already passed 1,948 comparisons, but the first extraction
stopped at its expected independent-step assertion. Cloning inherited hidden
source visibility, so the step was checked in caller context. Restoring
default visibility on the generated adapter repairs that measured contract.
Its emitted `.text` bytes are identical for all three objects; raw
`-03/text-comparison.csv.gz` records the comparison. Code sizes are unchanged.
Step/group work falls from 202/2,060 to 196/271, and states from 17/198 to
16/22. [private-step.csv](private-step.csv) retains attempt 2's distinct
results. Each attempt has its own hardware sample stream; scripted streams
are unchanged. This updates the existing
[independent-function lesson](../../../../../archive/lessons/btf-global-caller-range-loss.md).

Final extraction decodes every binary event and checks both JIT streams
against native: global load, port request, site 0/1/2, complete raw value and
exact order. An independent source-expression model checks the return and
every rejecting/accepted triple. All 1,948 final completions match, zero
errors. Inputs stay unchanged, completed/invalid phases preserve state, and
the result sentinel survives all 70,470 pending returns. Every pending return
follows a complete rejected triple, never a partial sample group. Combined:
404,256 port requests, 404,256 global reads and 76,314 test-run calls.

LLVM/Clang 18.1.3, BPF v3, QEMU 8.2.2, KVM/four CPUs/1 GiB. All four
executed guests run Linux 7.1.8 `b809cfaaf37b-dirty` #63, GCC 13.3.0, built
October 3. Recorded diagnostic stock-verifier image:
`.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage`, SHA-256
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
This differs from WK's current L1 context. Native executes the extracted leaf
in guest userspace; no live kernel timer caller or kernel boot is established.

Finite replay equality is not an all-input or hardware-progress proof. BPF
executes map sample providers, not live port instructions. No admitted port
KOperation, device authority, interruption/timing equivalence or compiled
same-CPU re-entry is established. Observation itself changes device timing.
There is no cycle measurement or product change. Expanded work is removed
only after analysis/CSVs are pushed and archives checked. Next unmeasured
ranked root: `native_sched_clock` (12,263 overlapping compiled callers).
