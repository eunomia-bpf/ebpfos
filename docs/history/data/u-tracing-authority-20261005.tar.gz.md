# u-tracing-authority-20261005.tar.gz

Recorded 2026-10-10 from `results/u-tracing-authority-20261005.tar.gz`. Run date 2026-10-05 (name); lane U; stored allocation 17,268,736 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/u-imports/TRACING-AUTHORITY.md](../../../experiments/u-imports/TRACING-AUTHORITY.md):

> Raw evidence: `results/u-tracing-authority-20261005/` (C++ reports, generated
> declaration, kernel build, both guest logs and image hash). The guest image
> was built from the shared kernel checkout while other lanes had uncommitted
> changes; the targeted kernel files were compiled and committed separately.
> The latest typed-export cohort has **784/1,031 host-opened compiler objects**
> and no stock guest admission measurement yet. The older raw-slot checkpoint
> is **13 compiled / 6 stock admitted**. This step establishes a generic field
> handoff; it does not claim a cohort admission or composed-execution gain.

Recorded command/input/tool observations:

- `u-tracing-authority-20261005/guest-tracing/guest.log`: Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #12 SMP PREEMPT Mon Oct  5 07:30:17 UTC 2026
- `u-tracing-authority-20261005/guest-raw/guest.log`: Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #12 SMP PREEMPT Mon Oct  5 07:30:17 UTC 2026

Observed results (source statements, including failed attempts):

- `u-tracing-authority-20261005/guest-btf-versions.json`: functions.ERR_getErrorString[0].canonical_prototype=["fn","ptr(const([\"INT\",\"char\",1,\"(none)\",0,8]))",["[\"ENUM\",\"(anon)\",4,\"UNSIGNED\",[[\"ZSTD_error_no_error\",0],[\"ZSTD_error_GENERIC\",1],[\"ZSTD_error_prefix_unknown\",10],[\"ZSTD_error_version_unsupported\",12],[\"ZSTD_error_frameParameter_unsupported\",14],[\"ZSTD_error_frameParameter_windowTooLarge\",16],[\"ZSTD_error_corruption_detected\",20],[\"ZSTD_error_checksum_wrong\",22],[\"ZSTD_error_literals_headerWrong\",24],[\"ZSTD_error_dictionary_corrupted\",30],[\"ZSTD_error_dictionary_wrong\",32],[\"ZSTD_error_dictionaryCreation_failed\",34],[\"ZSTD_error_parameter_un
- `u-tracing-authority-20261005/guest-btf-versions.json`: functions.ERR_getErrorString[0].prototype=["fn","ptr(const([\"INT\",\"char\",1,\"(none)\",0,8]))",["typedef ERR_enum(typedef ZSTD_ErrorCode([\"ENUM\",\"(anon)\",4,\"UNSIGNED\",[[\"ZSTD_error_no_error\",0],[\"ZSTD_error_GENERIC\",1],[\"ZSTD_error_prefix_unknown\",10],[\"ZSTD_error_version_unsupported\",12],[\"ZSTD_error_frameParameter_unsupported\",14],[\"ZSTD_error_frameParameter_windowTooLarge\",16],[\"ZSTD_error_corruption_detected\",20],[\"ZSTD_error_checksum_wrong\",22],[\"ZSTD_error_literals_headerWrong\",24],[\"ZSTD_error_dictionary_corrupted\",30],[\"ZSTD_error_dictionary_wrong\",32],[\"ZSTD_error_dictionaryCreation_failed\",
- `u-tracing-authority-20261005/field-load/programs.tsv`: rows=0
- `u-tracing-authority-20261005/test-owned.tsv`: rows=1
- `u-tracing-authority-20261005/test-owned.tsv`: counts.status.owned=1
- `u-tracing-authority-20261005/report.tsv`: outcomes[1506].status=mutable_pointer_needs_effect
- `u-tracing-authority-20261005.tar.gz:artifact-counts`: regular_files=45
- `u-tracing-authority-20261005.tar.gz:artifact-counts`: member_bytes=40267565

The extract contains 260,380 observation/field/table rows from 12 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 45 regular files and read 21 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

Extraction limitations; raw is retained for further review:

- u-tracing-authority-20261005/guest-tracing/rootfs/field-declaration.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-tracing-authority-20261005/test-field-load-2/0.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-tracing-authority-20261005/guest-raw/rootfs/field-declaration.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [u-tracing-authority-20261005.tar.gz.001.csv](u-tracing-authority-20261005.tar.gz.001.csv), [u-tracing-authority-20261005.tar.gz.002.csv](u-tracing-authority-20261005.tar.gz.002.csv), [u-tracing-authority-20261005.tar.gz.003.csv](u-tracing-authority-20261005.tar.gz.003.csv), [u-tracing-authority-20261005.tar.gz.004.csv](u-tracing-authority-20261005.tar.gz.004.csv), [u-tracing-authority-20261005.tar.gz.005.csv](u-tracing-authority-20261005.tar.gz.005.csv), [u-tracing-authority-20261005.tar.gz.006.csv](u-tracing-authority-20261005.tar.gz.006.csv), [u-tracing-authority-20261005.tar.gz.007.csv](u-tracing-authority-20261005.tar.gz.007.csv), [u-tracing-authority-20261005.tar.gz.008.csv](u-tracing-authority-20261005.tar.gz.008.csv), [u-tracing-authority-20261005.tar.gz.009.csv](u-tracing-authority-20261005.tar.gz.009.csv), [u-tracing-authority-20261005.tar.gz.010.csv](u-tracing-authority-20261005.tar.gz.010.csv), [u-tracing-authority-20261005.tar.gz.011.csv](u-tracing-authority-20261005.tar.gz.011.csv), [u-tracing-authority-20261005.tar.gz.012.csv](u-tracing-authority-20261005.tar.gz.012.csv), [u-tracing-authority-20261005.tar.gz.013.csv](u-tracing-authority-20261005.tar.gz.013.csv), [u-tracing-authority-20261005.tar.gz.014.csv](u-tracing-authority-20261005.tar.gz.014.csv), [u-tracing-authority-20261005.tar.gz.015.csv](u-tracing-authority-20261005.tar.gz.015.csv), [u-tracing-authority-20261005.tar.gz.016.csv](u-tracing-authority-20261005.tar.gz.016.csv), [u-tracing-authority-20261005.tar.gz.017.csv](u-tracing-authority-20261005.tar.gz.017.csv), [u-tracing-authority-20261005.tar.gz.018.csv](u-tracing-authority-20261005.tar.gz.018.csv), [u-tracing-authority-20261005.tar.gz.019.csv](u-tracing-authority-20261005.tar.gz.019.csv), [u-tracing-authority-20261005.tar.gz.020.csv](u-tracing-authority-20261005.tar.gz.020.csv), [u-tracing-authority-20261005.tar.gz.021.csv](u-tracing-authority-20261005.tar.gz.021.csv), [u-tracing-authority-20261005.tar.gz.022.csv](u-tracing-authority-20261005.tar.gz.022.csv), [u-tracing-authority-20261005.tar.gz.023.csv](u-tracing-authority-20261005.tar.gz.023.csv), [u-tracing-authority-20261005.tar.gz.024.csv](u-tracing-authority-20261005.tar.gz.024.csv), [u-tracing-authority-20261005.tar.gz.025.csv](u-tracing-authority-20261005.tar.gz.025.csv), [u-tracing-authority-20261005.tar.gz.026.csv](u-tracing-authority-20261005.tar.gz.026.csv), [u-tracing-authority-20261005.tar.gz.027.csv](u-tracing-authority-20261005.tar.gz.027.csv), [u-tracing-authority-20261005.tar.gz.028.csv](u-tracing-authority-20261005.tar.gz.028.csv), [u-tracing-authority-20261005.tar.gz.029.csv](u-tracing-authority-20261005.tar.gz.029.csv), [u-tracing-authority-20261005.tar.gz.030.csv](u-tracing-authority-20261005.tar.gz.030.csv), [u-tracing-authority-20261005.tar.gz.031.csv](u-tracing-authority-20261005.tar.gz.031.csv), [u-tracing-authority-20261005.tar.gz.032.csv](u-tracing-authority-20261005.tar.gz.032.csv), [u-tracing-authority-20261005.tar.gz.033.csv](u-tracing-authority-20261005.tar.gz.033.csv), [u-tracing-authority-20261005.tar.gz.034.csv](u-tracing-authority-20261005.tar.gz.034.csv), [u-tracing-authority-20261005.tar.gz.035.csv](u-tracing-authority-20261005.tar.gz.035.csv), [u-tracing-authority-20261005.tar.gz.036.csv](u-tracing-authority-20261005.tar.gz.036.csv), [u-tracing-authority-20261005.tar.gz.037.csv](u-tracing-authority-20261005.tar.gz.037.csv), [u-tracing-authority-20261005.tar.gz.038.csv](u-tracing-authority-20261005.tar.gz.038.csv), [u-tracing-authority-20261005.tar.gz.039.csv](u-tracing-authority-20261005.tar.gz.039.csv), [u-tracing-authority-20261005.tar.gz.040.csv](u-tracing-authority-20261005.tar.gz.040.csv), [u-tracing-authority-20261005.tar.gz.041.csv](u-tracing-authority-20261005.tar.gz.041.csv), [u-tracing-authority-20261005.tar.gz.042.csv](u-tracing-authority-20261005.tar.gz.042.csv), [u-tracing-authority-20261005.tar.gz.043.csv](u-tracing-authority-20261005.tar.gz.043.csv).
