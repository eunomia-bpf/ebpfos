# Publication selected the load root instead of the typed implementation

An object can stock-verify and pass compiler interface checks while the runtime selects the wrong function from it. A context admission root that returns zero is not the source's typed implementation; relying on one literal helper name broke that distinction after unit assembly namespaced the exports. [LK entry-only report](../history/toolchain-before-end-state/lk-native-routes/STATUS.md)

## What happened

On 2026-10-05, LK assembled an actual P caller/continuation unit with a helper named `ebpfos_entry_<hash>`. Both its assembled and whole-module objects loaded, representing **one unique source fixture**, and the assembled object passed binary export/image checks. The retained L1 image recognized only `ebpfos_function_entry`, so it published the zero-return context root; the native differential failed. The original-name whole-module path passed 10,000 comparisons. No workaround or execution credit was assigned to the failing assembled object. Raw: `results/lk-entry-only-20261005.tar.gz`. [LK report](../history/toolchain-before-end-state/lk-native-routes/STATUS.md)

[0834995e](https://github.com/eunomia-bpf/ebpfos/commit/0834995e) added a BTF declaration marker for global typed helpers, consumed by kernel `26081f95a`. The new diagnostic image passed **30,000 comparisons** across namespaced and original-name paths. Five controls stock-loaded but publication refused ambiguous markers, unequal return widths, parameter markers, static helpers and marked roots with **EPROTOTYPE**. Eight successful loads still represented **one unique source fixture**, with zero BusyBox gain. Raw: `results/lk-typed-export-20261005.tar.gz`. [LK typed-publication report](../history/toolchain-before-end-state/lk-native-routes/STATUS.md)

On October 5 [90038c37](https://github.com/eunomia-bpf/ebpfos/commit/90038c37), paired with kernel 09ec4fd40, exposed a different wrong selection in the [whole S report](https://github.com/eunomia-bpf/ebpfos/blob/85e2410a/experiments/s-composed-perf/README.md): the tagged selector treated an untagged RAW_TRACEPOINT context root named ebpfos_function_entry as a native typed export and rejected publication with EPROTOTYPE. Legacy-name recognition was restricted to TRACING exports; explicitly tagged exports retained their existing contract checks. Failed guest #89 and passing #90 remain in `results/s-pointer-channel-binding-20261005.tar.gz`. The repaired suite covered 50 positive stock loads, seven expected rejects and pointer/NULL/owned/fault/drain controls, with no BusyBox running-count gain. Literal-name fallback is simple but cannot distinguish program roots from typed callable exports; checking program role/type with the real marker adds little metadata work and avoids changing instructions or source pointers. Test an untagged root sharing the conventional name with an actual typed helper. These retired native publication controls do not prove today’s complete compiled linking.

The October 5 [C++ admission-unit archive](../history/data/lk-cpp-admission-units-20261005.tar.gz.md) adds host evidence for the same distinction, not another publication success. Actual U cuts, I entry passes and LK assembly produce two separate `fentry/first` and `fentry/second` load roots paired with namespaced typed implementations. Libbpf opens/enumerates them without loading. The [whole historical fixture at 22e36a0b9](https://github.com/eunomia-bpf/ebpfos/blob/22e36a0b9f2d9724b518547e69d4ffc8531f0faa/tools/componentizer/component_link/test-admission-units.py) checks a four-byte root return with context argument against the implementation's eight-byte `long` return and source argument name; native calls use negative, zero and wide inputs. The roots return zero while typed calls retain the source results. A stale root/export contract refuses with `compiled admission/export mismatch`. [Root/export pairs](../history/data/lk-cpp-admission-units-20261005.tar.gz.entry-pairs.csv), [object-open scope](../history/data/lk-cpp-admission-units-20261005.tar.gz.program-sections.csv), [refusals](../history/data/lk-cpp-admission-units-20261005.tar.gz.attempts.csv).

The producer reports an earlier BTF-name lookup failure and completed controls; the saved paired command log ends after emission, without that traceback, and cannot supply another completed passing assessment. Synthetic symbol addresses are constructed host identity inputs. A separate 224-case resumable native oracle checks final results only, with no guest admission, intermediate-effect equivalence or replacement-safety result. These limits prevent object enumeration or host ABI checks from being promoted to execution. [Recovery and source-schema evidence](../history/data/lk-cpp-admission-units-20261005.tar.gz.md), [host observations](../history/data/lk-cpp-admission-units-20261005.tar.gz.host-observations.csv), [resumable/refusal extract](../history/data/lk-cpp-admission-units-20261005.tar.gz.attempts.csv).

## Root cause

Assembly changed ELF/debug names while the runtime's selection convention remained tied to the producer's old literal name. Compiler object compatibility did not establish which implementation publication would call. [Archived linker design](../history/toolchain-before-end-state/component_link/README.md)

## Options and trade-offs

Preserving one fixed name works for a single entry but collides across exports. Falling back silently to a root can produce a valid call with the wrong Linux result. An explicit checked function identity supports namespacing with modest metadata/loader effort; ambiguity and wrong callable contracts must refuse. Marking a helper does not grant verifier admission or measure call performance. These are historical native-transport trade-offs; today's compiled direct calls need the same agreement on actual exported targets without restoring a native bridge. [Archived linker design](../history/toolchain-before-end-state/component_link/README.md), [design](../../docs/design.md)

Using distinct load roots and typed exports permits multiple source entries and shared private bodies at the cost of compiler/BTF pairing work. Host width/name and nonzero-result checks catch target-selection errors cheaply; stock loading and actual compiled invocation must follow separately. Reusing a zero-return root discards the Linux result even if object opening succeeds. Historical native addresses and final-only host agreement give no current pointer authority, intermediate-effect fidelity or runtime performance result. [Host fixture and recovered limits](../history/data/lk-cpp-admission-units-20261005.tar.gz.md), [current compiled loading design](../../docs/design.md).

## Decision and rule location

The historical runtime selected checked marked typed helpers and refused invalid markers. That native mechanism is retired. Today's [design Loading and linking](../../docs/design.md) binds actual compatible compiled exports and publishes their complete replacement; [CONTRIBUTING.md](../../CONTRIBUTING.md) requires real execution evidence. General compiled linking/publication remains open.

## Notice it early

Test the actual multi-entry assembled object through publication and compare nonzero source results. Separate root and implementation ABIs, and include missing, duplicate and misplaced selection metadata. Contract checks and successful stock load cannot replace the invocation oracle. [LK reports](../history/toolchain-before-end-state/lk-native-routes/STATUS.md)

Inspect the emitted BTF and each root/export pair, then report object opening, stock loading, actual target invocation and result/effect comparison separately. Do not count an unfinished command log as another completed assessment. [October 5 evidence](../history/data/lk-cpp-admission-units-20261005.tar.gz.md).

## Resident export inspection, RT, 2026-10-12

[RT's loading measurement](../archive/experiments/rt-component-runtime/loaded-analysis.md)
reads the loaded program's function records and resident BTF, rather than
assuming a context root is the implementation. In
`results/rt-loaded-exports-20261012-04/`, both actual min/max exports are
global subprogram index 2. Four root/private-helper requests refuse `-EINVAL`,
and two other-entry requests refuse `-ENOENT`. The compiled resolver selects
the correct descriptions; 16,384 actual source calls and complete states
match original Linux exports called directly in a separate native guest.
These are bootstrap/diagnostic references held by open libbpf objects, not
the retired native route or complete cross-object publication.

## Larger CPU-local test entry retained a call to another root, 2026-10-13

The [four-record allocator test](../archive/experiments/rt-component-runtime/entry-set-percpu-analysis.md)
first makes its second syscall root call its first root, relying on ordinary
inlining as the smaller wrappers had done. CPU-local lookup makes the wrapper
large enough that the call remains. Native guest preparation refuses
`bad call relo against 'rt_entry_a' in section 'syscall'` before loading or
executing a source entry; cleanup terminates its producer. Raw:
`results/rt-entry-set-percpu-20261013-03/`.

Both test roots now call a common private worker in the ordinary subprogram
section. The original Linux allocator remains its own direct typed subprogram,
with both admitted layout-specific providers unchanged. Separate native/eBPF
KVM then compares 152 entries/304 source calls across four CPU-local records.
This repairs the root/member distinction without forcing Linux-body inlining,
changing verifier rules or introducing a native callable bridge. The preceding
runtime-handover differential also passes with all complete streams unchanged.
