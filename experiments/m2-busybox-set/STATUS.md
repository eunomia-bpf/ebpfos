# BusyBox end-to-end measurement

**Canonical cohort:** 1,062 executed functions /119,085 events; Linux `dd9ff6c42`, LLVM18.1.3. [Table](canonical-executed.tsv), [inputs](canonical.json): `/workspaces/canonical/20261005-dd9ff-i-arrays/` retains matching image/IR/map/BTF/config and lossless four-vCPU KVM trace. Current L1 fault/lease services; 9,517 native VARs /ten DATASECs /zero overlaps, stock BTF_LOAD passed. Earlier cohorts are previous measurements.

<!-- UNIFIED_ROUND_BEGIN -->
**End-to-end running: 16/1,009 (latest completed R/dd9 round, compiler `eb543980`).**

All 18 admitted objects loaded and bound together; 17 exercised /2,099 compiled calls. One function with 17 fallback calls and one uncalled binding excluded. BusyBox stdout identical, first divergence -1; executed-call share unmeasured. Compilation/admission diagnostics: 761/18. Against previous 994-root round: +10 compiled /-1 admitted /0 clean running; changed cohort/compiler/image, not an isolated rule gain.

Current canonical table below is a **stock-load projection**, not fresh matching-source composition: 997/1,009 retained rows join, 12 excluded /65 missing; 752 emitted /18 admitted. No current-pin running count yet.

| First stage | Functions | Leading failure classes |
| --- | ---: | --- |
| load | 731 | native permission 235; container offset 117; instruction at log end 109; scalar dereference 68; KOperation permission 48 |
| codegen | 162 | invalid inline-asm register/token 52; call argument limit 38; BPF stack limit 22 |
| entry | 69 | nonstruct pointer result 26; native BTF function absent 18; argument count 15 |
| extract | 11 | unavailable native import 11 |
| lower | 3 | invalid no_cfi record 3 |
| resolve | 3 | missing extern VAR 2; missing extern FUNC 1 |
| pending build | 65 | no retained compiler outcome |
| pending substitution | 18 | stock admitted, execution unmeasured |

| Blocking callee | Roots affected | Form class |
| --- | ---: | --- |
| _raw_spin_lock | 23 | native_kfunc_permission |
| kmem_cache_alloc_noprof | 9 | native_kfunc_permission |
| _raw_spin_lock_irqsave | 6 | native_kfunc_permission |
| __static_call_return | 5 | unavailable_native_import |

Full 761-object unchanged-byte control on canonical image: 18 admitted /3 resolve /740 verifier-load; complete four-vCPU/3GiB KVM, QEMU0. Against R's instrumented image: compiled/admitted delta 0/0, resolve 7→3, load 736→740; same admission names, no new composition. Five missing VAR failures clear; missing pcpu_block_refresh_hint is exposed. Numeric KOperation IDs and native authority differ; rebuild before binding.

Report replay groups six LLVM stack-trace tails, three dynamic-stack failures and three invalid no_cfi records across temporary paths/addresses. 54 reporting tests pass; all per-root outcomes and stage totals identical, compiled/admitted/running delta 0/0/0. Raw `results/m2-stable-clusters-20261005.tar.gz`; original KVM evidence `results/m2-array-pin-round-20261005.tar.gz`. No new guest claimed. Removed Python paths present 0/82; none restored/copied/called.

Retired old census launcher and two historical Python-driver/load adapters: they still referenced deleted ELF-processing helpers. Unified runner is `runtime/run_native_round.py`; recorded comparisons only. 54 unified-report and one saved-frontier test pass; deletion delta compiled/admitted/composed 0/0/0. Raw `results/m2-retire-census-20261005.tar.gz`.

Arena compat isolates, not verifies. [Handoff and next step](REPIN.md): lane I's fresh canonical unified round is building its instrumented native image; later outcomes pending. [Round history](../../docs/history/m2-busybox-unified-rounds.md). One owned active kernel build; completed evidence compressed, images/IR only on PVC.
<!-- UNIFIED_ROUND_END -->
