# BusyBox end-to-end measurement

**Canonical cohort:** 1,009 executed functions, 109,951 calls; Linux `c775e673d`, LLVM 18.1.3. [Table](canonical-executed.tsv), [inputs](canonical.json): `/workspaces/canonical/20261005-c775e673d/` (image, IR, matching map, BTF, config, raw trace, actual features/symbols/operation IDs). Native BTF: 9,446 VARs / ten DATASECs, I dc2288d2 scoped storage / pahole v1.31.

<!-- UNIFIED_ROUND_BEGIN -->
**End-to-end running: 18/991 in the latest completed 260 native round.** Current c775 composition is unmeasured. Columns retain the same frozen 991-root C++ `17f92ccf` producer; runtime images differ.

| First stage/outcome | Completed 260 | c775 current-object control | Leading c775 failure classes |
| --- | ---: | ---: | --- |
| extract | 812 | 812 | unavailable native import |
| load | 118 | 118 | other/interleaved 47; container offsets 20; operation permission 12 |
| codegen | 18 | 18 | invalid register/token 5; rsp constraint 3; argument limit 2 |
| entry | 17 | 17 | missing function BTF 7; argument count 5; context-result ABI 2 |
| resolve | 3 | 3 | missing variable BTF |
| lower | 1 | 1 | instruction-combining fixpoint |
| workload | 4 | — | native fallback 1; uncalled 3 |
| pending substitution | — | 22 | admitted objects, no control source execution |

| Blocking callee (current frozen control) | Roots blocked | Form class |
| --- | ---: | --- |
| write_ibpb | 808 | unavailable_native_import |
| asm_load_gs_index | 2 | unavailable_native_import |
| blake2s_compress_avx512 | 2 | unavailable_native_import |
| jiffies | 2 | missing_extern_variable_btf |

R 260: 143 emitted / 22 admitted and bound / 19 exercised / 18 clean running; 6,629 compiled calls, 17 sigaction_compat_abi fallbacks (excluded), is_mergeable_anon_vma/kernfs_active/tracefs_d_revalidate uncalled (excluded). BusyBox stdout identical, first divergence -1, guest exit 0. Call share/native imports unknown. Independent completed report: `results/m2-current-260-20261005.tar.gz`; arena compat isolates, not verifies.
<!-- UNIFIED_ROUND_END -->

Latest current-object control: all 143 unchanged objects attempted on c775, 22 admitted / three BTF-resolution / 118 verifier/load rejections; zero ELF-open/link failures/pending cases, four-vCPU KVM/QEMU 0. Versus their 260 native runtime: compiled +0, admitted +0, resolve +0, load +0; eleven failure classes change, twenty-two records become pending substitution. Native permission one versus three; missing fault zero. No composed delta; operation IDs differ ([drift](KOPERATION-ID-DRIFT.md)).

Current 1,009-root projection: 988 producer rows / 143 emitted / 22 admissions, twenty-one pending build, three old roots excluded. Stages: extract 810 (write_ibpb 806), load 118, resolve 3, codegen 18, entry 16, lower 1; native permission one. Not a matching-source rebuild. Raw archive retains all failures, hubs and counters.

Earlier unchanged 758-object control: 19 admitted / 72 resolve / 666 load / one relocation. Versus 983: compiled/admitted +0/+0, resolve -11/load +11; eleven scoped-static VARs resolve, 26 old descriptor IDs become nonfunctions. Raw `results/m2-repin-c775-20261005.tar.gz`. Separate producer/cohort; not pooled with the latest 143 objects.

c775 trace: lossless exact joins to 20,959 IR definitions; current fault/typed lease/context/reference and nonsleeping TSC services; no generated native tracing-import table in minimal pin. Prior 1,013-root 983 cohort archived. Results compressed, temporary object/guest copies retired, one active two-job Kbuild; image/IR stay on PVC. Generic measure-pin.py verified by KVM trace/features/758 loads and reports. 49 reporting tests pass; 0/82 removed generators present, none restored/copied/called.

[R/I/U/lane handoff](REPIN.md). Latest completed observation vs a306: compiled 758 -> 143 (-615), admitted 17 -> 22 (+5), running 14 -> 18 (+4); authority cut/cohort/image/compiler changed, not a paired gain. Next: target write_ibpb's unavailable assembly import and build/compose the new cohort using actual final-image BTF/addresses/descriptor IDs. Exclude fallbacks and uncalled bindings.
