# m2-busybox-constant-callbacks-20261002.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Header audit, 2026-10-10: 3 table(s) have a data record where the original reader assumed a header. Their counts in the primary CSV are corrected to include that record; `first_data_record` preserves its cells. `later_rows_with_inferred_keys` retains the earlier positional interpretation and must not be read as named source columns. Duplicate inferred keys can have lost later cells; this is an extraction limit, not a source verdict. The raw archive was already removed before this defect was found; no fresh reread is claimed. See [m2-busybox-constant-callbacks-20261002.tar.gz.header-audit.csv](m2-busybox-constant-callbacks-20261002.tar.gz.header-audit.csv) and [the lesson](../../lessons/headerless-result-tables.md).

Recorded 2026-10-10 from `results/m2-busybox-constant-callbacks-20261002.tar.gz`. Run date 2026-10-02 (name); workstream M2; stored allocation 209,186,816 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-m2-busybox-set-rounds.md](../../../docs/history/2026-10-10-m2-busybox-set-rounds.md):

> The maintainer's 14-admission count corresponds to the earlier
> `results/m2-busybox-constant-callbacks-20261002/full/coverage.tsv` run. The
> latest complete matching-image run has **122/1,021 BPF objects and 17/1,021
> stock-verifier admissions**. Those objects are standalone `syscall` load
> probes: e.g. `rw_verify_area` has a `syscall` section named `f_probe_entry`,
> while its copied source body is a BPF subprogram. The F loader opens each
> object, loads it, reports admission, then closes it. It neither attaches the
> program nor redirects the native kernel function. The existing L1 file-ops
> route changes registered operations, not direct calls such as
> `vfs_write → rw_verify_area`. Therefore no admitted source function was
> executed in compiled form by the BusyBox run; **observed compiled-call share
> is 0%**, and a replacement-versus-native output comparison has not occurred.
> The native KVM command output matched the baseline, but that is not a
> composed-replacement result.

From [experiments/m2-busybox-set/constant-callbacks.md](../../../experiments/m2-busybox-set/constant-callbacks.md):

> On the matching BusyBox image (SHA-256
> `9870e391b582e2a6ba4a70cee0811765c89538a20da444fb248817737dae056d`),
> `__dequeue_entity` passed `min_vruntime_cb_rotate` to its copied
> `__rb_erase_color` helper. The previous unit omitted the callback body and
> LLVM 18 emitted five unsupported indirect `callx` instructions. With the
> callback copied, `opt -passes=internalize,ipsccp<func-spec>,verify` made all
> five calls direct. LLVM assembly plus `llvm-mc` emitted a BPF ELF with no
> undefined symbols and no `callx`. The stock verifier in a real four-vCPU KVM
> guest rejected that ELF on a separate `R1 invalid mem access 'scalar'` from
> the synthetic null entry arguments. This selected root moved **0/1 to 1/1
> BPF compiled**, and **0/1 to 0/1 verifier admitted**. Raw object and guest
> log: `results/m2-busybox-constant-callbacks-20261002/`; temporary compiler IR
> was removed after inspection.

Recorded command/input/tool observations:

- `m2-busybox-constant-callbacks-20261002/guests/0/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Fri Oct  2 19:40:21 UTC 2026
- `m2-busybox-constant-callbacks-20261002/full/guests/0/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Fri Oct  2 19:40:21 UTC 2026
- `m2-busybox-constant-callbacks-20261002/full/guests/1/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Fri Oct  2 19:40:21 UTC 2026
- `m2-busybox-constant-callbacks-20261002/full-final/guests/0/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Fri Oct  2 19:40:21 UTC 2026
- `m2-busybox-constant-callbacks-20261002/full-final/guests/1/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Fri Oct  2 19:40:21 UTC 2026
- `m2-busybox-constant-callbacks-20261002/cohort-fixed/guests/0/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Fri Oct  2 19:40:21 UTC 2026

Observed results (source statements, including failed attempts):

- `m2-busybox-constant-callbacks-20261002/guests/0/guest.log`: PROGRAM f_probe_entry FAIL fd=-2
- `m2-busybox-constant-callbacks-20261002/full/guests/0/guest.log`: PROGRAM f_probe_entry FAIL fd=-2
- `m2-busybox-constant-callbacks-20261002/full/guests/1/guest.log`: ry FAIL fd=-2
- `m2-busybox-constant-callbacks-20261002/full/coverage.tsv`: counts.first_failure.unmapped_x86_operation=894
- `m2-busybox-constant-callbacks-20261002/guests/0/qemu-exit-code.txt`: 0
- `m2-busybox-constant-callbacks-20261002/guests/0/guest.log`: Command line: console=ttyS0 init=/init panic=-1
- `m2-busybox-constant-callbacks-20261002/guests/0/guest.log`: Kernel command line: console=ttyS0 init=/init panic=-1
- `m2-busybox-constant-callbacks-20261002/guests/0/guest.log`: processed 5 insns (limit 1000000) max_states_per_insn 0 total_states 0 peak_states 0 mark_read 0
- `m2-busybox-constant-callbacks-20261002/guests/0/guest.log`: LOAD_RESULT -13
- `m2-busybox-constant-callbacks-20261002/cohort-fixed/coverage.tsv`: small_rows[14].first_failure=verifier_func_info
- `m2-busybox-constant-callbacks-20261002/cohort-fixed/coverage.tsv`: small_rows[15].first_failure=unmapped_inline_asm
- `m2-busybox-constant-callbacks-20261002/cohort-fixed/coverage.tsv`: small_rows[16].first_failure=unmapped_inline_asm
- `m2-busybox-constant-callbacks-20261002/cohort-fixed/coverage.tsv`: small_rows[17].first_failure=
- `m2-busybox-constant-callbacks-20261002/cohort-fixed/coverage.tsv`: small_rows[18].first_failure=
- `m2-busybox-constant-callbacks-20261002/cohort-fixed/coverage.tsv`: small_rows[19].first_failure=unmapped_inline_asm

The extract contains 3,093 observation/field/table rows from 27 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 701 regular files and read 88 selected text members. Images, IR, BTF and objects were not copied. Log extracts use bounded head/tail previews; the CSV coordinates refer to those previews. They preserve key observations rather than large raw logs.

CSV extracts: [m2-busybox-constant-callbacks-20261002.tar.gz.key-001.csv](m2-busybox-constant-callbacks-20261002.tar.gz.key-001.csv).
