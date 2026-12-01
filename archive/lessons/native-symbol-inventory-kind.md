# Absolute constants and duplicate aliases entered a runtime address table

A raw symbol-name/address dump can include absolute assembly constants and ambiguous duplicate names. Feeding that dump into a source-function binding consumer does not establish a unique actual runtime symbol.

## What happened

The 2026-10-05 de109 canonical handoff retained the old native-addresses.tsv with duplicate _XFER values that stopped direct splitter consumers. R's C++ runtime/native_symbols.cpp from b4dfa949 emitted native-symbols.tsv excluding ambiguous targets and absolute assembly constants: 33,353 unique symbols, after which the splitter read all 20,943 IR definitions. No image/IR/cohort or admission changed. The matching build record was results/r-unified-de109-20261005/; the handoff retains both table meanings. [Whole canonical symbol-table handoff](https://github.com/eunomia-bpf/ebpfos/blob/85e2410aed093991ccc466c448ea1aa7fd327428/experiments/m2-busybox-set/REPIN.md), [C++ inventory producer](https://github.com/eunomia-bpf/ebpfos/commit/b4dfa949).

## Root cause

The handoff identifies symbol-kind and ambiguity differences in the raw table. Inference: the dump format was treated as a source-call binding contract. [Whole canonical symbol-table handoff](https://github.com/eunomia-bpf/ebpfos/blob/85e2410aed093991ccc466c448ea1aa7fd327428/experiments/m2-busybox-set/REPIN.md), [C++ inventory producer](https://github.com/eunomia-bpf/ebpfos/commit/b4dfa949).

## Options and trade-offs

Selecting actual symbol kinds and retaining ambiguous names as unresolved costs binary-table analysis. Choosing one duplicate silently can bind the wrong target; rejecting every name loses legitimate aliases. The native-address route is retired today, but compiled linking still must resolve the actual symbol, source definition and callable type. No native-table count supplies stock acceptance, source closure or a performance gain. [Whole canonical symbol-table handoff](https://github.com/eunomia-bpf/ebpfos/blob/85e2410aed093991ccc466c448ea1aa7fd327428/experiments/m2-busybox-set/REPIN.md), [C++ inventory producer](https://github.com/eunomia-bpf/ebpfos/commit/b4dfa949).

## Decision and rule location

The historical consumers used the C++ filtered inventory and preserved the raw diagnostic table. [Design Loading and linking](../../docs/design.md) owns actual compiled symbols and types; [CONTRIBUTING.md](../../CONTRIBUTING.md) owns real identities and failures. Native-address import mechanisms remain retired. [Whole canonical symbol-table handoff](https://github.com/eunomia-bpf/ebpfos/blob/85e2410aed093991ccc466c448ea1aa7fd327428/experiments/m2-busybox-set/REPIN.md), [C++ inventory producer](https://github.com/eunomia-bpf/ebpfos/commit/b4dfa949).

## Notice it early

Inspect symbol kind and all definitions of a name before binding. Include an absolute assembly constant and a duplicated name in input controls, and distinguish symbols from LLVM function definitions. [Whole canonical symbol-table handoff](https://github.com/eunomia-bpf/ebpfos/blob/85e2410aed093991ccc466c448ea1aa7fd327428/experiments/m2-busybox-set/REPIN.md), [C++ inventory producer](https://github.com/eunomia-bpf/ebpfos/commit/b4dfa949).


The 2026-10-14 [value-register census/CSV](../../experiments/v-verifier/NATIVE-VALUE-REGISTERS-20261014.md)
also caught quoted source names in the native X-macro list. Text matching
missed the old quoted entries while appending replacements, producing duplicate
compiler bindings even though image linking completed. Regenerating metadata
through the existing C++ declaration parser preserves aliases/contracts and
keeps the 1,549-entry registry. The failed image/list and its parser refusal
remain diagnostic evidence; no load from that duplicate list is credited.

The [current-checker export integration/CSV](../../experiments/v-verifier/NATIVE-VALUE-CURRENT-20261014.md) then exposes the limit of that compiler-only view: it deliberately ignores NATIVE_PROTOTYPE, so using it to emit an image definition loses six assembly prototype-retention directives. The first relink stops at missing asm_load_gs_index before boot. The shared parser now retains all directives; a C++ merger changes existing export targets while preserving prototype directives, aliases, flags and argument contracts. Contract-loss/flag-change controls refuse. The corrected KVM boot registers all1,563 entries, valid/invalid loads return0/−22, and all1,563 original prototype graphs stay identical. Raw failures and recovery remain compressed under results/v-native-value-current-20261014/. Compiler subsetting and complete registration emission have different required metadata.

The [native scalar-tail repair/CSV](../../experiments/v-verifier/NATIVE-REGISTER-PACKETS-20261014.md) catches a new incomplete binding: generated native wrappers have five LLVM arguments, but absent retained debug parameters encode zero-argument BTF prototypes. The importer rejects them before execution. Explicit retained parameter nodes and optimized subprogram flags restore the actual prototype; all1,563 original graphs stay unchanged. The complete27-root check recovers12 compilations and one scoped syscall body/full load;4,096 separate-native result/store records match through the registered C wrapper. Raw: `results/v-native-register-packets-20261014/`.

The [reordered native arguments/CSV](../../experiments/v-verifier/NATIVE-PERMUTED-PACKETS-20261014.md) expose a source-name collision: creating an `entry` basic block renames a same-named LLVM argument to `entry1`, and deriving debug names from that argument changes its BTF parameter identity. Use the retained source variable name instead; the importer keeps its exact name/type check. The initial `simple_offset_add` refusal and final unchanged source-body comparison are retained under `results/v-native-permuted-packets-20261014/`.

The [October 15 dispatch PoC/CSV](../archive/experiments/sc-static-calls/CHECKED-DISPATCH-20261015.md)
corrects an initial claim that stock lacks a named-address helper. The
configured `bpf_kallsyms_lookup_name` exists, but returns `-EPERM` from current
credentials or `-ENOENT` and selects by name, rather than identifying the
particular linked C definition. Those semantics differ from a constant source
function reference. The raw `helper-audit-correction.json.gz` retains the
actual helper body/prototype; no new execution or admission is claimed.


October 19 [scalar import composition](../experiments/p-asm-files/scalar-imports-20261019/analysis.md) scans every saved ELF function import, excluding data and existing aliases. An interface reported as `retained` can still add `llvm.compiler.used`; discarding its generated module loses that retention. Forward both exported and retained modules, and merge against the complete existing catalog rather than appending duplicate registrations. The real ELF/LTO integration control preserves original bodies and the existing sleep/argument contracts across a repeated export ([controls](../experiments/p-asm-files/scalar-imports-20261019/controls.csv)).

The [default component binding PoC](../../experiments/v-linking/l9/default-callables/analysis.md)
repeats the Source-name versus Native-name distinction after loading. Resolving
a callable from compiler BTF tags is insufficient if publication searches for
the Source name again. Retain the resolved load name and use the loaded Native
FUNC identity for default cgroup targets, including reopened pins. A global
binding resolves that actual callable name in the requested Native provider;
explicit target lists still retain every supplied binding. Focused KVM controls
exercise both routes with renamed Source bodies and unchanged Native modules.
