# p-fatal-bug-20261002.tar.gz

Header audit, 2026-10-10: 5 table(s) have a data record where the original reader assumed a header. Their counts in the primary CSV are corrected to include that record; `first_data_record` preserves its cells. `later_rows_with_inferred_keys` retains the earlier positional interpretation and must not be read as named source columns. Duplicate inferred keys can have lost later cells; this is an extraction limit, not a source verdict. The raw archive is retained for a complete reread. See [p-fatal-bug-20261002.tar.gz.header-audit.csv](p-fatal-bug-20261002.tar.gz.header-audit.csv) and [the lesson](../../lessons/headerless-result-tables.md).

Recorded 2026-10-10 from `results/p-fatal-bug-20261002.tar.gz`. Run date 2026-10-02 (name); lane P; stored allocation 190,750,720 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/p-planner/fatal-bug/STATUS.md](../../../experiments/p-planner/fatal-bug/STATUS.md):

> - Works: the exact terminal `ud2` inline-assembly form maps to a generic L1 `BUG()` effect kfunc, with `KF_NORETURN` and BTF `.ksyms`. The P pass also lowers generic `llvm.umul.with.overflow.i64` into 32-bit partial products, avoiding unsupported `__multi3`. A 100,000-pair arithmetic oracle passed.
> - Raw evidence: `results/p-fatal-bug-20261002/` (ignored): same-image trace, control and candidate `coverage.tsv`, guest verifier logs, tables and generated BPF objects. The four-vCPU KVM BusyBox trace has 1,020 exact IR joins and zero drops or overruns.
> - Image SHA-256: `682f6f80fcce78e68ec633a0e898e3e94adb200de5651931b1153d886861f682`; matching IR: `/tmp/p-fatal-lto-20261002/lto-vmlinux.o.0.4.opt.bc`. Clang/LLVM 18.1.3. Both arms used this image, IR, selected functions and BTF IDs; their lowering tables differ only at fatal form 693. The control P pass is revision `8356d63d`; the candidate P pass adds fatal and overflow lowering.
> - Control: **113/1,020 BPF compiled; 16/1,020 stock-verifier admitted**. Candidate: **114/1,020 compiled; 16/1,020 admitted**. Only `__enqueue_entity` changed, from preflight stop to BPF object. Its synthetic entry passes null struct pointers, so the stock verifier rejects the first dereference (`R1 invalid mem access 'scalar'`). The guest resolved and attempted to load the object; it did not execute the fatal effect. Arena isolation is not verification.
> - Next: prioritize the pipe-write functions in `experiments/m2-busybox-set/slice.md`; choose a generic KOperation or compiler rule that clears a closure blocker, then rerun the matching-image set and composed oracle when typed arguments and routing exist.

Recorded command/input/tool observations:

- `p-fatal-bug-20261002/focus/work/4487/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/p-fatal-bug-20261002/focus/work/4487/callbacks.bc -o /workspaces/repository/results/p-fatal-bug-20261002/focus/objects/4487.o
- `p-fatal-bug-20261002/candidate/guests/0/guest.log`: Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #4 SMP PREEMPT Fri Oct  2 22:13:13 UTC 2026
- `p-fatal-bug-20261002/candidate/guests/1/guest.log`: Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #4 SMP PREEMPT Fri Oct  2 22:13:13 UTC 2026
- `p-fatal-bug-20261002/control/guests/0/guest.log`: Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #4 SMP PREEMPT Fri Oct  2 22:13:13 UTC 2026
- `p-fatal-bug-20261002/control/guests/1/guest.log`: Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #4 SMP PREEMPT Fri Oct  2 22:13:13 UTC 2026

Observed results (source statements, including failed attempts):

- `p-fatal-bug-20261002/frontier.md`: Raw per-function and exact-form rows: `results/p-fatal-bug-20261002/frontier`.
- `p-fatal-bug-20261002/candidate-frontier/executed-frontier.tsv`: counts.baseline_failure.=1020
- `p-fatal-bug-20261002/candidate-frontier.md`: Raw per-function and exact-form rows: `results/p-fatal-bug-20261002/candidate-frontier`.
- `p-fatal-bug-20261002/trace/report.md`: Raw console, per-CPU stats and per-function join: `results/p-fatal-bug-20261002/trace`. Compiler and guest logs: `results/p-fatal-bug-20261002/inventory`.
- `p-fatal-bug-20261002/inventory/functions.tsv`: numeric.internal_calls.count=20784
- `p-fatal-bug-20261002/inventory/functions.tsv`: numeric.donor_calls.count=20784
- `p-fatal-bug-20261002/inventory/functions.tsv`: numeric.indirect_calls.count=20784
- `p-fatal-bug-20261002/candidate-frontier/forms.tsv`: counts.status.typed_pointer_proof_needed=43
- `p-fatal-bug-20261002/candidate-frontier/forms.tsv`: counts.status.not_inline_asm=2
- `p-fatal-bug-20261002/control/coverage.tsv`: counts.first_failure.verifier_pointer_type=9
- `p-fatal-bug-20261002/control/coverage.tsv`: counts.first_failure.bpf_call_abi=2
- `p-fatal-bug-20261002/control/coverage.tsv`: counts.first_failure.builtin_memcpy=1
- `p-fatal-bug-20261002/control/coverage.tsv`: numeric.internal_calls.count=1020
- `p-fatal-bug-20261002/control/coverage.tsv`: numeric.donor_calls.count=1020
- `p-fatal-bug-20261002/control/coverage.tsv`: numeric.indirect_calls.count=1020

The extract contains 154,000 observation/field/table rows from 39 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 670 regular files and read 108 selected text members. Images, IR, BTF and objects were not copied. Selected logs up to 2 MB were read in full; the CSV line column identifies their source lines. They preserve key observations rather than large raw logs.

Extraction limitations; raw is retained for further review:

- p-fatal-bug-20261002/trace/trace.txt: 13860173 bytes of text not read

CSV extracts: [p-fatal-bug-20261002.tar.gz.001.csv](p-fatal-bug-20261002.tar.gz.001.csv), [p-fatal-bug-20261002.tar.gz.002.csv](p-fatal-bug-20261002.tar.gz.002.csv), [p-fatal-bug-20261002.tar.gz.003.csv](p-fatal-bug-20261002.tar.gz.003.csv), [p-fatal-bug-20261002.tar.gz.004.csv](p-fatal-bug-20261002.tar.gz.004.csv), [p-fatal-bug-20261002.tar.gz.005.csv](p-fatal-bug-20261002.tar.gz.005.csv), [p-fatal-bug-20261002.tar.gz.006.csv](p-fatal-bug-20261002.tar.gz.006.csv), [p-fatal-bug-20261002.tar.gz.007.csv](p-fatal-bug-20261002.tar.gz.007.csv), [p-fatal-bug-20261002.tar.gz.008.csv](p-fatal-bug-20261002.tar.gz.008.csv), [p-fatal-bug-20261002.tar.gz.009.csv](p-fatal-bug-20261002.tar.gz.009.csv), [p-fatal-bug-20261002.tar.gz.010.csv](p-fatal-bug-20261002.tar.gz.010.csv), [p-fatal-bug-20261002.tar.gz.011.csv](p-fatal-bug-20261002.tar.gz.011.csv), [p-fatal-bug-20261002.tar.gz.012.csv](p-fatal-bug-20261002.tar.gz.012.csv), [p-fatal-bug-20261002.tar.gz.013.csv](p-fatal-bug-20261002.tar.gz.013.csv), [p-fatal-bug-20261002.tar.gz.014.csv](p-fatal-bug-20261002.tar.gz.014.csv), [p-fatal-bug-20261002.tar.gz.015.csv](p-fatal-bug-20261002.tar.gz.015.csv), [p-fatal-bug-20261002.tar.gz.016.csv](p-fatal-bug-20261002.tar.gz.016.csv), [p-fatal-bug-20261002.tar.gz.017.csv](p-fatal-bug-20261002.tar.gz.017.csv).
