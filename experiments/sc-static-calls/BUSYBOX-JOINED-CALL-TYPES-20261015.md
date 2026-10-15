# Call types across SSA joins

| Rule / complete group | Size | Advanced / admitted / lost | Differential test |
|---|---:|---|---|
| Compatible types on every PHI/select edge; typed field addresses | 55 missing-prototype sites | **21 type failures removed; 18 calls / 17 functions advanced**, admission unmeasured, lost **0** | 1635 controls; 40 opaque incoming-pointer refusals across all 18 sites; complete 1,006-function scope |
| Prior source and export ABI | 43 prior sites / 159 scheduler functions | All old calls, IDs and references retained | 4592 controls; exact scheduler 152-call/52-address report; seven new signatures, no duplicate alias exports |
| Existing status ABI | 10 prototypes | No admission credit | 220 frozen shared controls; 640 native/checked host matches; 11 refusals |

CORE gains: `kmsg_dump_desc`, `nbcon_emit_next_record`, `perf_event_aux_pause`.
Current BusyBox SC gains include `kobj_lookup` and `do_dentry_open`.
Incoming types are checked at predecessor edges, retaining all qualifiers/tags;
a cycle supplies only independent declarations, never an assumed type. This
selects the checked-call signature and grants no pointer bounds or authority.

62 call refusals remain. P registration, safe eBPF publication and WK
admission/closure remain pending. No new KVM/source execution or full batch.
[Groups](BUSYBOX-JOINED-CALL-TYPES-20261015-groups.csv), [sites](BUSYBOX-JOINED-CALL-TYPES-20261015-sites.csv),
[functions](BUSYBOX-JOINED-CALL-TYPES-20261015-functions.csv), [counts](BUSYBOX-JOINED-CALL-TYPES-20261015-counts.csv),
[alias diagnostic](BUSYBOX-JOINED-CALL-TYPES-20261015-alias-drift.csv),
[diagnostics](BUSYBOX-JOINED-CALL-TYPES-20261015-diagnostics.csv), [evidence](BUSYBOX-JOINED-CALL-TYPES-20261015-evidence.csv).
P: [seven signatures](busybox-joined-types-20261015.requests.json),
[per-entry choices](BUSYBOX-JOINED-CALL-TYPES-20261015-entries.csv).
Raw: `results/sc-joined-call-types-20261015/`; LLVM 18.1.3. Canonical IR/BTF
borrowed; frozen tools and scoped derived outputs compressed.
