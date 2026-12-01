# u-percpu-xadd-20261011.tar.gz

Recorded 2026-10-10 from `results/u-percpu-xadd-20261011.tar.gz`. Run date 2026-10-11 (name); workstream U. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/u-imports/percpu-xadd-20261011.md](../../archive/experiments/u-imports/percpu-xadd-20261011.md):

> # U: per-CPU exchange-add
>
> Raw: `results/u-percpu-xadd-20261011/` (compressed, retained). Saved WK cluster: 33 XADD32rm failures in the largest U CPU/context cluster. WK alone measures whole-image admission.
>
> | Rule | Functions newly admitted | Differential test |
> |---|---|---|
> | Single unlocked GS XADD32/64; original width, old value and flags; typed CPU selection and field authority | 0 canonical bodies yet; WK pending. All XADD sites lower in the three touched core bodies, which still stop at indexed GS MOV64mr stores | 1,024 pairs across four CPUs, zero differences in both old values and all 64 output bytes, against the same original IR in a separate Linux guest |

Recorded command/input/tool observations:

- `u-percpu-xadd-20261011/first/initcall-debug.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sun Oct 11 14:36:30 UTC 2026

Observed results (source statements, including failed attempts):

- `u-percpu-xadd-20261011/recipe/kernel-build.log.gz`: 294 | st  a168t | i#c  d_e_failnwea y_s__ainclqiunier ecs_lcatsxs__l#o#c_kn(a.m.e.#)# __t_ cctlxa_sbst_f#_#a_cnqaumier#e#se(x_t_#V#A__cAoRnGsSt_r_u)c
- `u-percpu-xadd-20261011/recipe/kernel-build.log.gz`: stat  i270c |  D_E_FaIlNwEa_yLsO_CiKn_lGiUnAeR Dc_l1a(srsw_s#e#m__nwarmiet#e#,_ ts tcrluacsts _r#w#__sneammaep#h#oerxet,# #d_ocwonn_swtrriutcet(o_rT(-_>ilnoictk_)a,r gusp)_ w\r
- `u-percpu-xadd-20261011/host-final/full.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/.build/u-gs-xadd/tools/kop-bindings.so", "-load-pass-plugin=/workspaces/repository/.build/u-gs-xadd/tools/assembly.so", "-passes=ebpfos-koperation-bindings,p-x86-lower,verify", ".build/u-gs-xadd/host-last/full.bc", "-o", ".build/u-gs-xadd/host-last/full-lower.bc"], "rc": 0}
- `u-percpu-xadd-20261011/host-final/scalar_address.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/.build/u-gs-xadd/tools/kop-bindings.so", "-load-pass-plugin=/workspaces/repository/.build/u-gs-xadd/tools/assembly.so", "-passes=ebpfos-koperation-bindings,p-x86-lower,verify", ".build/u-gs-xadd/host-last/scalar_address.bc", "-o", ".build/u-gs-xadd/host-last/scalar_address-lower.bc"], "rc": 0}
- `u-percpu-xadd-20261011/host-final/word.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/.build/u-gs-xadd/tools/kop-bindings.so", "-load-pass-plugin=/workspaces/repository/.build/u-gs-xadd/tools/assembly.so", "-passes=ebpfos-koperation-bindings,p-x86-lower,verify", ".build/u-gs-xadd/host-last/word.bc", "-o", ".build/u-gs-xadd/host-last/word-lower.bc"], "rc": 0}
- `u-percpu-xadd-20261011/preload-library/candidate/matrix.log.gz`: ARITH_CASE name=negative_offset admitted=0 errno=13 executed=0
- `u-percpu-xadd-20261011/preload-library/candidate/matrix.log.gz`: ARITH_CASE name=unsupported_flag admitted=0 errno=22 executed=0
- `u-percpu-xadd-20261011/9342-prepare.log.gz`: CURSOR_RESULT_CONTRACTS functions=0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 616 regular files and read 72 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [u-percpu-xadd-20261011.tar.gz.001.csv](u-percpu-xadd-20261011.tar.gz.001.csv).
