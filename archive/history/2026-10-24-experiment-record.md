# Experiment record (2026-10-24)

On 2026-10-24, `experiments/` held 2,226 study directories with 8,179 code files, including 943 per-study report scripts. (The 8,420 figure in user-instruction.md also counted files directly under each family.) Every study is listed in [experiments-catalog-2026-10-24.csv](experiments-catalog-2026-10-24.csv), with the first result line of its analysis, or for studies without an analysis, the commit that created it.

## What was removed

The cleanup removed one-off code files (`.py`, `.c`, `.cpp`, `.h`, `.sh`) from 405 older studies, 1,668 files in total. A study qualified only if all of the following held:
- it is outside `archive/experiments/proto`;
- it has an analysis;
- no file in it changed in the last 12 hours;
- no code elsewhere in the repository names it.

The analysis, CSV, config and patch files stay in place. The catalog marks these studies with `scripts_removed=1`. To restore a study's code, run `git checkout <cleanup commit>^ -- <study>`.

`archive/experiments/proto` (717 prototypes) was left as the 2026-10-17 review arranged it ([repo-layout.md](../repo-layout.md)).

## Families

| Family | Studies | Period | What it tried | Outcome | Now |
|---|---|---|---|---|---|
| `rt-live` | 593 | 10-15 to 10-24 | In-place linking at function entries; per-process versions through per-task syscall tables; lifecycle checks across fork, exec, threads and credentials. | `kernel/kernel/ebpfos/function_entries.c`, `task_views.c` and `tools/rt.py`. Whole image: 3,707, later 3,717, of 20,965 functions linked. Per-process versions shown on credential-query syscalls and file operations. Most later studies were lifecycle variants. | RT; variants stopped 10-24 |
| `eval` | 263 | 10-17 to 10-24 | The research questions: per-call cost of witnessed functions, robustness (RQ4), usefulness, OpenSSL dense callers, a TTY stable fix compared with livepatch. | vm_stat_account costs 17.7–18.4 ns per call (1.83–1.98× native). RQ4 is done. Accounting changes gained 20–32% and CRC reuse 21–23%. The TTY fix removed 4,112 encoding errors. | WK |
| `p-asm-files` | 253 | 10-16 to 10-24 | Compiler lowering: assembly, native-entry ABI, pointer and scalar argument packets, loop exits. | Small whole-image steps, for example +3 bodies to 3,405 admitted. 15,341 of 20,965 compiled. | P |
| `u-imports` | 217 | 10-14 to 10-24 | Effects and field analysis: typed globals, field-writer census, field candidates behind loop and pointer stops. | 11,376 stack writes in 2,886 functions; 105 loop stops and 177 pointer-origin stops attributed. Hint admissions are still small. | U, merging into `tools/componentizer/effects` |
| `pp-process-versions` | 50 | 10-16 to 10-17 | The earlier PP lane's per-process component versions, including field-admission and effect reports. | Merged into RT on 10-17. Its field analysis is one of the four duplicate analyses. | Closed |
| `wk-whole-kernel` | 37 | 10-13 to 10-24 | Whole-image census, STATUS, cache and disk incidents. | The census pipeline. Disk-full and table-serialization recoveries are recorded. | WK |
| `sch-file-link` | 34 | 10-16 to 10-17 | Linking the scheduler file by file. | 239, then 240, of 827 scheduler functions linked. | Closed when on-demand whole-image linking replaced the whole-module target |
| `v-verifier` | 23 | 10-07 to 10-24 | Verifier types, numeric regressions, link refusals. | 10 refused functions linked through RT batches (3,707 to 3,717). | V |
| `p-planner` | 19 | 10-02 to 10-12 | Compiler planner rules and KOperation opcodes. | Folded into `tools/componentizer`. | Closed |
| `rt-linking` | 7 | 10-24 | Private text pages (retired), source compatibility and source protocols. | 131,080 private seek calls in two co-running process groups. | RT |
| `v-linking` | 4 | 10-24 | Native source builds, native transactions, source link units. | 1,024 native functions switched together over four rounds while a worker kept calling them. | V |
| Older families (`a-asm`, `arena-*`, `kfifo-*`, `m2-*`, `m3-*`, `sc-static-calls`, `wk-busybox-*` and others) | small | before 10-14 | See [README.md](README.md) and the catalog. | | Closed |

## Shared code that replaces per-study scripts

- **Guests:** `tools/kvm_guest.py`.
- **Pipeline stages:** `runtime/link/pipeline.py`.
- **Linking stages:** `tools/rt.py`.
- **Effects analysis:** `tools/componentizer/effects` (owner U). It replaces the field-write analyses in `archive/experiments/p-asm-files` (record and address-copy writers), `archive/experiments/pp-process-versions` (field and effect reports), `archive/experiments/u-imports` (field writers) and `archive/experiments/rt-linking` (source effects).
- **Kept for now:** 370 studies whose code other code still references (`kept_referenced=1` in the catalog). They are candidates for moving into `tools/`.
