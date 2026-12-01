Archived from archive/experiments/lk-component-linker; canonical location: archive/experiments/lk-component-linker.
The original entry and historical links remain compatibility aliases.

# Component linking diagnostics

Rules: [CONTRIBUTING.md](../../../CONTRIBUTING.md), [design](../../../docs/design.md).
Native caller entries, function routes, native bridges and their build/run
drivers have been removed. Their documentation and measurements are
[history](../../history/toolchain-before-end-state/lk-native-routes/README.md).
The orphaned native-import/arena census and freplace/stub recipe are also
removed, together with the IR-text member ABI checker. Saved native binding
plugins and post-codegen ELF repairs are not supported compiler inputs.
The retained admission harness no longer reads native-call counter maps.
Its ordinary compiled-program loading and admitted BTF inspection remain.
The orphan native first-fault pointer-return fixture is also removed; a native
fault helper is not a compiled provider or an end-state error protocol.
The removal's before/after canonical KVM load preserves all six descriptor
pilot bodies: [inventory/result](../../history/2026-10-06-transitional-removal.md#remaining-native-call-counter-reader--2026-10-07).

Retained compiler implementation and host regressions are in
[`tools/componentizer/component_link/`](../../../tools/componentizer/component_link/README.md).
The instruction lifter, source/BTF analyses and component runtime reference
algorithms remain. Diagnostic fixture sources here do not establish a
configured Linux closure, end-state runtime or all-eBPF BusyBox execution.

The eBPF-to-eBPF cycle fixture/model sources remain as runtime diagnostics;
their old launcher depended on the retired native bridge/package generator
and was removed. It is not an available closure-test recipe.

Real closure evidence must include every source callee in one stock-admitted
compiled closure, executed in KVM against native Linux run separately. No
native fallback, caller argument helper or object takeover may supply a
missing implementation. See the current [measurement](../../../experiments/m2-busybox-set/STATUS.md)
and [idiom designs](../../idioms/README.md).
