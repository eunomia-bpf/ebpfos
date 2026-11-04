# Address lowering erased an already complete record-copy interface

A read-only pointer argument can describe either an address-word read or a complete record transfer. Selecting the former too early can erase the copy that a later interface analysis needs, leaving the stock verifier with a pointer of the wrong kind. The compiler must preserve the source operation while choosing its argument representation. [Evidence](../../tests/record-copy-regression/README.md).

## What happened

V's [October 11 KOperation reader screen/CSV](../../experiments/v-verifier/KOPERATION-READ-BOUNDS-20261011.md)
repeats the loss of input extent at another ABI boundary. A withdrawn scalar-read
candidate gives three actual checksum/hash prototypes `arg:untrusted`, with
unchanged executable bytes. L1 initializes that void argument with size zero;
`bpf_ebpfos_x86_zeropad_mov64` still requires eight bytes. The same guarded
generic control passes 8,192 separate-native pairs with the existing bounded
prototype and rejects before execution with the candidate's size-zero prototype.
The committed host regression also rejects the candidate. Read-only effects and
unused tied outputs do not preserve a callee's required input extent. Raw:
`results/v-koperation-readers-20261011.tar.gz`; no compiler rule or admission gain.

The [MC-derived repeat and CSV](../../experiments/v-verifier/KOPERATION-READ-BOUNDS-20261011.md)
reproduces the same size-zero rejection in
`results/v-koperation-read-profile-20261011.tar.gz`. The existing 13-case
regression already rejects that candidate; two added controls now use actual
MC-lifter metadata and retain an eight-byte source pointee. Run the committed
input-extent regression before another candidate guest: recorded scalar read
effects describe the operation, not its required input bounds. The retained
bounded control matches 8,192 separate-native pairs across six words; no rule
or whole-image admission gain follows from this recurrence.

On 2026-10-10 WK preparation lost `copy_irq_alloc_info`, admitted in the earlier `212020Z` batch. Linux copies or clears a complete 72-byte record. Address-word preparation expanded its memcpy before the existing record-transfer analysis ran. Later lowering loaded a pointer from the source's first eight bytes and copied through that value; the verifier rejected a destination byte store through an untrusted BTF record. Both rejected and restored bodies had 30 instructions. Commit `9d4e5e8a739449578d9b2b327e8dd9753792cd11` records the correction; `results/u-copy-regression-20261010.tar.gz` retains the original canonical unit, both preparations, commands and stock KVM logs. [Control](../../tests/record-copy-regression/README.md).

The restored original body passed stock admission and separate native-Linux comparison for 256 non-NULL and 256 NULL inputs, comparing all 72 bytes and native guards. This checks private record representations, not shared-object takeover or arbitrary pointer dereferences. The added NULL diagnostic caller initially produced an unnamed global BTF parameter; that failed load and libbpf fallback were retained, then the caller metadata was corrected. WK's next whole-image run must measure the admission delta. [Control and limits](../../tests/record-copy-regression/README.md).

## Root cause

Two analyses were individually applicable, but their order mattered: address preparation destroyed the transfer graph before the complete-copy interface could claim it. Equal instruction counts hid the change in argument meaning. This cause follows the frozen/corrected preparation comparison in `9d4e5e8a`, rather than an inference from the verifier's final store alone. [Pass](../../tools/componentizer/idioms/address_value_arguments.h).

## Options and trade-offs

Giving complete record readers precedence preserves Linux's memcpy, addresses, extent and NULL branch, and retains the bounded writable-memory representation needed by the stock verifier. It costs an explicit interaction between existing analyses; it neither grants write authority nor makes a wide interface fit BPF registers. Applying address-word lowering first keeps that pass simpler but loses the copy interface. Adding a special replacement copy routine would require a new semantic argument and maintenance without repairing the ordering error. The selected ordering fits design P2–P4; dynamic and partial reads still need their own analysis. [Design](../../docs/design.md#required-properties), [pass](../../tools/componentizer/idioms/address_value_arguments.h).

## Decision and rule location

`recordRepresentationReader` now takes precedence both before preparation mutates copies and before later address selection in the [argument pass](../../tools/componentizer/idioms/address_value_arguments.h), committed in `9d4e5e8a`. The original-body regression lives in [tests/record-copy-regression](../../tests/record-copy-regression/README.md); the implementation's [batch work](../history/2026-10-25-implementation-before-organization.md#current-phase-whole-image-batch-failures-fixed-by-cluster) remains responsible for measuring regressions and gains.

## Notice it early

For an admitted body lost after preparation changes, compare argument meaning and transfer operations before comparing counts. Check that a complete copy survives until interface selection, and inspect the first pointer-producing instruction before the rejected store. Keep failed BTF probes as failures. These checks reproduce the observed ordering and diagnostic errors in `9d4e5e8a`. [Control](../../tests/record-copy-regression/README.md).

## Related lessons

[Regressions](regressions-before-new-rules.md), [loaded-pointer provenance](loaded-pointer-is-scalar.md), [unnamed BTF parameters](unnamed-btf-function-parameters.md).
