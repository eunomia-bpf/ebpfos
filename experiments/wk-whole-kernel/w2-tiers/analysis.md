The verifier-first W2 transaction completed in KVM on 2026-10-29. It published and restored **5,020 entries**. BusyBox produced `EBPFOS`, then the sorted lines `1`, `2`, `3` in both separate native and linked boots. Standard output, standard error and return codes matched; both workloads returned zero. The paired run took 331.840076 seconds.

| Source-function tier | Functions |
|---|---:|
| Verified | 1,235 |
| Trusted | 2,952 |
| Native | 18,491 |

The loaded entry programs comprise **1,363 verified and 3,657 trusted programs**. Function counts combine every declared copy of each source function. A native copy makes the function native in this exclusive tally; otherwise a trusted copy makes it trusted. The transaction receipt retains every loaded copy and its own tier, scope record and normal-verifier result. These component counts use COMPFIX's construction and SCREEN's component scheduler; the independent in-place census measures a different unit.

Each component is compiled through the recorded source contracts and scope passes. Its entry programs first load with the normal verifier. Only an actual normal rejection permits privileged trusted retry; successful normal loads retain the verified tier. Every trusted program in this run has a negative normal-load error and the raw rejection in `linked/tiers.json.gz`. Verified loads retain verifier statistics and are checked against the kernel-reported verified tier. Native exceptions retain discovery, compiler or target-binding refusal reasons.

The normal verifier now checks source components without the implicit RCU read-side protection supplied by a BPF runner. Their load-only tracing caller never executes at the native entry. Explicit locks continue to supply their scope. Trusted source exports retain Linux's argument and return calling convention; refined pointer types and offsets do not become separate verifier-proven requirements on native callers. Verified exports keep the pointer and contract checks. These changes happen during preparation, loading and linking.

Other prerequisites were generic: preserving original C import prototypes, refusing implicit-argument source calls during normal verification, and moving the verifier's liveness walk from the native task stack to heap frames. The latter retains its existing call and state limits. COMPFIX's local-recursion refusal leaves an unsupported component native as a whole. Previously declared compiler-native exceptions were retained while the previously compiled components were rebuilt; this is not a new maximum-coverage census.

Actual normal rejections, grouped by loaded program and ranked largest first:

| Rejection class | Programs |
|---|---:|
| Argument or BTF prototype | 1,386 |
| Native call contract or permission | 684 |
| Result calling convention | 513 |
| Pointer origin or lifetime | 332 |
| Indirect target type, trust or nullness | 273 |
| Field or write authority | 258 |
| Offset or object bounds | 138 |
| Verifier budget | 23 |
| Other reported reasons | 21 |
| Loop bound | 10 |
| Source C call needs implicit arguments | 8 |
| Ownership | 7 |
| Attachment | 3 |
| Pointer member access | 1 |

All 3,657 rejected programs loaded through the trusted path. Their raw reasons remain separate from the verified-program results; no census result grants a tier. The named indirect-call and implicit-argument messages above are present in the raw logs even though the shared diagnostic classifier does not recognize them.

Execution used Linux **7.1.8**, built with Ubuntu Clang/LLD **18.1.3** from kernel base `d1cb4b20aec446408b4648090350a32e4fc9080d` plus the three retained patches in [config.json](config.json). The after-initmem component catalog, source IR and contract BTF are the retained `v3`/`native-v3` inputs; final native targets are resolved against the execution image's own `native-v10/vmlinux.btf`. Compiler and binding refusals remain declared native exceptions. The retained W2 BPF backend is `/workspaces/wk-inputs/w2-unreachable/bpf-codegen`; its `--version` option is unsupported, as recorded in the raw tool log. The source preparation, tools, contracts, rebuild and final preparation paths are in the config. The published kernel change is `32dc72e823265110b7f8520c841df5720da9b197`.

Validation:

- Full paired KVM transaction: `results/tier-w2/w2-transaction-v10/`; `comparison.csv`, both workloads' output/error/status files, and the linked `tiers.json.gz` are the final evidence.
- KVM pointer-profile regression: `results/tier-abi-regression-04/`. The matching trusted source interface publishes, runs and restores; a mismatched argument count refuses publication.
- KVM liveness regression: `results/tier-liveness-03/`. Eight BPF call frames verify and run; the invalid stack-bound control rejects. The earlier stack-guard failure is retained under `results/tier-liveness-before/`.
- `make test`: **passed**. Raw log: `results/tier-w2/make-test-completion-v3.log`; status: `results/tier-w2/make-test-completion-v3.status.json`.

Earlier failed transaction attempts remain under `results/tier-w2/`. They stopped before publication and are not reported as completed transactions. The `v6` attempt was cancelled during host preparation to correct its BTF encoder; it did not start KVM. The final tests use WK's landed array-fixture correction; a shared compiler builder-scope error was repaired and its 15 capture controls passed before the full rerun.

BusyBox establishes the measured workload comparison. Trusted and native functions remain staged exceptions; this result does not claim that every kernel function executed or that those exceptions have a verifier proof. The compact extract is [counts.csv](counts.csv). Failed rows retain their observed program counts; source-function totals are filled only for the completed transaction.
