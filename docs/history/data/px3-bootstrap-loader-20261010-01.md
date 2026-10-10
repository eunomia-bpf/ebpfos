# px3-bootstrap-loader-20261010-01

Recorded 2026-10-10 from `results/px3-bootstrap-loader-20261010-01`. Run date 2026-10-10 (name); lane PX3; stored allocation 4,177,920 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/proto/bootstrap-loader-stages/README.md](../../../experiments/proto/bootstrap-loader-stages/README.md):

> Passing logs/config/commands/summary;
> descriptor fault/first build.
> Source differences captured at build start (`-01` present, `-02` none);
> `loglevel=6` hid the first informational line; runner uses 7.
> Compressed records total about 5.7 MiB. Both images built/read in
> `.build/px3-bootstrap-loader-20261010-01/`; no canonical image/IR/BTF copy.
> Full reproduction/options.
> Descriptor lesson;
> clock lesson.
> Preservation audit.

Recorded command/input/tool observations:

- `px3-bootstrap-loader-20261010-01/linux-console.log.gz`: Booting from ROM...Linux version 7.1.8-px3-boot-stages (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct 10 01:15:31 UTC 2026

Observed results (source statements, including failed attempts):

- `px3-bootstrap-loader-20261010-01/build.log.gz`: | stat   i14c |  # _d_efailwnaey s__i_nclitnex c_bltasfs__a##c_qnuamiere#s#(._..t)  _c_laastst_#r#i_bnaumte#e#__c_on(s(tbtrfu_dcetcolr_(t_taygpe( "*lc)on te\xt
- `px3-bootstrap-loader-20261010-01/build.log.gz`: ease  s561 | (_*(_lDoEcFaIlN_El_oUcNkL_OtC K___GpUeArRcDp(u_ n*a*m)e_,T )_)t
- `px3-bootstrap-loader-20261010-01/linux-console.log.gz`: Kernel panic - not syncing: Attempted to kill init! exitcode=0x00000009
- `px3-bootstrap-loader-20261010-01/build.log.gz`: In file included from /workspaces/repository/.build/px3-bootstrap-loader-20261010-01/source/kernel/panic.c:14:
- `px3-bootstrap-loader-20261010-01/build.log.gz`: 500 | s   ta14t | i#c  d_e_failnwea y_s__citnxl_ibntef _calcaqsusi_r#e#s_(n.a.m.e)# #___ta tctlraisbsu_t#e#___n(a(mbet#f#__dceocnls_ttruacgt(o"rc(o_nttyepxet _*alc)q u\
- `px3-bootstrap-loader-20261010-01/build.log.gz`: 294 | stati  561c |  ___D_EFaIlNwEay_sU_NiLnlOiCnKe_ GcUlAasRsD_#(#__nnaammee,# #__tt ycplea,s _su_n#l#o_cnka,m e_#_#eVxAt#_#A_cRoGnSs_t_)r       u        ct\o
- `px3-bootstrap-loader-20261010-01/build.log.gz`: In file included from /workspaces/repository/.build/px3-bootstrap-loader-20261010-01/source/arch/x86/boot/compressed/error.c:7:

The extract contains 120 observation/field/table rows from 2 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 6 regular files and read 5 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [px3-bootstrap-loader-20261010-01.001.csv](px3-bootstrap-loader-20261010-01.001.csv).
