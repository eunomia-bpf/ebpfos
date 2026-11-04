# FS-base width and canonicality do not grant pointer authority

Successful segment-base installation and canonical address bits do not
establish a mapped, live object. Narrow and full-width forms also have
different register effects that a compiler cannot merge away.

## What happened

On 2026-10-10 [06d7b659f](https://github.com/eunomia-bpf/ebpfos/commit/06d7b659fa565bb1c068c485f1b26573c732a8c2)
published these native controls. The [saved-run assessment](../history/data/px3-fsbase-width-faults-20261010-01.md)
records GCC 13.3.0/GNU ld 2.42, frozen `b809cfaaf37b` headers and native
Linux build #63 on QEMU 8.2.2/AMD EPYC 7R12, with no BPF execution.

The [native FS-base prototype](../../experiments/proto/archive/native-abi/fsbase-width-faults/README.md)
executed 192 calls in a four-vCPU KVM guest, including 96 hard-timer calls.
Its analysis cites `results/px3-fsbase-width-faults-20261010-01/`; the adjacent
[197-row CSV](../../experiments/proto/archive/native-abi/fsbase-width-faults/measurements.csv)
retains complete values, context checks, timings and a clock-watchdog notice.

All 96 WRFSBASE r32 calls installed the zero-extended low input bits; 64
lost nonzero upper bits. All 192 RDFSBASE r32 outputs cleared the upper
destination bits despite the initialized full-register sentinel. The paired
full read differed in 48 cases. Width therefore changes the machine state
and the returned scalar, even for an input that originally names a page.

Sixteen full-width writes successfully installed the canonical unmapped
guard-page address. The full noncanonical input caused 16 exception-table
recoveries, retaining the known prior base. Its narrow form succeeded after
truncation. These observations distinguish operand width, canonicality,
mapping and failed-write effects. Installation does not establish object
bounds, dereference permission or lifetime. There was no access through FS.

Intel specifies the [write width and noncanonical #GP contract](https://cdrdv2-public.intel.com/874247/334569-090-sdm-vol-2d.pdf#page=9)
and [narrow read zero extension](https://www.intel.com/content/dam/www/public/us/en/documents/manuals/64-ia-32-architectures-software-developer-vol-2b-manual.pdf#page=532).
The measured AMD/KVM recoveries agree with that contract, but the exception
vector was not traced. Flags, selector, original/restored base and context
checks all pass. IRQ masking and restoration contain the changed-base
assembly window; no GS or NMI handling claim follows from this test.

For the compiler, represent each instruction's width and preserve its
actual exception-table continuation. Base reads supply scalars; a later
memory access must retain independently established typed authority. This
is a consequence of the existing KOperation and pointer obligations in
[design.md](../../docs/design.md), not a new verifier rule. No BPF admission or
whole-kernel execution was tested.

## Root cause

The mistaken inference joins four different facts: operand width, canonical
address form, mapping and typed authority. Actual native installation accepts
the unmapped canonical guard, while narrow forms truncate and failed wide
writes retain prior state. No dereference occurred, so this control supplies
no bounds/lifetime permission. [Independent complete-value audit](../../experiments/proto/archive/native-abi/fsbase-width-faults/README.md).

## Options and trade-offs

These compiler alternatives are inferred from the measured forms. Merging
both widths into an address operation simplifies lifting but loses upper
bits and recovery state. Preserving width-specific scalar state and source
exception continuation requires opcode/register modeling and differential
controls, while matching Linux's observable machine state. Promoting the
read scalar to a pointer on successful installation saves analysis but grants
unsupported authority; a later access needs its actual typed base, bounds
and lifetime under stock admission. Adding a mapping test or fault-free
fallback would change source behavior rather than repair lifting. This fits
[Design P1/P3/P4/P8](../../docs/design.md). Complete windows include save/restore and
recovery; their timings select no efficient compiled implementation.

## Decision and rule location

The existing [KOperation and typed-memory design](../../docs/design.md) owns the rule:
preserve instruction state transitions and prove later memory accesses
separately. The [native probe](../../experiments/proto/archive/native-abi/fsbase-width-faults/probe.c)
contains the measured contained assembly window. No new verifier rule or
compiler lowering is established by these observations.

## Notice it early

Pair narrow/full reads and writes with nonzero upper bits, a verified absent
canonical mapping and a noncanonical input. Record prior/restored base and
full destination registers, and distinguish recovery from a traced exception
vector. Test later dereference authority separately; the
[CSV](../../experiments/proto/archive/native-abi/fsbase-width-faults/measurements.csv) retains no FS dereference.

## Related lessons

[SWAPGS ownership](gs-and-nmi-entry-state.md#swapgs-active-base-state),
[scalar per-CPU address facts](percpu-delta.md),
[fault recovery and register state](fault-semantics.md).
