# Fixed scalar packets for checked dispatch

| Rule / group | Size | Advanced / admitted / lost | Differential test |
|---|---:|---|---|
| Four typed pointers plus a fixed scalar-only packet | 25 sites / 20 functions, within complete 30-site ABI group | **25 advanced**, admitted unmeasured, lost **0** | 230 isolated controls; 704 host matches; 125 malformed-metadata refusals |
| Prior source coverage | 1,006 functions / 1,421 calls | Every previous call/ID/reference retained | 640 legacy host matches; exact scheduler 152-call/52-address metadata report |

All four object pointers remain ordinary typed kfunc arguments. Complete packet
BTF supplies the stock fixed-memory span and initialization checks; the native
entry rejects NULL before reading. Failure still reaches BPF's checked status
and stock exception. No verifier change, new KOperation or pointer-bit packet.
Four CORE functions and two BusyBox failure roots advance. Five wider-pointer
calls and nine missing prototypes remain refused. P registration and WK
admission/closure remain pending; no new KVM or source execution.

[Groups](BUSYBOX-FIXED-DISPATCH-20261015-groups.csv), [sites](BUSYBOX-FIXED-DISPATCH-20261015-sites.csv), [functions](BUSYBOX-FIXED-DISPATCH-20261015-functions.csv),
[counts](BUSYBOX-FIXED-DISPATCH-20261015-counts.csv), [entry choices](BUSYBOX-FIXED-DISPATCH-20261015-entries.csv),
[requests](busybox-fixed-dispatch-20261015.requests.json), [diagnostics](BUSYBOX-FIXED-DISPATCH-20261015-diagnostics.csv),
[evidence](BUSYBOX-FIXED-DISPATCH-20261015-evidence.csv). Raw: `results/sc-dispatch-abi-20261015/`.
Borrowed canonical IR/BTF; complete scoped snapshots and outputs compressed.
The isolated candidate excludes P's uncommitted hunks; its source report equals
the shared snapshot. Generated BTF import controls are metadata diagnostics.
