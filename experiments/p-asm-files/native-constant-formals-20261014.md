# Restore native constant formals

| Rule / group | Size | Functions newly admitted | Differential test |
|---|---:|---|---|
| Concrete erased formals | 13 interfaces /17 BusyBox callers | WK pending;7 newly compile (0→7),0 losses | One generic ABI family:24,576 KVM pairs;24 host controls |

[Callers](native-constant-formals-20261014-callers.csv),
[interface screen/refusals](native-constant-formals-20261014-interfaces.csv),
[controls](native-constant-formals-20261014-controls.csv),
[counts/inputs](native-constant-formals-20261014-summary.csv).
Leading `crng_make_state` blocks244 overlapping WK200028Z BusyBox paths.
Other gains: `__sysvec_call_function_single`, `uprobe_free_utask`, `va_alloc`,
`unmap_region`, `relocate_vma_down`, `__x64_sys_dup2`. Ten retain later stops,
including two matching-image pointee-description refusals. Latest completed WK
remains93 own bodies/78 closures of1,012; admission/replacement execution pending.

Retain complete entry register/constant maps before parameter normalization;
restore them only at matching native prototypes. Missing/poison/conflicting
values, callback addresses, pointer-bit casts and special ABIs refuse. Ordinary
argument/contract checks remain; no nonnull, trust or lifetime is invented.
The legacy extraction consumer fails; the candidate retains the actual global
initializer and existing witness logic restores storage upon a real use.

Both arms share17 selected canonical units, the same5,625-ID image/definition,
audited support and frozen140dbc3c1 plus prior split-record/ignored-result rules.
Only native binding differs. WK must regenerate prepared source. Final17 imports/
refusals and three executed family products match the tested outputs. The generic
C-call ABI KVM family includes4,096 aliased-global cases; no native-entry tests,
BPF execution, image/native-body, kernel, verifier/budget or annotation change.

WK: new compiler, unchanged `.build/p-native-binding-bulk-20261014/scalar-loads/image`
SHA4ea1f49743d1 and `native-projected-loads-20261014.def`.
V keeps caller/pointee typing;SC keeps indirect/code-value closure.
Raw `results/p-native-constant-formals-20261014/` retains compressed commands,
initial failures, final controls/compiler pairs and KVM output. Two P build roots;
no canonical copy or separate whole-image batch. Raw remains after push.
