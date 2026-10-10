# u-register-audit-20261004.tar.gz

Recorded 2026-10-10 from `results/u-register-audit-20261004.tar.gz`. Run date 2026-10-04 (name); lane U; stored allocation 8,765,440 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/u-imports/CUT-BOUNDS.md](../../../experiments/u-imports/CUT-BOUNDS.md):

> All 18 guest batches exited 0 with complete case markers. The only two
> changed first diagnostic strings were console interleavings; their failure
> classes did not change. The admitted objects retain 1,077 static native
> call sites. There is **0 compiled / 0 admitted / 0 composed** movement in
> this step; the latest separate composed route remains 23 substituted / 20
> exercised, and runtime `D_L` was not rerun. The non-LTO diagnostic builds
> under the same raw directory are excluded because their BTF IDs differ from
> the pinned objects. Raw generation reports, build logs, decision tables and
> KVM logs: `results/u-register-audit-20261004/`.

Recorded command/input/tool observations:

- `u-register-audit-20261004/candidate-guest/guest-6/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #2 SMP PREEMPT Sun Oct  4 14:09:09 UTC 2026
- `u-register-audit-20261004/candidate-guest/guest-5/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #2 SMP PREEMPT Sun Oct  4 14:09:09 UTC 2026
- `u-register-audit-20261004/candidate-guest/guest-3/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #2 SMP PREEMPT Sun Oct  4 14:09:09 UTC 2026

Observed results (source statements, including failed attempts):

- `u-register-audit-20261004/candidate-guest/guest-6/guest.log`: libbpf: failed to find BTF for extern '__SCT__tp_func_contention_begin': -2
- `u-register-audit-20261004/candidate-guest/guest-6/guest.log`: OPEN_FAIL -2
- `u-register-audit-20261004/candidate-guest/guest-6/qemu-exit-code.txt`: 0
- `u-register-audit-20261004/candidate-guest/guest-6/guest.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `u-register-audit-20261004/candidate-guest/guest-6/guest.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `u-register-audit-20261004/lto-control-guest/guest-2/guest.log`: Kernel panic - not syncing: Attempted to kill init! exitcode=0x00000100
- `u-register-audit-20261004.tar.gz:artifact-counts`: regular_files=282
- `u-register-audit-20261004.tar.gz:artifact-counts`: member_bytes=51296407

The extract contains 63,225 observation/field/table rows from 50 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 282 regular files and read 235 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

Extraction limitations; raw is retained for further review:

- u-register-audit-20261004/lto-control-kop-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-register-audit-20261004/lto-candidate-kop-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [u-register-audit-20261004.tar.gz.001.csv](u-register-audit-20261004.tar.gz.001.csv), [u-register-audit-20261004.tar.gz.002.csv](u-register-audit-20261004.tar.gz.002.csv), [u-register-audit-20261004.tar.gz.003.csv](u-register-audit-20261004.tar.gz.003.csv), [u-register-audit-20261004.tar.gz.004.csv](u-register-audit-20261004.tar.gz.004.csv), [u-register-audit-20261004.tar.gz.005.csv](u-register-audit-20261004.tar.gz.005.csv), [u-register-audit-20261004.tar.gz.006.csv](u-register-audit-20261004.tar.gz.006.csv), [u-register-audit-20261004.tar.gz.007.csv](u-register-audit-20261004.tar.gz.007.csv).
