# FS-base width and canonicality do not grant pointer authority

The [native FS-base prototype](../../experiments/proto/fsbase-width-faults/README.md)
executed 192 calls in a four-vCPU KVM guest, including 96 hard-timer calls.
Its analysis cites `results/px3-fsbase-width-faults-20261010-01/`; the adjacent
[197-row CSV](../../experiments/proto/fsbase-width-faults/measurements.csv)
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
[design.md](../design.md), not a new verifier rule. No BPF admission or
whole-kernel execution was tested.
