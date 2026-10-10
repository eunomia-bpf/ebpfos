# WK: reduce sharded extraction range amplification

Raw: `results/wk-20261010T162136Z/extraction-window-control/`. [Per-reader results, phase clocks, memory and equality CSV](wk-20261010T162136Z-extraction-window.csv). This is a host extraction control against the active run's actual frozen generated prepared IR and `units` binary. It executes **305 real LLVM unit readers**, including one pilot, and invokes **zero IR lowering/codegen and zero KVM loads**. Source input and extractor bytes remain unchanged across the control. Canonical IR/BTF/images are referenced by the ordinary run and never copied by this control. The input/tool hashes and all per-process commands/stdout/stderr are retained.

`batch_units.cpp` applies `--start`/`--count` to global inventory IDs before filtering `id % shards`. The launcher's 512-entry range therefore selects only about 32 bodies per reader with 16 shards. The completed parent compilation really launched **672** readers for its 21,320-function inventory. Fresh readers still bound LLVMContext growth, but the old range reparses the same prepared image unnecessarily often.

The launcher now uses `min(2048, max(512, 128 * shards))` as its global range. This preserves the prior 512-entry range with fewer than four workers, allows up to 128 selected roots per reader with four or more workers, and caps the global range at 2,048. The current 16-worker configuration requires **176** readers. This changes host extraction scheduling, with the same source, compiler passes, object/verdict keys, guest configuration and verifier limits. Existing extraction cache records remain valid because emitted units/graph rows match exactly.

| 4,096-function sequential host control | Previous range | Larger range |
|---|---:|---:|
| Global range | 512 | 2048 |
| Shards/workers | 16 / 16 | 16 / 16 |
| Actual readers | 128 | 32 |
| Phase clock, including hash/compression (s) | 177.175728 | 101.778108 |
| Sum child user CPU (s) | 1633.783585 | 831.834098 |
| Peak single-reader RSS (KiB) | 812968 | 1020100 |

The subset clock is lower by **75.397620s** in this one sequential busy-host pair. Host warming and concurrent lane/load-preparation activity limit causal speed attribution. Larger ranges trade fewer parses for more retained per-reader IR: the subset's peak single-reader RSS increases from 0.775 to 0.973 GiB. These are individual child peaks, not a measured simultaneous total-host peak.

The larger-range arm then covers the **entire 21,320-function inventory** in 176 readers. All source-unit byte hashes match the real completed compilation records, and every emitted graph row matches the saved inventory. The paired subset's full unit/hash/size/function records also agree. No source function or auxiliary helper is skipped or substituted. The new subset plus remaining-range phase clocks sum to **515.217388s / 8.59 minutes**; this includes reader waiting, unit hashing, compression and graph checks. Its highest single-reader peak is **1071652 KiB**. It is **not a whole compilation or changed-rule rerun clock**. The parent checkpoint's 1737.819s includes image setup/extraction/compilation and is not an extraction-only comparison. The completed frozen-input single-plugin run remains 25.34 minutes; the few-minute target is not established. Pure pass changes with a reused extraction record do not gain from this scheduling change.

All **116 WK host tests pass in 1.294s**, including partial-resume preservation with one and sixteen workers; the latter now uses 16 rather than 32 readers for the small boundary-crossing inventory. The full control independently verifies all 21,320 real units/graph rows and terminal reader exits. No fresh stock verdict, admission/closure gain or kernel execution is claimed. The live controller continues load preparation of the compiler checkpoint's **13,964 original and 228 auxiliary compiled bodies** (+32 originals, no losses); admission and closure remain pending. U's typed-store patch remains withdrawn and no L1 arm runs.

The first pilot's `/usr/bin/time` wrapper was absent and returned 127 before a reader ran. Its stdout/stderr remain compressed separately. The actual pilot and comparison use Python `os.wait4` for each child's return code and RSS/CPU, with monotonic host clocks. `comparison.json.gz`, `units.jsonl.gz`, per-reader measurements/logs/manifests, the exact control source, before/after launcher/test sources and compressed test console retain all calculations. All generated unit bytes are initially retained compressed; they are removed only after this analysis and CSV are pushed, leaving the complete compressed per-function hash table and logs. The parent's ordinary two-completed-full-run retention remains unchanged.

After analysis/CSV commit `439f16f41` reached `origin/main`, cleanup removed 25,544 compressed generated unit payloads (5,058,186,753 bytes), leaving zero generated units in this control. The complete compressed per-function hash table, measurements, manifests and logs remain; active parent units/load objects were untouched. The cleanup counts are included in the adjacent CSV and raw `generated-unit-cleanup.json.gz`.
