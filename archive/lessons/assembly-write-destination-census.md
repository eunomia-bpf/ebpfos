# Assembly outputs and scalar globals disappeared from the write census

Counting only explicit field stores omits writes performed through inline-assembly destination operands and writes to scalar globals. A missing label can then conceal the source write that a verifier diagnostic concerns.

## What happened

On 2026-10-06, 8a6a710a used LLVM InlineAsm::ParseConstraints and ConstraintInfo::hasArg to locate indirect output destinations, and recorded scalar/global stores. Field-write roots rose from 541 to 597; 224 roots had global writes, including per-CPU __preempt_count. First-failure associations rose from 336 to 339 of 367 classified historical failures. The recorded readonly-write diagnoses all had a write/escape/native-mutation candidate, without proving their causes. Twenty-nine host fixtures passed; a separate [invalid assembly fixture](invalid-inline-assembly-fixture.md) was corrected and its diagnostic retained. Raw: `results/m2-idiom-memory-outputs-20261006.tar.gz`. This read-only measurement changed neither lowering nor the stock verifier and ran no new KVM experiment. [October 6 round](../history/m2-busybox-unified-rounds.md#2026-10-06-census-of-assembly-memory-outputs-and-global-writes), [commit](https://github.com/eunomia-bpf/ebpfos/commit/8a6a710a).

The separate [scalar port-effect lesson](scalar-port-callback-effects.md) records the opposite 2026-10-10 error: conservative assembly effects invented possible callback-storage access for decoded scalar I/O. Precise storage effects still preserve register changes and string I/O; unresolved writes keep the bindings open.

## Root cause

An IR-store-only view omitted source writes represented by assembly constraints and non-record storage. Register outputs consume no call argument, so output position alone is also an unreliable argument index. [October 6 round](../history/m2-busybox-unified-rounds.md#2026-10-06-census-of-assembly-memory-outputs-and-global-writes), [commit](https://github.com/eunomia-bpf/ebpfos/commit/8a6a710a).

## Options and trade-offs

Explicit-store counting is simple but incomplete. Treating every operand or memory clobber as a destination invents writes. Parsed indirect outputs identify actual destinations with compiler-analysis effort; input-only operands, bare clobbers and stack outputs do not grant field authority. Preserving actual widths, ordering and per-CPU context fits [kernel writes](../history/idioms/kernel-writes.md); stock acceptance still requires real pointer bounds and permission. No runtime speed result follows. [October 6 round](../history/m2-busybox-unified-rounds.md#2026-10-06-census-of-assembly-memory-outputs-and-global-writes), [commit](https://github.com/eunomia-bpf/ebpfos/commit/8a6a710a).

## Decision and rule location

The census retained structural constraint parsing and separate field/global labels. [Design source write sets](../../docs/design.md) derive exact operations; compiler assembly lifting must preserve their semantics rather than manufacture broader permission. [October 6 round](../history/m2-busybox-unified-rounds.md#2026-10-06-census-of-assembly-memory-outputs-and-global-writes), [commit](https://github.com/eunomia-bpf/ebpfos/commit/8a6a710a).

## Notice it early

The [SC registry repair/CSV](../archive/experiments/sc-static-calls/APIC-REGISTRY-ASSEMBLY-20261011.md)
reproduces a source effect outside the LLVM global-use graph: module assembly
writes `entry_a` by symbol while the registry check incorrectly certifies
the slot immutable. The new control fails the initial header. Module assembly
and unresolved inline-assembly writes now preserve the registry's uncertainty,
including a separately checked inline symbolic writer. Positive objects
remain; no pointer authority or execution result follows. Failed source/log
and repaired controls: `results/sc-apic-registry-assembly-20261011.tar.gz`.

Test register outputs before indirect outputs, mixed inputs, input-only constraints, scalar globals and bare memory clobbers. Validate fixture constraints with LLVM before using their failure as evidence about Linux lowering. [October 6 round](../history/m2-busybox-unified-rounds.md#2026-10-06-census-of-assembly-memory-outputs-and-global-writes), [commit](https://github.com/eunomia-bpf/ebpfos/commit/8a6a710a).

The [private-key repair/CSV](../archive/experiments/sc-static-calls/KEY-ASSEMBLY-EFFECTS-20261012.md)
reproduces the same omission in static-call update destinations: module
assembly selects a third key through a private pointer slot, while the old
use-graph analysis closes the two ordinary producers. The repaired module
and inline controls preserve both known keys, retain the assembly obligation
and refuse publication, including discovery without a source ELF. The paired
eleven-body APIC rows remain unchanged and open. This is a compiler safety
repair, with no admission or execution gain claimed. Failed and passing
controls: `results/sc-key-assembly-20261012.tar.gz`.

The [callback-storage recurrence/CSV](../archive/experiments/sc-static-calls/CALLBACK-ASSEMBLY-EFFECTS-20261012.md)
finds that the same symbolic writer escaped private scalar/array callback
closure and identity encoding. Retaining its uncertainty must also retain
the ordinary array schema: the first candidate lost the array's known
producers/readers when it reused completeness as an address-index predicate.
Separating indexing from writer closure repairs that loss. A subsequent
read-only assembly control caught an overly broad write flag; the existing
MC decoder now preserves proved non-writing streams and empty compiler
barriers. The bounded assembly-data control then caught the same overreach
for explicit data writes: refinement now requires a complete source scan and
the existing full native-span proof for every assembly writer. Unknown spans,
callable overlaps and module assembly remain open. Native assembler checks,
missing-clobber controls and both suites
support the repair. The thirteen-body canonical delay query retains five
known targets while both slots become open; no WK admission gain or KVM
differential is claimed. Failures and final checks:
`results/sc-callback-assembly-20261012.tar.gz`.

The [native-address readback/CSV](../archive/experiments/sc-static-calls/NATIVE-ADDRESS-EXPOSURE-20261012.md)
finds another address channel outside LLVM uses: canonical `KALLSYMS_ALL`
tables encode both delay slots, both APIC keys and four encoded callback arrays.
Eight scoped compressed-name/relative-offset decodes match ELF and System.map.
Native nonescape therefore also needs generated-address flow coverage; MC
symbol references alone do not supply it. No writer-to-slot path or execution
is established, and the existing module-assembly obligation remains. The first
query’s whole-symbol dictionary rejected unrelated repeated local absolute
`_XFER_SIZE` symbols; indexing only queried names fixes that diagnostic while
retaining ambiguity checks on those names. Failed and corrected host readers:
`results/sc-native-addresses-20261012T103432Z.tar.gz`.

## Related lessons

The [protected-CALL repair/CSV](../archive/experiments/sc-static-calls/PROTECTED-CALL-EFFECTS-20261012.md)
finds the reverse error at the compiler's own call representation: both core
copy calls appeared as opaque writers despite their real callee bodies, and
their six actual inputs were absent. Operand zero is the compiled callee;
formal inputs start at one. Normalization must also reach key updates and
registrations, and that callee operand is not a data-address escape. Genuine
escapes, missing bodies and malformed records retain uncertainty. All six
actual callee store classifications remain unresolved and unchanged; removing
the duplicate CALL writer grants no memory authority or admission. Frozen
queries and failing/passing controls are retained in
`results/sc-protected-call-effects-20261012T052111Z.tar.gz`.

[Scalar port effects](scalar-port-callback-effects.md), [invalid fixture constraints](invalid-inline-assembly-fixture.md), [field write-site reporting](field-binding-write-site-publication.md), [function/type safety](function-type-safety-units.md).
