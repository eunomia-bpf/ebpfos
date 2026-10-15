# Indexed callback types

| Rule / group | Size | Advanced / admitted / lost | Differential test |
|---|---:|---|---|
| Declared types through indexed records and arrays | 10 sites / 9 functions | **10 type failures removed; 8 calls / 7 functions lowered**, admission unmeasured, lost **0** | 1254 controls; all ten changed strides refuse; nine same-register-ABI conflicts refuse |
| Previous source coverage | 1,006 functions | Every old call, ID and reference retained | 6204 controls over 61 prior sites; scheduler exact 152-call/52-address report |
| Existing checked-status dispatcher | 10 prototypes | No admission credit | 640 native/checked host matches; 11 refusals |

Retained C declarations select signatures; LLVM record names do not. Indexed
strides and projected source fields must agree. Whole global declarations
require an empty expression and matching storage size; fragments supply no
fact. Original index values, loads and verifier bounds/authority checks remain.
Two eventfs calls now reach the later four-pointer ABI refusal. The remaining
source refusals are 24 missing prototypes and 30 unsupported ABIs.

[Direct raw recount](BUSYBOX-INDEXED-CALL-TYPES-20261015-prior-count-correction.csv) also corrects the prior SSA extract: 21 missing prototypes
were removed; 18 calls lowered and three reached ABI refusal. Its remaining
62 refusals split into 34 missing prototypes and 28 unsupported ABIs.

P registration, safe eBPF target publication and WK admission/closure remain
pending. No new KVM execution, module batch or whole-image run.
[Groups](BUSYBOX-INDEXED-CALL-TYPES-20261015-groups.csv), [sites](BUSYBOX-INDEXED-CALL-TYPES-20261015-sites.csv),
[functions](BUSYBOX-INDEXED-CALL-TYPES-20261015-functions.csv), [counts](BUSYBOX-INDEXED-CALL-TYPES-20261015-counts.csv),
[diagnostics](BUSYBOX-INDEXED-CALL-TYPES-20261015-diagnostics.csv), [evidence](BUSYBOX-INDEXED-CALL-TYPES-20261015-evidence.csv).
P: [three requests](busybox-indexed-types-20261015.requests.json), [entry choices](BUSYBOX-INDEXED-CALL-TYPES-20261015-entries.csv).
Raw: `results/sc-indexed-call-types-20261015/`; LLVM 18.1.3. Canonical IR/BTF
borrowed in place; derived outputs and complete source snapshots compressed.
