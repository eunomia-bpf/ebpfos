# Unsized prototype join candidate, 2026-10-11

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Numeric address PHI/select extension: withheld | 0 claimed; zero new source matches among WK's 121 unsized-prototype failures | Not run; no product change or new fixture |
| Pushed nonnull-call, byte-extent, saved-address and varargs rules | Pending WK's containing full run | Existing 8,192-pair controls each match |

[Key CSV](PROTOTYPE-JOINS-20261011.csv). Raw `results/v-prototype-joins-20261011/`, compressed as `results/v-prototype-joins-20261011.tar.gz`. The diagnostic lazily reads only the 121 named functions from canonical IR in place: 227 pointer formals, ten existing numeric profiles, ten with the proposed join extension, zero newly matching profiles. It does not run preparation, compile original bodies or load programs. Seven earlier source extracts and the exact diagnostic/header snapshots are retained; no canonical IR/BTF/image was copied. A source match is not an admission or a proof that the prepared pipeline would select it.

WK `111520Z` has 125 BTF-class failures: 121 unsized prototypes, two incompatible tag combinations and two call-argument failures. All four historical V repairs remain admitted; `is_x86_event` still requires checked pmu phase evidence. No pointer/provenance/write contract was added. The [new compiler checkpoint](../../archive/history/wk-runs/wk-20261011T115921Z-compiler-readback.md) reports 17,248 compiled, +31 overall, including `misc_register`, `tty_init`, `vtconsole_class_init` and `vty_init`; changed compiler/image artifacts preclude exclusive rule attribution, and full-run admission/closure counts remain pending.
