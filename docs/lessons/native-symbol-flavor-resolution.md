# A native symbol was mistaken for a type flavor

libbpf resolves a kfunc declaration after removing its last valid `X___Y`
suffix. A real native symbol can contain that spelling. Importing its literal
name then looks up a shortened, nonexistent symbol even when the complete
function is present and registered.

The [eleven-root paired check and CSV](../../experiments/u-imports/literal-native-imports-20261014/analysis.md)
find the two real lock exports in WK125904's image. Ten imports shorten
`__ebpfos_native_abi___mutex_unlock_slowpath` to `__ebpfos_native_abi`; the
other shortens its native unit name to `__ebpfos_native_live`. The compiler
adds a final flavor during BPF name emission, leaving the full native symbol
as libbpf's lookup key. All eleven lookup failures clear; later caller/type
failures still reject every complete load. The stock scalar control admits
and matches 2,048 separate-native records. Raw:
`results/u-literal-native-imports-20261014/`.

Check the actual ELF/BTF symbol and the name libbpf resolves before repairing
registration. The generic rule lives in
[native_import_names.h](../../tools/componentizer/native_import_names.h),
applied by final subprogram emission after source/prototype analysis. Native
IDs, prototypes, annotations, source instructions and write authority remain
unchanged. Unmarked user flavors retain their meaning; collisions refuse.
This namespace repair adds no pointer trust or lifetime fact, verifier
exception, budget, native entry or KOperation. Current safety/evidence rules
remain in [AGENTS.md](../../AGENTS.md).
