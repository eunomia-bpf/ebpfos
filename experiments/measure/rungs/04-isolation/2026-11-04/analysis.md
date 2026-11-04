# Kernel measurement

Path: build. Stage: verification.

Scope: Corrected Native37 rung4 build/admission stage after complete canonical A0; original configured C ELF definitions joined with original module source inventory and completed corrected Source compilation metadata. Full selected export manifest supplies preboot verdicts. No link, boot, runtime or live replacement result is claimed; no Source/preparation/export is replayed.

Question: how many C definitions in the configured ELF image compile, run from boot, verify, and can be replaced live?

Setup: the compiler census, original definition inventory, native kernel, exporter, linker and workloads are named in [config.json](config.json). Raw commands, failures and KVM output: `results/measure-rung4-native37-admission-20261104`.

Definition image: `/workspaces/IMAGE-inputs/04-isolation-dynamic-matched/native-global-vars.vmlinux`. If linking fails, this is the native baseline; no completed AOT denominator is claimed.

| Measure | Definitions |
|---|---:|
| definitions | 27953 |
| compiled | 27953 |
| running_ebpf_from_boot | unknown |
| verified | 2811 |
| live_replaceable | unknown |
| native | 0 |

Result: passed.

Limits: installed eBPF from boot is image placement, not a call witness for every body. Missing compile or same-image live-publication evidence is unknown. Trusted code has no verifier safety claim. Other coverage reports are diagnostics with different inputs and counting units.

Conclusion: The completed stages are published; unavailable later stages remain unknown.

Operator-requested preboot comparison with published rung2:

| Stage | Definitions | Compiled | Running eBPF from boot | Verified | Live-replaceable | Native |
|---|---:|---:|---:|---:|---:|---:|
| Rung2 published verification | 25877 | 25877 | unknown | 2179 | unknown | 0 |
| Rung4 compilation | 27953 | 27953 | unknown | unknown | unknown | unknown |
| Rung4 verification | 27953 | 27953 | unknown | 2811 | unknown | 0 |

Rung4 verifies 2811/27953 (10.06%), compared with rung2 2179/25877 (8.42%). The verified-definition count is higher by 632 and the fraction by 1.64 percentage points. There is no aggregate count/fraction drop relative to that published reference. The configurations and engines differ; this is not a same-input causal attribution or a claim that every rung2 verified definition preserves its verdict. The fixed denominator and six-number rules are unchanged.

Per-definition rows for this completed stage are in ../2026-11-04.csv and its numbered parts, and in stages/verification.csv and its numbered parts. Published rung2 reference rows remain in ../../02-network/2026-11-03/stages/verification.csv and its numbered parts. comparison.csv records the six summary fields and source paths; no raw export-row total is used as a definition count. Selected-export CSV inputs transcribe the final joined manifest without aggregation; the existing measure command performs the configured C-definition join.

Validation: the standard measurement command exited0 using completed Source metadata and the real full matched-engine44 canonical A/export receipts. No Source, corpus preparation, binding, exporter, link or guest was replayed by MEASURE. Native37 executable sections are recorded byte-identical after global-VAR BTF repair. Original native oracle pass and separate native-only collector failure remain distinct; neither supplies AOT B.

Limits and next step: this completes the requested build/admission comparison before IMAGE links/boots B. Running eBPF, runtime publication, live replacement and restoration remain unknown until their own matching execution receipts. The historical rung3 result744 and canonical rung1 Native49/AOT51 remain unchanged.

Retention: fresh inventory metadata stays under the one existing MEASURE build root; no MEASURE compiled/image output or node scratch was created. Shared IMAGE inputs, the completed-IR archive and its restore-before-stage1-retry instruction remain untouched.
