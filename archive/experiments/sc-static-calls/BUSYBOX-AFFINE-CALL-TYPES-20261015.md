# Affine callback container views

| Rule / group | Size | Advanced / admitted / lost | Differential test |
|---|---:|---|---|
| Preserve signed container views across every PHI/select edge | 8 sites / 8 functions | **8 advanced**, admitted unmeasured, lost **0** | 962 controls; 16 offset disagreements, 16 unknown edges and 16 unseeded cycles refuse |
| Prior source coverage | 1,006 functions | Every old call, prototype ID and reference retained | 7860 controls on 78 earlier sites; exact scheduler 152-call/52-address metadata report |
| Existing checked-status dispatch | 10 prototypes | No admission credit | 640 native/checked host matches; 11 status refusals |

A joined view requires the same full source pointer graph and signed offset on
every incoming edge, checked at its predecessor. Recursion contributes only an
independent declaration. Original pointer arithmetic and loads remain; this
supplies a callback signature, never memory authority or a closed target set.
The complete group disappears: 17→9 missing prototypes; 30 unsupported ABIs
remain. Six additional L1 requests use the existing checked-status mechanism.
P common-image registration, safe publication and WK admission remain pending.
No new KVM, source execution or compilation/admission batch.

[Groups](BUSYBOX-AFFINE-CALL-TYPES-20261015-groups.csv), [sites](BUSYBOX-AFFINE-CALL-TYPES-20261015-sites.csv),
[functions](BUSYBOX-AFFINE-CALL-TYPES-20261015-functions.csv), [counts](BUSYBOX-AFFINE-CALL-TYPES-20261015-counts.csv),
[entry choices](BUSYBOX-AFFINE-CALL-TYPES-20261015-entries.csv), [requests](busybox-affine-call-types-20261015.requests.json),
[diagnostics](BUSYBOX-AFFINE-CALL-TYPES-20261015-diagnostics.csv), [evidence](BUSYBOX-AFFINE-CALL-TYPES-20261015-evidence.csv).
Raw: `results/sc-loop-call-types-20261015/`; LLVM18.1.3. Canonical IR/BTF
borrowed; scoped outputs and complete compiler snapshots compressed. Failed
harness attempts remain diagnostic; final controls pass.
