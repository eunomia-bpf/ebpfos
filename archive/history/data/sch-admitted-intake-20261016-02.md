# sch-admitted-intake-20261016-02

Recorded 2026-10-10 from `results/sch-admitted-intake-20261016-02`. Run date 2026-10-16 (name); workstream SCH. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/sch-file-link/admitted-intake-20261016/analysis.md](../../archive/experiments/sch-file-link/admitted-intake-20261016/analysis.md):

> Raw evidence is `results/sch-admitted-intake-20261016-02/`: actual commands,
> both source manifests, preparation/import logs, controls and
> `kvm-{initial,final}/{compiled,failure}` verifier/link/rollback receipts.
> Execution uses the unchanged
> `results/sch-native-link-20261016-01/execution-image/`: Linux7.1.8 build6,
> LLVM18.1.3, BPFv4,7369 original registered IDs; vmlinux SHA256
> `20746965c34b94bdb942648ed127f23402a1fdb207b14ba43b256196015b48ae`.
> The historical2048 subprogram cap remains distinct from pristine stock256;
> no kernel, budget, verifier semantic, registration or whole-image change is
> made. This is a61-original source scope with at most293 entry offers, retaining
> the278-entry regression set. Individual function hits, Linux state/return
> differentials and per-call costs are unmeasured. There are zero new timing
> samples. The separate native oracle remains the preceding retained native run.

Recorded command/input/tool observations:

- `sch-admitted-intake-20261016-02/kvm-final/failure/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026
- `sch-admitted-intake-20261016-02/kvm-final/compiled/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026
- `sch-admitted-intake-20261016-02/refreshed-providers/3741/native-boundary.log.gz`: 0.	Program arguments: opt-18 -load-pass-plugin=/workspaces/repository/.build/sch-admitted-intake-20261016-02/types.so -passes=ebpfos-native-set,globaldce,verify /workspaces/repository/.build/sch-admitted-intake-20261016-02/refreshed-providers/3741/image.bc -o /workspaces/repository/.build/sch-admitted-intake-20261016-02/refreshed-providers/3741/unit.bc

Observed results (source statements, including failed attempts):

- `sch-admitted-intake-20261016-02/collector-initial-failure.json.gz`: error=SyntaxError: expected else after if expression
- `sch-admitted-intake-20261016-02/selected.json.gz`: [0].failed_subprogram=dl_cpuset_cpumask_can_shrink
- `sch-admitted-intake-20261016-02/current-functions.json.gz`: [0].status=emitted
- `sch-admitted-intake-20261016-02/current-functions.json.gz`: [0].site.status=prepared
- `sch-admitted-intake-20261016-02/old/3923/component/register-entries-0.log.gz`: {"argv": ["/workspaces/repository/.build/sch-admitted-intake-20261016-02/tools/register-entry", "/workspaces/repository/.build/sch-admitted-intake-20261016-02/old/3923/component/component-0.bc", "/workspaces/repository/results/sch-native-link-20261016-01/execution-image/vmlinux", "/workspaces/repository/.build/sch-admitted-intake-20261016-02/old/3923/component/register-members-0", "/workspaces/repository/.build/sch-admitted-intake-20261016-02/old/3923/component/register-library-0.bc", "/workspaces/repository/.build/sch-admitted-intake-20261016-02/old/3923/component/register-report-0.json"], "rc": 0}
- `sch-admitted-intake-20261016-02/old/3923/component/provider-imports-0-0.log.gz`: {"argv": ["/workspaces/repository/.build/sch-admitted-intake-20261016-02/tools/compiled-imports", "--replace-native", "/workspaces/repository/.build/sch-admitted-intake-20261016-02/old/3923/component/c-library-0.bc", "/workspaces/repository/.build/sch-admitted-intake-20261016-02/old/3923/component/provider-imports-0-0.bc", "/workspaces/repository/results/sch-body-providers-20261016-01/provider-artifacts/__update_load_avg_cfs_rq/component-final.bc"], "rc": 0}
- `sch-admitted-intake-20261016-02/packet-controls/summary.json`: unchecked_join_semantics_failed=true

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 10,520 regular files and read 5,511 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- sch-admitted-intake-20261016-02/kvm-final/failure/fd-limits.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- sch-admitted-intake-20261016-02/kvm-final/failure/progress.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- sch-admitted-intake-20261016-02/kvm-final/failure/journal.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- sch-admitted-intake-20261016-02/kvm-final/compiled/fd-limits.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- sch-admitted-intake-20261016-02/kvm-final/compiled/progress.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- sch-admitted-intake-20261016-02/kvm-final/compiled/journal.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- sch-admitted-intake-20261016-02/kvm-initial/failure/fd-limits.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- sch-admitted-intake-20261016-02/kvm-initial/failure/progress.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

12 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [sch-admitted-intake-20261016-02.001.csv](sch-admitted-intake-20261016-02.001.csv), [sch-admitted-intake-20261016-02.002.csv](sch-admitted-intake-20261016-02.002.csv), [sch-admitted-intake-20261016-02.003.csv](sch-admitted-intake-20261016-02.003.csv), [sch-admitted-intake-20261016-02.004.csv](sch-admitted-intake-20261016-02.004.csv), [sch-admitted-intake-20261016-02.005.csv](sch-admitted-intake-20261016-02.005.csv), [sch-admitted-intake-20261016-02.006.csv](sch-admitted-intake-20261016-02.006.csv), [sch-admitted-intake-20261016-02.007.csv](sch-admitted-intake-20261016-02.007.csv), [sch-admitted-intake-20261016-02.008.csv](sch-admitted-intake-20261016-02.008.csv), [sch-admitted-intake-20261016-02.009.csv](sch-admitted-intake-20261016-02.009.csv), [sch-admitted-intake-20261016-02.010.csv](sch-admitted-intake-20261016-02.010.csv), [sch-admitted-intake-20261016-02.011.csv](sch-admitted-intake-20261016-02.011.csv), [sch-admitted-intake-20261016-02.012.csv](sch-admitted-intake-20261016-02.012.csv), [sch-admitted-intake-20261016-02.013.csv](sch-admitted-intake-20261016-02.013.csv), [sch-admitted-intake-20261016-02.014.csv](sch-admitted-intake-20261016-02.014.csv), [sch-admitted-intake-20261016-02.015.csv](sch-admitted-intake-20261016-02.015.csv), [sch-admitted-intake-20261016-02.016.csv](sch-admitted-intake-20261016-02.016.csv), [sch-admitted-intake-20261016-02.017.csv](sch-admitted-intake-20261016-02.017.csv).
