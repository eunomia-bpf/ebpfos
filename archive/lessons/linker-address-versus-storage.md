# A linker address was mistaken for allocated storage

Linux uses linker symbols to identify boundaries and numeric addresses without defining a C object of that size. Importing such a symbol as typed allocated storage demands a BTF VAR that does not exist; treating its numeric address as a readable pointer would grant authority the stock verifier never supplied. [I Steps 42–44](../history/toolchain-before-end-state/orphaned-bindings/i-indirect/STATUS.md)

## What happened

The C5 recurrence retained a comparison-only compiler audit for these scalar
imports and required byte-array declarations and an address within a section's
extent. Source stores, scalar arguments and padded boundary labels such
as `__end_rodata` therefore failed before the verifier could type their uses.
The generic import now preserves the real linker value as an upstream
const-void ksym, with no memory extent or callable prototype; source global
mutability remains unchanged. The real KVM controls execute numeric uses and
reject scalar reads, writes and calls. The call control also found LLVM
mistaking a data `GlobalAddress` for a direct function: only zero-offset
function-typed symbols are direct, while data and interior function addresses
emit callx. [Configuration and scope](../../experiments/p-compiler/c5/kernel-symbol-config.json).

The completed 2026-10-05 round's two remaining missing-VAR failures were `alloc_vfsmnt`'s `__end_rodata` and `free_percpu`'s `__per_cpu_start`. The matching image already had **9,523 VARs /ten DATASECs /zero overlaps**; these boundary symbols were not missing variable definitions. [I Step 42](../history/toolchain-before-end-state/orphaned-bindings/i-indirect/STATUS.md)

[15d54c1c](https://github.com/eunomia-bpf/ebpfos/commit/15d54c1c), 2026-10-06, distinguished external unsized arrays backed by global, zero-sized `STT_NOTYPE` symbols in allocated sections of an executable image, with matching addresses and no BTF VAR. It bound those numeric values as scalars and retained all original loads/stores. A focused four-vCPU KVM fixture loaded and executed the address comparison; the stock verifier rejected a raw byte load with **R1 invalid mem access 'scalar'**, -13. Raw: `results/i-native-address-symbols-20261006.tar.gz`. [I Step 43](../history/toolchain-before-end-state/orphaned-bindings/i-indirect/STATUS.md)

The paired 990-root round cleared both missing-VAR failures, then hit kernel-function permission and unknown argument-type failures. All **21 admitted objects** stayed byte-identical; no admission was added. Its **764 compiled /21 admitted /21 bound /19 exercised** included an incidental pre-pass `alloc_pid` compilation change and one previously exercised function with zero workload calls; neither was attributed to the rule. Raw: `results/i-boundary-unified-20261006.tar.gz` and `i-boundary-unified-objects-20261006.tar.gz`. [I Step 44](../history/toolchain-before-end-state/orphaned-bindings/i-indirect/STATUS.md)

## Root cause

The binding pass conflated an ELF address definition with C storage ownership and extent. Detached BTF cannot describe an absent object or establish the executable's symbol address. The fixture demonstrates the further distinction between a scalar address value and verifier-recognized memory authority. [Archived global binding design](../history/toolchain-before-end-state/function_route/README.md), [I Step 43](../history/toolchain-before-end-state/orphaned-bindings/i-indirect/STATUS.md)

## Options and trade-offs

Keeping every symbol as a typed import avoids guessing but falsely blocks boundary-address observations. Fabricating a VAR or size invents storage and does not establish safe dereference. Exact ELF classification permits faithful numeric operations cheaply, while real objects retain their type/extent obligations; it depends on the actual configured image and preserves verifier rejection of scalar dereferences. Supporting actual boundary-relative memory requires a real typed allocation/view protocol and substantially more compiler and substrate work. These distinctions follow the [archived implementation](../history/toolchain-before-end-state/function_route/README.md) and today's [typed-memory design](../../docs/design.md).

For an exact symbolic alias to existing storage, retaining an unresolved extern prevents useful unit loading; duplicating its initializer creates two mutable objects and changes Linux's sharing; substituting its native numeric address abandons the compiled-object contract. Resolving the linker's exact assignment before extraction keeps one object and all original volatile accesses. This requires matching storage types, address spaces and an unambiguous defined target, while refusing offset expressions and numeric boundaries. It introduces no copy on the read path and leaves stock memory rules unchanged; no concurrent-tick or runtime-speed result follows from the [jiffies control](../../experiments/v-verifier/LINKER-DATA-ALIASES-20261010.md). The trade-off fits [Design P2/P3](../../docs/design.md#required-properties).

## Decision and rule location

The historical native binding is retired. Today's [design](../../docs/design.md) compiles Linux separately from the native oracle and requires genuine typed object bounds. The surviving rule is to distinguish linker address arithmetic from storage and authority; closing a symbol-resolution failure earns no stock admission or execution credit. General typed boundary-relative access remains open. [Implementation plan](../../docs/implementation.md)

[f1831182d](https://github.com/eunomia-bpf/ebpfos/commit/f1831182d) implements exact existing-object alias recovery in source preparation, sharing the component linker's physical-storage compatibility check. The [scoped report](../../experiments/v-verifier/LINKER-DATA-ALIASES-20261010.md) measures two admissions; its sixteen candidate rows are a screening set. The later [complete 162136 report](../history/wk-runs/wk-20261010T162136Z.md) includes several changed compiler artifacts and cannot assign its six net admissions exclusively to alias recovery.

## Notice it early

The [APIC registration rule/CSV](../archive/experiments/sc-static-calls/APIC-REGISTRATIONS-20261011.md)
recovers source objects from a different boundary form: a linker section
completely covered by LLVM pointer initializers. Exact ELF symbols locate
those declarations; native pointer bytes supply neither values nor memory
authority. Guarded source cursor loads retain the registered objects, while
writes, escapes, missing slots and unread bodies retain uncertainty. The
eleven-body canonical comparison recovers four driver producers but does not
close its partial callback ledger. Raw source/controls:
`results/sc-apic-registrations-20261011.tar.gz`.

Inspect ELF kind, binding, section and size alongside actual BTF; include zero-sized `STT_OBJECT`, undefined and relocatable-object controls. Pair a successful address-value comparison with a stock-rejected raw load, and retain downstream failures when resolution improves. Those controls are recorded in [15d54c1c](https://github.com/eunomia-bpf/ebpfos/commit/15d54c1c) and [I Steps 43–44](../history/toolchain-before-end-state/orphaned-bindings/i-indirect/STATUS.md).


## Exact storage-alias recurrence, 2026-10-10

A linker assignment can instead name a real existing object: the canonical
map's `jiffies = jiffies_64` has identical native symbol addresses and a defined
eight-byte mutable LLVM target. An external declaration in extracted units
lost that source storage identity. Recovering only exact symbolic assignments
before extraction retains the target initializer, every volatile load and one
shared definition; it emits no native address. Offset expressions and numeric
boundaries remain excluded. The existing component linker and preparation
share their physical storage compatibility check.

[Analysis and CSV](../../experiments/v-verifier/LINKER-DATA-ALIASES-20261010.md)
retain two independent canonical stock admissions, 4,096 equal separate
native/eBPF KVM pairs of the actual `jiffies_read`, and host native-linker
comparisons after mutable writes. Every guest output also equals its supplied
state word. The first differential used an unlowered pointer ABI and rejected
in the driver before BPF execution; the corrected input is the real compiled
unit. Sixteen WK rows have the alias-related first diagnostic, but the next
containing full-run admission count is pending. Raw:
`results/v-linker-data-aliases-20261010.tar.gz`.

RT's [load-average group/28 CSVs](../archive/experiments/rt-component-runtime/loadavg-group-analysis.md)
encounters the same alias in the separately compiled native oracle on October
14. The existing C++ linker's `--data-symbols` recovers the exact same-address,
compatible defined `jiffies_64` storage before selecting the two bodies; it
emits no native pointer. The first native link failure remains in
`results/rt-loadavg-group-20261014-02/`. A later pruning error independently
lost the recovered initializer; that recurrence and its native/eBPF
counterexample are recorded in [state-map setup](loader-skipped-state-map.md),
with the final separate KVM pair in `results/rt-loadavg-group-20261014-05/`.

## Per-CPU template storage recurrence, 2026-10-11

[U's focused correction/CSV](../archive/experiments/u-imports/cpu-template-addresses-20261011.md)
finds that native BTF identity alone left `_cea_offset`'s ordinary address
in private BPF map storage. Replacing remaining template references with
the original section root plus exact field offset repairs storage identity,
not remote allocation validity. Four paired KVM loads retain both rejections;
1,024 separate-native GS records validate the unchanged execution path only.
Raw `results/u-cpu-template-addresses-20261011/` retains source IR, complete
verifier messages and identities. Scalar CPU deltas remain scalars.

## Native function initializer recurrence, 2026-10-12

The [delay identity check/CSV](../archive/experiments/sc-static-calls/NATIVE-DELAY-IDENTITIES-20261012.md)
imports actual BTF prototypes but leaves a native function-pointer initializer
in `.rel.data`, which libbpf explicitly skips. An initializer-only extern also
has no emitted FUNC BTF. Two complete KVM guests check four original callers;
none reaches an admitted body, and no initialization is executed. The final type stage
refuses these unmaterialized native values before output, through nested
aggregate/cast/alias constants; `llvm.used` and `llvm.compiler.used` remain
compiler retention. Forty-eight host groups pass; existing CR4 bitcode is
unchanged. A prototype or code relocation cannot stand in for a stored source
address. Raw: `results/sc-native-delay-identities-20261012/` (compressed).

## Related lessons

[Loaded addresses and pointer authority](loaded-pointer-is-scalar.md), [constant storage address chains](constant-storage-address-chains.md), [per-function units](per-function-compilation.md), [compiler snapshot dependencies](../../docs/dev/lessons/frozen-compiler-header-layout.md).


## Registry dependency references, 2026-10-13

SC's [registry check/CSV](../archive/experiments/sc-static-calls/REGISTRY-REFERENCES-20261013.md) finds source-function pointers used solely as reader references in compiler binding tables. These references falsely postpone five already-declared delay/clock boundaries. Identity/prototype dependencies remove ten such initializer globals without changing instructions, operands or call attributes; all callable target code references remain. The surviving Linux addressability markers still postpone the imports. Source dependency identity is not a runtime code address, and this repair claims no closed target set or admission. Raw: `results/sc-registry-references-20261013/`.

## Discarded addressability recurrence, 2026-10-13

The [addressability check/CSV](../archive/experiments/sc-static-calls/DISCARDED-ADDRESSABILITY-20261013.md)
finds one Linux `.discard.addressable` marker in each of the five leading
delay/clock bodies. Such retention has no storage in the linked executable.
The native-set pass checks executable ELF sections and complete source uses
before deleting local retention-only markers; missing symbols alone are not
evidence of discarded storage. Fifteen import/refusal controls and a lazy-body
control preserve real loads, stores, escapes and callback initializers. Two
positive objects retain actual native FUNC BTF and direct call relocations.
The canonical query reads five bodies only and removes nothing from its lazy
module. Full-run admission remains WK's measurement. Raw:
`results/sc-discard-addressability-20261013/` (compressed).

SC's [typed target descriptors/CSV](../archive/experiments/sc-static-calls/TYPED-TARGET-DESCRIPTORS-20261013.md)
finds the same false initializer in the registry's target descriptions. The
realtime clock is a known `alarm_base.get_timespec` target; its target array
and containing registry add two data-address obligations. Symbolic typed
descriptors remove both, preserving the actual source callback store and
every target dependency. Publication must still resolve a verified compatible
export. The six-body source comparison changes no instruction, operand or
call attribute; no target set or admission is declared complete. Raw:
`results/sc-typed-target-descriptors-20261013/` (compressed).

The [static candidate-reference check/CSV](../archive/experiments/sc-static-calls/STATIC-TARGET-REFERENCES-20261013.md)
finds the same false initializer in static-call candidate arrays. Source
identity/prototype references remove 430 compiler initializer references from
the two leading saved bindings, covering 215 targets; four caller bodies,
source states, target metadata and completeness flags stay unchanged. Native
`default_idle` and `mwait_idle` lose two such references each. Real source
values are retained. Compiler controls pass; original admission awaits WK.
Raw: `results/sc-static-target-references-20261013/` (compressed).

The [retention-symbol follow-up/CSV](../archive/experiments/sc-static-calls/RETENTION-SYMBOLS-20261013.md)
finds the five delay/clock markers still present in WK `221458` preparation.
The old cleanup rejected every nonempty module assembly stream. LLVM MC
parses the canonical stream with no references to those markers; the revised
rule checks module and expanded inline references, including temporary names,
while keeping incomplete source bodies and failed parses open. The five-body
query removes nothing from its partial module. Full import/admission remains
WK work; raw: `results/sc-retention-symbols-20261013/evidence.tar.gz`.

## Live numeric boundary observations, 2026-10-15

The [scheduler class comparison/CSVs](../archive/experiments/u-imports/kernel-symbol-addresses-20261015/analysis.md) distinguishes five boundary-using functions from real allocations. The generic C++ import requires an unambiguous zero-sized global `STT_NOTYPE` in allocated executable-image storage, no BTF VAR, and complete address-use chains ending in comparisons. It emits upstream const-void `.ksyms` metadata while preserving the unsized LLVM declaration; libbpf resolves the live symbol, without embedding native image addresses. Six representative shapes admit, nineteen host refusal cases remain, and an actual scalar byte read rejects at the ordinary verifier. The initial read fixture stopped at an uninitialized argument; only its corrected second guest establishes memory rejection. Across all twelve original storage cases, errors19→13 and advanced2/admitted2/lost0, with three admission controls retained. Scheduler-class traversal still needs typed allocation views. This is admission evidence, with no caller switching, original execution or per-call cost result; the historical native-address replacement remains retired. Raw: `results/u-kernel-addresses-20261015/`.

## Extracted scalar alias recurrence, 2026-10-19

The source-preparation assignment can disappear from extracted units while
the image retains the exact alias. All18 current U storage failures reference
`jiffies`: zero-sized global OBJECT at the same ELF address as the complete
eight-byte `jiffies_64` object and its BTF VAR. The scalar source description
can have a synthesized spelling rather than the native C typedef. Comparing
the actual integer representation recovers that storage identity without a
private initializer, fabricated boundary extent or integer-built pointer.
The existing [memory rule](../history/idioms/memory-model.md) retains the independent
write/value obligations. [Paired controls and selected cohort](../archive/experiments/u-imports/scalar-linker-aliases-20261019/analysis.md) distinguish host binding/instruction checks from subsequent real KVM admission and linking.

## Focused L1 extraction recurrence, 2026-10-26

The [matched E comparison and CSVs](../archive/experiments/u-imports/l1-loop-20261026/analysis.md)
initially extracts the original unit without the canonical `linker.map`.
Both plain and tagged objects retain an unresolved `jiffies` in
`.data..cacheline_aligned`; four real guest attempts stop at libbpf open,
before verification. Repeating extraction with the existing linker-map
option resolves `jiffies` to `jiffies_64` and retains the observed WK
instructions. The corrected paired loads then isolate the loop refusal
and E admission. This is an input repair, not a new alias rule or Linux
execution result. Raw preparation commands and both guest pairs remain in
`results/u-l1-loop-20261026/`.
