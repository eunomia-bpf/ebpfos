# Ignored native pointer results

| Rule / group | Size | Functions newly admitted | Differential test |
|---|---:|---|---|
| Restore an ignored native pointer return register | 1 interface /1 BusyBox root;244 overlapping paths | WK pending;`schedule_tail` newly compiles0→1 (29 instructions),0 losses | One ABI family:8,192 KVM result/full-store pairs,0 differences;24 host controls |

[Caller pair](native-ignored-pointer-20261015-callers.csv),
[controls](native-ignored-pointer-20261015-controls.csv),
[counts/identities](native-ignored-pointer-20261015-counts.csv).
Retain the actual source pointer-result prototype when extracting a physical
void callee; restore its unused C return register at the matching image import.
Arguments and ordinary kfunc checks remain. Missing/annotated/nondefault-address-space
results, special calls and reference-acquiring entries refuse; no result value,
provenance or lifetime is supplied to the caller. Existing integer controls pass.

Both arms use the same selected prepared source, native-data image/definition,
current type passes and frozen support passes. The old support type pass exposes
an already-repaired trace initializer stop; that preliminary pair is retained
separately. No original load, Linux entry execution, new native registration or
KOperation is claimed. WK owns the1,012-function admission count and must use the
new extractor as well as the native importer. SC keeps indirect/code-value
closure; V keeps caller/pointee contracts. Latest WK checkpoint is807 compiled;
own-body/closure results remain pending.

Compressed raw: `results/p-native-ignored-pointer-20261015/` (paired compiler
snapshots, selected source, controls, preliminary failures and KVM serial/output).
The first host harvest compared bytes with text after a successful guest; the
saved output was decoded without rerunning. No canonical IR/BTF/image was copied.
