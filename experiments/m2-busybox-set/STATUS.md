# BusyBox end-to-end measurement

**Canonical cohort:** 1,013 executed functions, 106,635 calls; Linux `983303c45`, LLVM 18.1.3. [Table](canonical-executed.tsv), [inputs](canonical.json): `/workspaces/canonical/20261005-983303c45/` (image, IR, matching map, BTF, config, raw trace, actual features/symbols/operation IDs). Native BTF: 8,815 VARs / ten DATASECs, I 3be0319b / pahole v1.31.

<!-- UNIFIED_ROUND_BEGIN -->
**End-to-end running: 14/1,020 in the latest completed a306 native round.** The new 983 cohort has no composed measurement. Columns retain R's frozen 1,020-root C++ `0a66e466` producer; runtime images differ.

| First stage/outcome | Completed a306 | 983 unchanged-object control | Leading 983 failure classes |
| --- | ---: | ---: | --- |
| load | 658 | 655 | native permission 307; other/interleaved 183; container offsets 46; operation permission 26 |
| resolve | 82 | 83 | missing variable BTF 53; type mismatch 29; missing function BTF 1 |
| codegen | 179 | 179 | invalid register/token 52; argument limit 41; stack limit 20 |
| entry | 70 | 70 | nonstruct pointer result 26; missing function BTF 18; argument count 16 |
| link | 1 | 1 | libbpf call relocation |
| extract | 11 | 11 | unavailable native import |
| lower | 2 | 2 | invalid no_cfi record |
| workload | 3 | — | a306: native fallback 1; uncalled 2 |
| pending substitution | — | 19 | admitted objects, no control source execution |

| Blocking callee (983 control) | Roots blocked | Form class |
| --- | ---: | --- |
| _raw_spin_lock | 29 | native_kfunc_permission |
| jiffies | 18 | missing_extern_variable_btf |
| _raw_spin_lock_irqsave | 10 | native_kfunc_permission |
| phys_base | 10 | missing_extern_variable_btf |

R a306: 758 emitted / 17 admitted and bound / 15 exercised / 14 clean running; 989 compiled calls, 17 sigaction_compat_abi fallbacks (excluded), kernfs_active and tracefs_d_revalidate uncalled (excluded). BusyBox stdout identical, first divergence -1, guest exit 0. Call share/native imports unknown. Independent full report in `results/m2-repin-983-20261005.tar.gz`; arena compat isolates, not verifies.
<!-- UNIFIED_ROUND_END -->

Latest 983 stock control: all 758 unchanged objects attempted, 19 admitted / 83 BTF-resolution / 655 verifier/load rejections / one libbpf relocation, zero ELF-open failures/pending cases; four-vCPU KVM/QEMU 0. Versus their a306 runtime: compiled +0, admitted +2 (io_serial_in/out), resolve +1, load -3. Missing fault service zero. No composed delta; actual operation IDs differ ([drift](KOPERATION-ID-DRIFT.md)).

Current 1,013-root projection: 1,008 producer rows / 752 emitted / 19 admissions, five pending build, twelve old roots outside trace. Stages: load 651, resolve 81, codegen 175, entry 68, link 1, extract 11, lower 2; native permission 305. Not a fresh matching-source build. Raw archive retains all first failures, hubs, counters and scoped changes.

983 trace: lossless exact joins to 20,959 IR definitions; fault/typed lease/context/reference services present, no generated native tracing-import table. Prior 991-root 260 cohort archived. Obsolete M2 builds removed before building; completed results compressed; one active two-job Kbuild remains and images/IR stay on PVC. Reload now resolves retained object filenames after R archives them, verified by all 758 KVM cases. 49 reporting tests pass; 0/82 removed generators present, none restored/copied/called.

[R/I/U/lane handoff](REPIN.md). Observed completed movement versus 5ed: compiled 730 -> 758 (+28), admitted 12 -> 17 (+5), running 11 -> 14 (+3). Cohort/runtime/compiler differ; this is not a paired gain. Next: matching-source unified round; later U c775e673d / I dc2288d2 / S 0b8743a6 landings are outside this frozen measurement. Exclude fallbacks and uncalled bindings.
