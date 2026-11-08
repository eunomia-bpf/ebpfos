# BTF fields append to the last record

SC's [selected-container analysis/CSV](../archive/experiments/sc-static-calls/SELECTED-CONTAINERS-20261011.md)
first created two structs and then added their fields in a loop. The positive
compiler control failed: the first struct had no members. `btf__add_field`
takes no destination ID; [libbpf's implementation](../../kernel/tools/lib/bpf/btf.c:2640)
uses `btf_last_type`. Finish each struct or union's fields before creating
another type. The corrected control passes with the intended layouts.

Raw `results/sc-core-null-inputs-20261011/` retains the failed control,
`btf-append.cpp` and `btf-append.csv`: interleaved construction gives
first/second member counts **0/1**, while completing each record gives
**1/1**. These are host API observations, with no verifier or KVM claim.
The API requirement belongs in the construction code, not a runtime check.

## Finish variants before indexing their BTF

The [October 14 ops-address controls/CSV](../archive/experiments/sc-static-calls/NATIVE-GLOBAL-IDENTITIES-20261014.md)
initially append a duplicate VAR after `ImageTypes` has cached its name index.
The duplicate refusal control fails because that index still reports one VAR.
A second failed control edits a pointer returned by `btf__type_by_id` around
`btf__add_str`; it does not serialize the intended init-only section.
`btf_ensure_modifiable` copies parsed type storage and invalidates raw data
([implementation](../../kernel/tools/lib/bpf/btf.c:1993)); const type pointers
are not a supported mutation interface. Construct each complete variant with
the BTF builder, then create its `ImageTypes`. All 23 final controls pass.
Failed logs and corrected constructors remain in
`results/sc-native-global-identities-20261014/evidence.tar.gz`. These are host
API facts; the three separate KVM caller loads all refuse.

The [native-parent controls/CSV](../archive/experiments/sc-static-calls/PARENT-EFFECT-SPANS-20261014.md)
also expose an incomplete raw BTF control: its eight-byte integer is named
`word`, so `btf__pointer_size` returns zero and the compiler rejects its ABI.
Raw BTF carries no pointer-size header; libbpf's
[size inference](../../kernel/tools/lib/bpf/btf.c:805) uses a native long
integer. Retaining `unsigned long` makes both paired 16-control runs pass.
The two failed logs and incomplete BTF files remain in the compressed evidence.


The [October15 CPU-input controls/CSV](../archive/experiments/sc-static-calls/CPU-INPUT-DOMAINS-20261015.md)
append a FUNC to an already indexed test BTF and initially miss that formal's
prototype. Adding its actual FUNC ID to the test name index restores the same
lookup a fresh parse would create. An unrelated eight-byte union also cannot
serve as the forty-byte input's enclosing overlay; the corrected union contains
that actual input. Both failed controls and the final28 passing checks remain
in `results/sc-immutable-domains-20261015/evidence.tar.gz`; neither failure is
a verifier result or a reason to relax the product's source-contract checks.


The [October16 destructive-dispatch composition](../../experiments/p-asm-files/native-destructive-dispatch-20261016/analysis.md) repeats the cached-raw mutation trap when refreshing a private VAR without appending types. Enter libbpf's mutable representation with btf__add_str before editing the old record; the zero-added-types control then serializes the update. Trailing temporary VAR anchors carry split-dedup remapping but are not published. Pahole also omitted the private static VAR: recover it only from its actual LLVM debug description and an exactly matching complete encoded graph. Five field/layout controls pass; old IDs/tags stay intact.


The [fixed-object family controls/CSVs](../experiments/p-asm-files/native-object-formals-20261016/analysis.md) again find no ordinary global VAR after relocatable-object encoding with pahole1.31 global_var enabled. Its help advertises --encode_btf_global_vars, but the binary rejects that option. Recover the VAR only from its actual LLVM debug description and a complete matching encoded type graph using the existing appender; neither an assumed option nor a guessed allocation is evidence. The failed encodings and final ten controls remain in the cited compressed raw.

The [V operations-map execution and CSVs](../../experiments/v-linking/operations-entry-20261027/analysis.md) find ordinary table VARs absent from both global and static test declarations with the default pahole v1.31 features. The actual global_var feature recovers them in this kernel build; it is not the rejected encode_btf_global_vars option from the earlier object experiment. Availability rises from 12 to 3,275 VARs of structures with direct method members, with no component-coverage claim. A later bpftool dump refuses EINVAL because module BTF was loaded without its native base; btf__load_from_kernel_by_id_split with the current vmlinux base repairs the dump. Both failed guests and the passing dump remain raw.
