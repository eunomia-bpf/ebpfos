| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Project a proven outside-module native callback out of a six-argument boundary | WK pending; 1 source call advanced, 0 prior binding graphs lost | One ABI family: 16,384 complete return/store pairs in KVM userspace, 0 differences; 11 refusal controls |

The complete 827-member scheduler inventory finds one request: `sched_rt_handler` passes fixed `do_proc_int_conv_minmax` to `do_proc_dointvec`. Identity and complete prototype must match; dynamic/NULL/mismatched/contracted interfaces remain unchanged, and inside-module APIs/callbacks are excluded. Matched production import advances this call; `proc_first_pos_non_zero_ignore` remains a source-ABI stop. [Calls](source-calls.csv), [controls](checks.csv), [counts](counts.csv).

Linked body: 213→195 instructions, stack 64→56 bytes, no forwarder/SIMD; callback dispatch becomes direct/inlined. Both Linux originals retain identical IR; four machine relocation operands follow `_ctype` moving 128 bytes. [Instructions](instructions.csv). KVM registers 7,356 IDs with registration/replacement 0; all 7,355 prior [graphs](prototypes.csv) and 241 per-CPU symbols/159,040 bytes [match](percpu.csv). The final family's instructions equal the executed binary. KVM executes this userspace family, not scheduler eBPF or a live sysctl. [Identities](identities.csv), [guest BTF](btf-identity.csv).

Regression audit first: `pick_task_idle` remains rejected at return instruction 12. Old scalar reads became a guarded typed load preserving `untrusted_ptr_or_null_`. Restoring scalarization would discard that fact; the typed-result ABI remains unresolved. [Retained pair](regressions.csv).

WK/RT: build with `sh tools/componentizer/native_set/build-callback-formals.sh OUT`; [replay](replay.py) on current coherent native IR/image/catalogs/member list, then relink current L1. P's `.build/p-native-binding-bulk-20261014/callback-formals/image` validates native boundaries only. [Fragment](callback.def). WK measures admission. Raw `results/p-native-callback-20261016/` contains compressed guest output, scoped instructions, failures and corrected receipts. No timing study, separate verification batch or verifier change.

After publication,removed the cited raw run,three finished own scratch directories and the redundant unstripped ELF: 3274 paths/536322048 allocated regular-file bytes,0 active readers;the consumed native IR/image and both shared P build roots remain. [Retirement](retirement.csv).
