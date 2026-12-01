# s-busybox-pointer-graph-context-20261003.tar.gz

Recorded 2026-10-10 from `results/s-busybox-pointer-graph-context-20261003.tar.gz`. Run date 2026-10-03 (name); workstream S; stored allocation 248,987,648 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-m2-busybox-set-rounds.md](../../../docs/history/2026-10-10-m2-busybox-set-rounds.md):

> The 269 preflight-cleared roots are regenerated once; identical unit IR
> feeds both arms. The 724 unchanged unmapped-form stops are reused.
> The previous S reference emitted 221 objects. This extraction emits 220
> in both arms: `_raw_read_lock` now stops at unlowered inline assembly in
> `queued_spin_lock_slowpath`; previously it emitted an object but failed
> external BTF resolution. This shared extraction/optimization difference is
> not attributed to the graph rule. Its raw compiler failure is retained.
> All 220 emitted objects in each arm are loaded afresh in six real four-vCPU
> KVM guests (`-enable-kvm -cpu host -smp 4`). Each guest records four CPUs,
> `F_GUEST_END`, QEMU exit 0 and the matching image hash. The minimal guest's
> unsupported final `ioperm` causes an init panic after the census ends; the
> shared runner expects debug-exit status 1 and returns 1. Admission claims
> come from the completed loader cases, not from shutdown or compiled-body
> execution. Timeouts are not admissions.
>
> Raw final evidence: `results/s-busybox-pointer-graph-context-20261003/`:
>
> - `control-shared/coverage.tsv`, `candidate-shared/coverage.tsv`,
>   `paired-counts.json` and `newly-admitted.tsv` record the final census.
> - `*/guests/*/guest.log`, `kernel-image.sha256`, `qemu-exit-code.txt` and
>   `initramfs.cpio.gz` retain actual load results and guest inputs. The saved
>   driver uses the committed case-ID attribution fix.
> - `paired-shared.py`, `run-driver.py`, `root-candidate.cpp` and
>   `koperation-ids.tsv` retain the replay recipe. Replay with
>   `python3 results/s-busybox-pointer-graph-context-20261003/paire [context excerpt ends]

Recorded command/input/tool observations:

- `s-busybox-pointer-graph-context-20261003/candidate-pilot/guests/0/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 09:31:17 UTC 2026
- `s-busybox-pointer-graph-context-20261003/candidate-pilot/work/11723/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/s-busybox-pointer-graph-context-20261003/candidate-shared/work/11723/abi.bc -o /workspaces/repository/results/s-busybox-pointer-graph-context-20261003/candidate-shared/objects/11723.o
- `s-busybox-pointer-graph-context-20261003/candidate-pilot/work/12217/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/s-busybox-pointer-graph-context-20261003/candidate-shared/work/12217/abi.bc -o /workspaces/repository/results/s-busybox-pointer-graph-context-20261003/candidate-shared/objects/12217.o

Observed results (source statements, including failed attempts):

- `s-busybox-pointer-graph-context-20261003/candidate-pilot/coverage.tsv`: counts.first_failure.=2
- `s-busybox-pointer-graph-context-20261003/candidate-pilot/coverage.tsv`: counts.first_failure.verifier_pointer_type=1
- `s-busybox-pointer-graph-context-20261003/candidate-pilot/coverage.tsv`: rows=3
- `s-busybox-pointer-graph-context-20261003/pilot.log`: DONE candidate-shared compiled= 3 verified= 2
- `s-busybox-pointer-graph-context-20261003.tar.gz:artifact-counts`: regular_files=8207
- `s-busybox-pointer-graph-context-20261003.tar.gz:artifact-counts`: member_bytes=273191710

The extract contains 49,049 observation/field/table rows from 118 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 8,207 regular files and read 7,702 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [s-busybox-pointer-graph-context-20261003.tar.gz.001.csv](s-busybox-pointer-graph-context-20261003.tar.gz.001.csv), [s-busybox-pointer-graph-context-20261003.tar.gz.002.csv](s-busybox-pointer-graph-context-20261003.tar.gz.002.csv), [s-busybox-pointer-graph-context-20261003.tar.gz.003.csv](s-busybox-pointer-graph-context-20261003.tar.gz.003.csv), [s-busybox-pointer-graph-context-20261003.tar.gz.004.csv](s-busybox-pointer-graph-context-20261003.tar.gz.004.csv), [s-busybox-pointer-graph-context-20261003.tar.gz.005.csv](s-busybox-pointer-graph-context-20261003.tar.gz.005.csv), [s-busybox-pointer-graph-context-20261003.tar.gz.006.csv](s-busybox-pointer-graph-context-20261003.tar.gz.006.csv), [s-busybox-pointer-graph-context-20261003.tar.gz.007.csv](s-busybox-pointer-graph-context-20261003.tar.gz.007.csv).
