# A specialized static call retained its source pointer prototype in BTF

The BTF debug prototype alone did not describe the physical argument list of
this optimized private call.

## What happened

On 2026-10-10, [b3793d4e](https://github.com/eunomia-bpf/ebpfos/commit/b3793d4e3100c684b67973c164c2efd0484b070c)
published the [one-visit pointer prototype](../experiments/proto/archive/native-abi/bpf-record-pointer-nonnull/README.md).
LLVM 18.1.3 specialized `static_record` for the caller's constant record-zero
address. Optimized IR has `static_record()` with zero physical parameters,
and BPF reads that record through its own global-data relocation. The emitted
BTF still has one pointer parameter to const/volatile 24-byte `Input`.
[Signature CSV](../experiments/proto/archive/native-abi/bpf-record-pointer-nonnull/optimized-signature.csv)
retains both descriptions, and code/BTF extracts sit beside the analysis.
Canonical stock Linux 7.1.8 #10 in one-vCPU KVM admitted the static program at
3,936 processed instructions; its 32 bounded execution cases match the oracle.
Raw: `results/proto-bpf-record-pointer-nonnull-20261010/`, compressed.

## Root cause

The source/debug signature survived constant-argument specialization of the
private IR function. The caller has 13 slots and callee 29, versus 15/28 in
both global pointer forms. Consequently static admission cannot isolate the
same physical pointer interface merely because BTF names the same pointee.
This fixture performs no BTF correction or global promotion of the static body.
No failure caused by this retained prototype is claimed.

## Options and trade-offs

Private constant-argument specialization removes a physical argument and
moves the source address calculation into the callee, with smaller caller
code in this fixture. It preserves the selected source reads but changes the
physical-interface comparison. Retaining an unspecialized call costs those
optimization opportunities and provides a cleaner pointer-interface control;
the later bound-40 report does retain physical pointer parameters. Rebuilding
debug descriptions to match every optimization requires metadata effort and
does not itself prove call compatibility. Promoting the retained static BTF
to a global boundary without checking physical calls would lose the required
argument relation. No such promotion, runtime speed gain or verifier change
was measured. [Design Compilation/Verification](../../docs/design.md) owns that relation.

## Decision and rule location

The experiment records source/debug and physical IR signatures separately and
does not repair the static metadata or claim identical global interfaces.
Its signature CSV and code/BTF extracts above own this fact. Product linking
remains subject to [Design's typed calls](../../docs/design.md); static success here is
bounded fixture evidence.

## Notice it early

Inspect optimized definitions, call operands, executable relocations and BTF
separately before claiming equivalent callable interfaces. Constant-input
specialization can change the interface and move address calculation, even
with noinline source attributes. Source equality and compiler/linker type
obligations remain in [design](../../docs/design.md) and [CONTRIBUTING.md](../../CONTRIBUTING.md).

## Related lessons

[Constant scalar specialization](px2-global-loop-caller-bounds.md),
[unused pointers still impose global checks](unused-pointer-prototype-checks.md),
[physical void results](physical-void-result-btf.md).

## Successive source argument maps, 2026-10-14

The [SC greedy_80 check/CSV](../archive/experiments/sc-static-calls/GREEDY-INPUT-MAPS-20261014.md)
finds a constant-argument clone inheriting its callback clone's source map.
Six physical arguments became three; retained indices 3/4/5 now exceed the
actual list, aborting the 942-body query. The creator composes bound values
and renumbers retained inputs, including the BTF parameter map. The reader
keeps stale, malformed or cyclic projections open instead of inferring values.
Thirteen controls include the actual creator; 86 existing groups pass. All
942 prepared bodies then audit with identical operands; the old projection
remains unknown. Raw failures and final scope are compressed in
`results/sc-greedy-input-maps-20261014/evidence.tar.gz`. No admission or KVM.

The [October24 load-average unit/CSV](../experiments/v-linking/load-average-unit-20261024/analysis.md) exposes the complementary case: optimization retains both physical callback registers but replaces the unused formal's debug value with poison. Exact source arity/types and an unreferenced physical argument permit that retained position; every consumed argument still requires its original debug binding. Dropped-argument and permutation refusals remain;87 host tests and21 ABI controls cover the change, and KVM switches the getter with both inlined callers across five generations.

The October24 [GUID/ACPI source unit/CSV](../experiments/v-linking/guid-acpi-unit-20261024/analysis.md) repeats scalar specialization: acpi_osc_handshake retained four fastcc arguments while its source declaration has five. Entry padding could not recover the lost revision formal. Taking selected source-function addresses in llvm.compiler.used before optimization preserves their C ABIs and local linkage; the rebuilt IR and final DWARF retain revision in RDX. Resolve retained typed aliases to their actual bodies before reservation too; otherwise original helper imports correctly refuse their missing ABI reservation. The separate untouched-image baseline calls only public C entries; prepared generation0 and all replacements test the private five-argument entry in its original revision1 context.
