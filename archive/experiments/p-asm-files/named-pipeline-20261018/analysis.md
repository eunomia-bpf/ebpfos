| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Route the common prepared-catalog runner through RT’s resident named link/unlink service | **0 new; 37 retained together; lost 0** | Native and all five switch-point workload windows match; 185 entry-byte checks pass; active sets 37→0→37→0. |

All 63 retained candidates from [the full newly touched binding class](../binding-tail-20261018/analysis.md) were offered, freshly verified on the running stronger-context image, and checked by the same native-entry service. 45 load, 37 link; 18 program-load, seven context and one entry-contract refusals remain visible. Compilation/preparation are reused, not rerun or newly credited. [Functions](functions.csv), [commands](commands.csv), [counts](counts.csv), [differential](differential.csv).

The shared `ondemand_run.py --interface named` reuses its builder, KVM transport, candidate-path translation and count-only observer. No workstream runner or private linker is added. Native workload, link-all, unlink-all and both rollbacks use one resident service; named multi-function commands have multiple synchronized switch points, not one atomic cutover. All 37 match the previously linked set, so headline gain is **0**; PoCs #2/#4 remain unaccepted. Native caller-held entry contexts and composed real ops-family obligations remain open.

Observers record 944 compiled `mmap_action_prepare` calls; `pcpu_chunk_refresh_hint` records zero, other functions have no individual execution claim. No timing study or per-call cost claim. [Calls](call-counts.csv), [entry bytes](entry-bytes.csv), [journal](journal.csv), [inputs](inputs.csv), [source snapshot](sources.csv), [host controls](checks.csv). Final host readback adds an applied-transition-history check to the exact KVM replies; executable guest inputs are unchanged. The latest saved regression table names U/V, no P/SC regressions. WK alone owns the whole-image run.

Raw: `results/p-named-pipeline-20261018/`; real four-vCPU KVM, same retained image for both arms. Native code, BTF, prototypes, authority, verifier semantics and budgets are unchanged. Source image/catalog and canonical inputs are read in place. Duplicate guest staging is removed after checked export; final raw retirement follows pushed analysis/CSV. One P build root remains under 3 GB.

After pushed `5b0d1d4db`, retire raw and duplicate/rebuildable scratch: 1630208 allocated path bytes (not net free-space gain). Actual controller/manager, observer and all 63 candidate object/authority pairs retain in the one P root. [Retirement](retirement.csv).

RT’s concurrent move to `runtime.link.batch` removes reader helpers from the old compatibility shim; the host controls initially raised ImportError. They now follow the shared module and all seven pass again; no guest input or execution claim changes.
