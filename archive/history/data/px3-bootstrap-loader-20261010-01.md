# px3-bootstrap-loader-20261010-01

Recorded 2026-10-10 from `results/px3-bootstrap-loader-20261010-01`. Run date 2026-10-10 (name); workstream PX3; stored allocation 4,177,920 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/proto/archive/native-abi/bootstrap-loader-stages/README.md](../../../experiments/proto/archive/native-abi/bootstrap-loader-stages/README.md):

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
- `px3-bootstrap-loader-20261010-01/build.log.gz`: In file included from /workspaces/repository/.build/px3-bootstrap-loader-20261010-01/source/arch/x86/boot/compressed/error.c:7:
- `px3-bootstrap-loader-20261010-01:artifact-counts`: regular_files=6
- `px3-bootstrap-loader-20261010-01:artifact-counts`: member_bytes=4156311

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 6 regular files and read 6 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [px3-bootstrap-loader-20261010-01.001.csv](px3-bootstrap-loader-20261010-01.001.csv).
