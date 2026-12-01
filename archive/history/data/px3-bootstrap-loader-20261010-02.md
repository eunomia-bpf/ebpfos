# px3-bootstrap-loader-20261010-02

Recorded 2026-10-10 from `results/px3-bootstrap-loader-20261010-02`. Run date 2026-10-10 (name); workstream PX3; stored allocation 1,716,224 bytes.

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

- `px3-bootstrap-loader-20261010-02/linux-console.log.gz`: Booting from ROM...Linux version 7.1.8-px3-boot-stages (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #2 SMP PREEMPT Sat Oct 10 01:23:36 UTC 2026

Observed results (source statements, including failed attempts):

- `px3-bootstrap-loader-20261010-02/build.log.gz`: 101 | c   la26s | s#_ldoecfailn_el ocCkO_NcCoAnTsEtNArTuEc(tao,r
- `px3-bootstrap-loader-20261010-02/build.log.gz`: 500 | s  t168a | ti#c  d_e_failnweay s__i_nalciqnuei rcleass_sc_t#x#__lnoacmke(#.#._.t)  c_l_acstsx__#b#t_fn_aamceq#u#i_rceosn(s_t_rVuAc_tAoRrG(S__t_y)p
- `px3-bootstrap-loader-20261010-02/linux-console.log.gz`: PX3_BOOT_RESULT stage=pre_workqueues error=0 value=74565 jited=1 jit_bytes=27 verified=2 load_ns=0 bad_error=-13 reject_ns=0
- `px3-bootstrap-loader-20261010-02/linux-console.log.gz`: PX3_BOOT_RESULT stage=early error=0 value=74565 jited=1 jit_bytes=27 verified=2 load_ns=0 bad_error=-13 reject_ns=0
- `px3-bootstrap-loader-20261010-02/linux-console.log.gz`: PX3_BOOT_RESULT stage=pure error=0 value=74565 jited=1 jit_bytes=27 verified=2 load_ns=0 bad_error=-13 reject_ns=0
- `px3-bootstrap-loader-20261010-02/summary.json`: [4].bad_error=-13
- `px3-bootstrap-loader-20261010-02:artifact-counts`: regular_files=8
- `px3-bootstrap-loader-20261010-02:artifact-counts`: member_bytes=1688190

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 8 regular files and read 7 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [px3-bootstrap-loader-20261010-02.001.csv](px3-bootstrap-loader-20261010-02.001.csv).
