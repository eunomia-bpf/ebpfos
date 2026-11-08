# A misplaced pointer-tag attribute made the recovery fixture test no tag

The [October26 E result-contract controls/CSVs](../archive/experiments/u-imports/loop-results-20261026/analysis.md)
repeat this with a typedef: placing btf_type_tag after the pointer emits no
type annotation, on either the initial native target or BPF target. The expected
exclusion therefore fails and is not counted as coverage. Putting the attribute
on the pointee before the star emits the tag; the test retains the actual LLVM
IR and verifies its presence before counting the result-type refusal. Both
failed fixture forms and final before/after controls remain under
`results/u-loop-results-20261026/`.

A source attribute can be silently ignored when attached at the wrong C type position. A passing recovery fixture then establishes nothing about the metadata it intended to exercise.

## What happened

The 2026-10-05 a7184ead native-import record corrected an earlier pointer-tag fixture attaching its attribute after the star, where Clang ignored it. The fixture attached the attribute to the pointee and required an actual BTF_KIND_TYPE_TAG before testing recovery. The final tests exercised emitted recursive pointees, qualifiers and tags; the 100-object matching KVM comparison still admitted zero. Raw failed diagnostics and corrected fixture: results/v-btf-imports-20261005.tar.gz. [Whole native-import recovery record](https://github.com/eunomia-bpf/ebpfos/blob/a7184ead/experiments/v-verifier/BTF-IMPORT-PROTOTYPES.md), [commit](https://github.com/eunomia-bpf/ebpfos/commit/a7184ead).

## Root cause

The 2026-10-10 callback-ABI host control repeated this trap: three attempted
function-pointer attribute placements emitted no `code_kind` type annotation
with Clang 18.1.3. They therefore do not count as tagged exclusion coverage.
The final compiler test supplies an explicit LLVM type annotation and confirms
refusal; it does not establish front-end tag recovery. Failed sources,
assertions and the corrected check remain in
`results/v-code-prototype-20261010.tar.gz`; [analysis/CSV](../../experiments/v-verifier/CODE-PROTOTYPES-20261010.md).

The report identifies incorrect attribute placement and a missing assertion that the native fixture contained the intended tag. Inference: source spelling was accepted as evidence of emitted type metadata. [Whole native-import recovery record](https://github.com/eunomia-bpf/ebpfos/blob/a7184ead/experiments/v-verifier/BTF-IMPORT-PROTOTYPES.md), [commit](https://github.com/eunomia-bpf/ebpfos/commit/a7184ead).

## Options and trade-offs

Inspecting actual compiler-emitted BTF catches this observed fixture defect cheaply. Hand-building a tag can test an importer but bypasses front-end placement; it answers a different scope. Ignoring warnings or counting a tag-free pass inflates coverage. Accurate tag tests preserve Linux access-contract descriptions under stock checks and fit today's compiler metadata requirements; no admission or performance gain follows. [Whole native-import recovery record](https://github.com/eunomia-bpf/ebpfos/blob/a7184ead/experiments/v-verifier/BTF-IMPORT-PROTOTYPES.md), [commit](https://github.com/eunomia-bpf/ebpfos/commit/a7184ead).

## Decision and rule location

The fixture verified a real native tag before recovery. [Design Types and layouts](../../docs/design.md), [pointer-tag versions](btf-pointer-tag-versions.md) and [AGENTS.md evidence rules](../../AGENTS.md) keep emitted contracts distinct from intended annotations. The false fixture coverage was corrected. [Whole native-import recovery record](https://github.com/eunomia-bpf/ebpfos/blob/a7184ead/experiments/v-verifier/BTF-IMPORT-PROTOTYPES.md), [commit](https://github.com/eunomia-bpf/ebpfos/commit/a7184ead).

## Notice it early

Inspect BTF kinds and references from the actual fixture compiler. Pair correct and ignored placement and require the intended metadata before asserting recovery coverage. [Whole native-import recovery record](https://github.com/eunomia-bpf/ebpfos/blob/a7184ead/experiments/v-verifier/BTF-IMPORT-PROTOTYPES.md), [commit](https://github.com/eunomia-bpf/ebpfos/commit/a7184ead).

## Related lessons

[Observed code-value arguments](observed-code-value-argument-abi.md), [unused pointer checks](unused-pointer-prototype-checks.md), [LLVM annotation operands](llvm-debug-containers.md#llvm-debug-annotation-operand-shape), [pointer-tag versions](btf-pointer-tag-versions.md).

The [2026-10-17 code-address control/CSVs](../../experiments/p-asm-files/code-address-abi-20261017/analysis.md) repeats the callback-typedef trap: Clang18 silently omits the attempted `btf_type_tag`, so its expected exclusion failed. The retained failing control is not qualifier coverage. The replacement control explicitly supplies qualified pointer metadata to both the source signature and formal, then verifies refusal. An unrelated `arg:nonnull` contract is checked in actual emitted BTF. This establishes transport/exclusion behavior, not front-end recovery of the missing tag.
