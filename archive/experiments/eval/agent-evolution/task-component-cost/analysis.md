# Matched ordinary mmap and munmap cost of a two-export component

Four uninstrumented real KVM boots compare Linux native, unchanged compiled and scalar-proposal compiled versions with one controller/image. Every one of six immutable views owns both real mmap and unchanged Linux-derived munmap graphs. Native-only sham boots load the same twelve graph inputs but select native for every label. Native-before/after windows bracket the counterbalanced original/proposal labels; three resident copies and reversed consumption retain placement/history variation. A separate fifth short boot supplies actual compiled entry witnesses; its timings never enter the cost tables. [Attempts](attempts.csv), [actual exports](exports.csv).

Every four-form trial matches PID, prealigned address, length (3/7/511 pages), protections, flags, fd, zero offset and before/active VMA counts. All data, CPU and VMA enumeration/checks are outside the two separate CLOCK_MONOTONIC brackets. Both first/last file pages are touched and the first restored before munmap timing; this is a warmed endpoint-touch workload rather than a full-mapping page sweep. Hardware-cache and page-table state are not measured or proven identical by matching these visible inputs. Each VMA adds exactly one map and restores the prior count after unmap. The scalar proposal leaves the already aligned arguments unchanged; every form performs one mmap and one munmap. Thus both ordinary successful syscall costs match semantic work. [Per-trial matches](input-matches.csv), all per-arm samples and [grouped check outcomes](checks.csv). Full ordered check rows remain compressed in raw. Native state still owns permissions, locks and lifetime validation.

| Boot | Syscall | Label (-1 native,0 original,1 proposal) | Median ns | p95 ns | Maximum ns |
|---|---|---:|---:|---:|---:|
| active-forward | mmap | -1 | 1280.0 | 2121 | 3170 |
| active-forward | mmap | 0 | 1330 | 2050 | 2870 |
| active-forward | mmap | 1 | 1360 | 2190 | 2470 |
| active-forward | munmap | -1 | 3490.0 | 158763 | 4501982 |
| active-forward | munmap | 0 | 2430 | 131743 | 271886 |
| active-forward | munmap | 1 | 3490 | 169634 | 263116 |
| sham-forward | mmap | -1 | 1280.0 | 2030 | 4240 |
| sham-forward | mmap | 0 | 1260 | 1890 | 2410 |
| sham-forward | mmap | 1 | 1260 | 1990 | 2990 |
| sham-forward | munmap | -1 | 3490.0 | 168044 | 3880126 |
| sham-forward | munmap | 0 | 2451 | 163524 | 223355 |
| sham-forward | munmap | 1 | 2420 | 194254 | 243946 |
| sham-reverse | mmap | -1 | 1300.0 | 2290 | 8021 |
| sham-reverse | mmap | 0 | 1300 | 2270 | 24310 |
| sham-reverse | mmap | 1 | 1300 | 2180 | 8610 |
| sham-reverse | munmap | -1 | 3500.0 | 223715 | 411329 |
| sham-reverse | munmap | 0 | 2970 | 272456 | 1814330 |
| sham-reverse | munmap | 1 | 3530 | 256866 | 359398 |
| active-reverse | mmap | -1 | 1270.0 | 2080 | 27961 |
| active-reverse | mmap | 0 | 1330 | 2230 | 27991 |
| active-reverse | mmap | 1 | 1340 | 2170 | 26761 |
| active-reverse | munmap | -1 | 3490.0 | 150095 | 1122338 |
| active-reverse | munmap | 0 | 2550 | 152606 | 256288 |
| active-reverse | munmap | 1 | 3521 | 138984 | 853628 |

Pooled values are descriptive. [Each mapped size](by-size.csv), [every copy/size cell](windows.csv), [both native brackets and signed contrasts](contrasts.csv) and [all signed ranges](signed-ranges.csv) retain regressions rather than selecting a best loaded copy. Delta is the measured label median minus its two native-neighbor medians' mean. No sham or empty-clock subtraction is applied.

| Boot | Syscall | Label | Minimum signed stratum delta ns | Maximum ns |
|---|---|---:|---:|---:|
| active-forward | mmap | 0 | -300.5 | +345.0 |
| active-forward | mmap | 1 | -290.5 | +550.0 |
| active-forward | munmap | 0 | -75747.0 | +28920.5 |
| active-forward | munmap | 1 | -75747.0 | +119613.0 |
| sham-forward | mmap | 0 | -485.5 | +80.0 |
| sham-forward | mmap | 1 | -505.5 | +445.0 |
| sham-forward | munmap | 0 | -141228.5 | +84061.5 |
| sham-forward | munmap | 1 | -141178.5 | +184169.0 |
| sham-reverse | mmap | 0 | -580.0 | +590.0 |
| sham-reverse | mmap | 1 | -660.0 | +660.0 |
| sham-reverse | munmap | 0 | -114757.5 | +249611.0 |
| sham-reverse | munmap | 1 | -114767.5 | +247906.0 |
| active-reverse | mmap | 0 | -200.0 | +480.0 |
| active-reverse | mmap | 1 | -220.0 | +595.0 |
| active-reverse | munmap | 0 | -75517.5 | +145925.0 |
| active-reverse | munmap | 1 | -75547.5 | +53362.0 |

Both native and compiled phases already use the same 4ef task-entry substrate. These are whole successful mmap/munmap syscall costs through the existing checked native state boundary, not the cost of adding dispatch to upstream Linux or separated JIT/binding/native-callee prices. Munmap's unchanged source object is shared across original/proposal labels, but its separately loaded targets still have distinct placements. Equal/smaller pooled medians cannot price the selector at zero; native shams are different boot histories and no stationary noise model is inferred. This also does not causally measure the cost of adding munmap relative to [the older mmap-only cohort](../task-entry-identical/analysis.md).

All 58,640 checks pass across 4,500 mappings, including 4,464 primary mappings/8,928 ordinary syscall clocks. All 60 graph instances admit and release. The separate observed boot executes 36 mappings and records exactly **18 compiled mmap and 18 compiled munmap calls**, covering every loaded version/copy/size. Native brackets contribute no target hits. [Observed counters](observed-entry.csv) match each view's checked jobs; probes and their objects detach before graph release. Probe timings stay only in their own raw/sample table. No new original name or agent keep decision is credited.

[Selection API latency](selection-latency.csv) remains separate from ordinary calls; no machine-wide pause is measured. [Charged agent component episodes](../../../../../experiments/eval/agent-evolution/task-agent-component/analysis.md) retain workload benefit, qualification/lifecycle cost and the refused episode's loss; this aligned-input control supplies no additional usefulness claim. [The earlier negative shared-mm reversed result](../task-agent-shared-mm/analysis.md) also remains. [Five research questions](research-questions.csv) preserve those scopes. Composition/startup/session cost is not amortized into these single-call prices.

All five boots use one frozen binary, existing image4ef3acb80f74 read in place,4CPUs/2GiB, checked CLOCK_MONOTONIC and TSC before/after, unchanged inherited2048-subprogram ceiling versus upstream256 and million-instruction limit. [Controller toolchain](host-controller-toolchain.csv) is recorded separately. Original/proposal/munmap bodies and field authority are retained objects, not newly rebuilt under the active census compiler. No new verifier, kernel, JIT, KOperation, budget, placeholder or canonical IR/BTF/image copy. Raw:`results/wk-task-component-cost-20261017T131417Z/`:compressed full tables/serial, real verifier/JIT exports, exact build/commands and prepared/source/guest-launch input archives. Replay `run.py --prepare`, then `--state STATE --arm ARM` for each named arm; read with `report.py --raw RAW --out OUT`.

After result commit `2eaad38f7` was pushed, 93 archived build members matched. The completed owned build and older shared-mm full raw were removed after pushed analysis/CSV readback. [Retirements](retirement.csv) are allocated file bytes,not exclusive physical space freed. Latest component-episode/call-cost full raws,six minimal frozen replay inputs and active census remain.
