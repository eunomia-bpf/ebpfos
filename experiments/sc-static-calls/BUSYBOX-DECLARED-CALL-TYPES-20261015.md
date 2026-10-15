# Declared callback signatures

| Rule / complete group | Size | Advanced / admitted / lost | Differential test |
|---|---:|---|---|
| Exact callback type from retained field declarations | 72 loads / 61 functions | **15 calls / 14 functions advanced**, admission unmeasured, lost **0** | Whole 1,006-function SC scope; all prior calls/references retained and bodies LLVM-valid |
| Same reader for retained merge-value/argument declarations | 10 merge sites / 1 argument site | **4 calls / 2 functions advanced**, admission unmeasured, lost **0** | All 19 new sites: 1,462 controls; conflicting signatures, fragments, shifted and late declarations refuse |
| Scheduler regression / existing status ABI | 159 functions / 10 prototypes | Scheduler retains 152 calls / 52 addresses; no admission credit | Exact prior pipeline equality; 208 controls, 640 native/checked host matches, 11 refusals |

A complete source field can declare the call signature even when unrelated
fields prevent matching its enclosing record. The reader follows constant
source offsets, bounded record/array cells and intermediate loads. It retains
qualifiers/tags in the final full BTF prototype comparison; every competing
signature must agree. These facts grant no receiver bounds, lifetime or writes.

89 call refusals remain. P registration, safe eBPF entry publication and WK
admission/closure remain pending. Raw JIT targets still refuse the existing
runtime guard. No new KVM or source-function execution, verifier change,
KOperation or module/full-image batch. Canonical inputs borrowed.

[Groups](BUSYBOX-DECLARED-CALL-TYPES-20261015-groups.csv),
[sites](BUSYBOX-DECLARED-CALL-TYPES-20261015-sites.csv),
[functions](BUSYBOX-DECLARED-CALL-TYPES-20261015-functions.csv),
[scope](BUSYBOX-DECLARED-CALL-TYPES-20261015-scope.csv),
[counts](BUSYBOX-DECLARED-CALL-TYPES-20261015-counts.csv),
[diagnostics](BUSYBOX-DECLARED-CALL-TYPES-20261015-diagnostics.csv),
[evidence](BUSYBOX-DECLARED-CALL-TYPES-20261015-evidence.csv).
P: [eight additional signature requests](busybox-declared-types-20261015.requests.json),
[per-entry choices](BUSYBOX-DECLARED-CALL-TYPES-20261015-entries.csv).
Raw: `results/sc-declared-call-types-20261015/` (compressed paired commands,
scoped generated artifacts and post-check source snapshot), LLVM 18.1.3.
