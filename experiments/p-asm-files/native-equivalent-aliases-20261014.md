# Identical native helper aliases

| Rule / group | Size / BusyBox paths | Newly provided | Own-body admissions | Check |
|---|---|---:|---|---|
| Identical complete body, globals/callees, attributes and logical source type graph | 15 aliases / 16 paths | 2 aliases / 2 paths | Unmeasured; WK | 11 generic controls; two helper and two caller image-ABI checks; caller native calls 0→2 |

[Entry/caller CSV](native-equivalent-aliases-20261014.csv),
[count CSV](native-equivalent-aliases-20261014-summary.csv),
[compiler definition](native-equivalent-aliases-20261014.def).
The two providers are the already registered original
`__do_trace_pelt_cfs_tp` and `__do_trace_x86_fpu_regs_activated`.
Thirteen non-matches remain refused; no spelling/suffix alias inference.
Boundary availability becomes **1,410 / 1,480**, leaving **70 unavailable**.

WK uses the same `.build/p-native-body-retention-20261014/image` (1,549 IDs)
with this compiler definition. Its registration entries/flags/contracts stay
unchanged; only two compiler alias mappings are added. No new image, kernel
change, guest, native-entry differential or Linux admission claim.

Compressed host raw: `results/p-equivalent-native-aliases-20261014/`.
It contains the complete group query, controls, selected-unit extraction,
paired caller imports and prototype diagnostics. A strict metadata-node-ID
comparison initially finds zero despite equal bodies. Two deliberately swapped
nominal pointer prototypes pass the host physical-ABI importer: this is not
stock admission. The generator reuses the logical source graph comparator;
actual BTF and stock call contracts remain mandatory. V retains pointer/extent
work; SC retains indirect target closure. Largest remaining synthetic varargs
boundary gap covers 40 BusyBox paths and is not an original native symbol.
