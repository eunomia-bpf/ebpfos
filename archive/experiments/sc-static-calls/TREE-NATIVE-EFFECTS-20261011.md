# Core tree source effects

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Require complete incoming storage effects before narrowing a cyclic pointer merge | 0; no compiler relaxation | Scoped canonical/prepared C++ comparison: all 75 store classifications agree; no KVM |

`rb_erase` and `rb_insert_color` are CORE members reached by 14,359 and
14,357 image roots in M2's saved `132432` graph. These are source reach
counts, not WK admission gains. The check follows these core writers as
prerequisites to the leading APIC/clock bindings.

`rb_erase` has 38 data spans and 12 unresolved spans; `rb_insert_color`
has 25 data spans and none unresolved. The former's cyclic merges retain
NULL and integer-decoded parent inputs without complete native storage
effects. A declaration on the merged value does not establish every input's
extent or callback overlays. All twelve remain unknown in both inputs and
match WK `145603`'s saved global writer sites. No new lowering follows.

The lazy C++ reader materializes only these two bodies. Each passes LLVM
verification and remains unchanged by the query. Structured rows agree after
sorting unordered source views/leaves; printed leaf IR differs in metadata
numbers. LLVM/Clang 18.1.3; frozen compiler `906fb58ef`, libbpf headers
`3fde97bea`. Canonical IR/BTF and WK's prepared IR/type BTF are read in place.

[Key CSV](tree-native-effects-20261011.csv). Raw query, frozen sources,
scope, store rows, derived body dumps and checks:
`results/sc-tree-native-effects-20261011/`, compressed after publication to
`results/sc-tree-native-effects-20261011.tar.gz`. APIC/clock remain open;
whole-image acceptance and native/eBPF differential execution await WK.
