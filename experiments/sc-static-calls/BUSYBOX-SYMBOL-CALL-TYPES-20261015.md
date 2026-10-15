# Checked call types across lazy symbol edges

| Rule / group | Advanced / admitted / lost | Differential test |
|---|---|---|
| Exact symbol BTF across every PHI/select edge; remaining source-type group:7 sites/6 functions | Advanced1 call/1 function; admitted unmeasured; lost0 | 1,006 originals:1409→1410/1421 calls; prior IDs and159 address uses unchanged |
| Retain scheduler class results and lazy bodies | Scheduler152 calls/66 source address uses unchanged | 86 symbol/edge controls +94 prior fragment controls; four invalid symbols and two unknown edges refuse |

`__get_unmapped_area` uses prototype628, already in the
[provider request](busybox-callback-layouts-20261015.requests.json).
All exact-name FUNC graphs, qualifiers, argument contracts and physical C ABI
must agree; no callee body or receiver permission is imported. Six type gaps
and five wider-pointer calls still refuse. Scheduler reference-layout and stock
exception/unwinder integration remain pending; no new provider or registration.

[Counts](BUSYBOX-SYMBOL-CALL-TYPES-20261015-counts.csv),
[all sites](BUSYBOX-SYMBOL-CALL-TYPES-20261015-sites.csv),
[controls](BUSYBOX-SYMBOL-CALL-TYPES-20261015-controls.csv),
[identities](BUSYBOX-SYMBOL-CALL-TYPES-20261015-identities.csv).
Raw: `results/sc-symbol-call-types-20261015/evidence.tar.gz` retains failed
approaches, frozen sources and scoped LLVM18.1.3 checks. Canonical inputs are
borrowed. Host diagnostics only; no KVM, module batch or admission/closure claim.
