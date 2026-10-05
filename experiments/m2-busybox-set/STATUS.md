# BusyBox end-to-end measurement

**Canonical cohort:** 991 executed functions, 106,078 calls; Linux `26081f95a`, LLVM 18.1.3. [Table](canonical-executed.tsv), [inputs](canonical.json): `/workspaces/canonical/20261005-26081f95a/` (image, IR, map, BTF, config, raw trace, actual features/symbols/operation IDs). Native BTF has 8,815 VARs using I 3be0319b / pahole v1.31.

<!-- UNIFIED_ROUND_BEGIN -->
**End-to-end running: 11/993 in the latest completed 5ed native round.** The current 260 cohort has no composed measurement. Columns below retain the same frozen 993-root producer; the runtime images differ.

| First stage/outcome | Completed 5ed | 260 unchanged-object control | Leading 260 failure classes |
| --- | ---: | ---: | --- |
| load | 409 | 619 | native permission 294; other/interleaved 162; container offsets 65; operation permission 18 |
| resolve | 308 | 96 | type mismatch 44; missing variable BTF 43; missing function BTF 9 |
| codegen | 141 | 141 | call argument limit 38; invalid register/token 30; memcpy builtin 14; … |
| entry | 65 | 65 | nonstruct pointer result 26; missing function BTF 18; … |
| link | 45 | 45 | native indirect address 44; libbpf call relocation 1 |
| extract | 11 | 11 | unavailable_native_import |
| lower | 2 | 2 | invalid no_cfi record |
| workload | 1 | — | 5ed sigaction_compat_abi native fallback |
| pending substitution | — | 14 | admitted objects, no control source execution |

| Blocking callee (260 control) | Roots blocked | Form class |
| --- | ---: | --- |
| _raw_spin_lock | 29 | native_kfunc_permission |
| jiffies | 15 | missing_extern_variable_btf |
| _raw_spin_lock_irqsave | 9 | native_kfunc_permission |
| phys_base | 7 | missing_extern_variable_btf |

R 82dea67e completed 5ed: 730 emitted / 12 admitted/substituted/exercised / 11 clean running; 1,241 compiled calls, 17 fallbacks from sigaction_compat_abi (excluded), stdout identical, first divergence -1. Call share/native imports unknown. Full completed report in `results/m2-repin-a306-20261005.tar.gz`; arena compat isolates, not verifies.
<!-- UNIFIED_ROUND_END -->

Latest 260 stock control: all 730 unchanged R objects attempted; 14 admitted / 96 BTF-resolution / 619 verifier/load rejections / one libbpf link-relocation failure, zero open failures/pending load cases, four-vCPU KVM/QEMU 0. Against 12cafe: compiled +0, admissions +0, resolve +0, load +0; two first failures swap between operation-permission and other load errors as descriptor IDs shift. No missing-fault-service failure and no composed delta ([drift](KOPERATION-ID-DRIFT.md)).

Current 991-root projection: 988 old producer rows / 727 emitted / 14 raw admissions, three pending build; five old roots outside trace. Stages load 617, resolve 95, codegen 141, entry 63, link 45, extract 11, lower 2; native permission 292. Not a fresh matching-source build. Full raw `results/m2-repin-260-20261005.tar.gz` retains first failures, hubs and scoped changes.

260 pin: lossless exact joins to 20,953 IR definitions; fault/typed lease/context/reference services present; no generated native tracing-import table. Prior 1,004-root 12cafe cohort archived. Removed about 1.3 GiB of obsolete M2 builds; compressed completed 4bce/12cafe/current results. One active two-job Kbuild remains; published inputs stay on PVC. Trace/load runners now remove completed rootfs/initrd automatically (verified in KVM). 49 reporting tests pass; 0/82 removed generators present, none restored/copied/called.

[R/I/U/lane handoff](REPIN.md). Compile with actual executed-image BTF/addresses/descriptor IDs before composition. Latest completed observation remains 730/12/11 on 5ed; new control is 730/14/unmeasured. The former 766/10/10 c58 result uses different source/runtime inputs and establishes no paired gain.

Next: fresh matching-source native unified round; S's later 983303c45 kernel and P/V compiler landings are outside this frozen control. Exclude fallbacks and unexercised objects from running.
