# s-busybox-scalar-callees-20261003.tar.gz

Recorded 2026-10-10 from `results/s-busybox-scalar-callees-20261003.tar.gz`. Run date 2026-10-03 (name); workstream S; stored allocation 214,368,256 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-m2-busybox-set-rounds.md](../../../docs/history/2026-10-10-m2-busybox-set-rounds.md):

> Raw paired results, frozen sources, recipes, input manifests, objects and
> complete four-vCPU KVM logs are under
> `results/s-busybox-scalar-callees-20261003/full/`; pilot and host logs are in
> its parent directory. The six full guests use 100/100/30 cases per arm.
> Every full guest reached `F_GUEST_END`, reported four CPUs and QEMU exit 0.
> The minimal image subsequently reports unsupported final `ioperm` and an init
> panic; the harness expects a different debug-exit code and returns 1 despite
> the complete census. This is complete loader evidence, not successful guest
> shutdown or execution of the source function bodies.
> The replay recipe is `full/paired-shared.py`, with frozen
> `full/run-driver.py` and root source variants; plugins reuse
> `.build/s-busybox-pointer-fields/`. The existing image and linked IR stay
> outside `results/`; no kernel build directory or image copy was added.
> Completed assembly is compressed and duplicate guest filesystem trees are
> removed after retaining their initramfs archives and logs.

Recorded command/input/tool observations:

- `s-busybox-scalar-callees-20261003/control-shared/guests/0/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 09:31:17 UTC 2026
- `s-busybox-scalar-callees-20261003/control-shared/work/12217/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/s-busybox-scalar-callees-20261003/control-shared/work/12217/abi.bc -o /workspaces/repository/results/s-busybox-scalar-callees-20261003/control-shared/objects/12217.o
- `s-busybox-scalar-callees-20261003/control-shared/work/3551/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/s-busybox-scalar-callees-20261003/control-shared/work/3551/abi.bc -o /workspaces/repository/results/s-busybox-scalar-callees-20261003/control-shared/objects/3551.o

Observed results (source statements, including failed attempts):

- `s-busybox-scalar-callees-20261003/control-shared/guests/0/guest.log`: libbpf: object '747__unit__clos': failed (-22) to create BPF token from '/sys/fs/bpf', skipping optional step...
- `s-busybox-scalar-callees-20261003/control-shared/guests/0/guest.log`: libbpf: Error in probe_ldimm64_full_range_off(): Program unexpectedly failed with message: .
- `s-busybox-scalar-callees-20261003/koperation-ids.tsv`: rows=9
- `s-busybox-scalar-callees-20261003/control-shared/guests/0/qemu-exit-code.txt`: 0
- `s-busybox-scalar-callees-20261003/control-shared/guests/0/guest.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `s-busybox-scalar-callees-20261003/host-tests.log`: PASS: fitting graphs unchanged; opaque comparison leaves stay unknown when keys run out; accessed children stay typed; real key/stack exhaustion retains fallback; source body preserved
- `s-busybox-scalar-callees-20261003.tar.gz:artifact-counts`: regular_files=11366
- `s-busybox-scalar-callees-20261003.tar.gz:artifact-counts`: member_bytes=250172827

The extract contains 53,399 observation/field/table rows from 103 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 11,366 regular files and read 10,890 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [s-busybox-scalar-callees-20261003.tar.gz.001.csv](s-busybox-scalar-callees-20261003.tar.gz.001.csv), [s-busybox-scalar-callees-20261003.tar.gz.002.csv](s-busybox-scalar-callees-20261003.tar.gz.002.csv), [s-busybox-scalar-callees-20261003.tar.gz.003.csv](s-busybox-scalar-callees-20261003.tar.gz.003.csv), [s-busybox-scalar-callees-20261003.tar.gz.004.csv](s-busybox-scalar-callees-20261003.tar.gz.004.csv), [s-busybox-scalar-callees-20261003.tar.gz.005.csv](s-busybox-scalar-callees-20261003.tar.gz.005.csv), [s-busybox-scalar-callees-20261003.tar.gz.006.csv](s-busybox-scalar-callees-20261003.tar.gz.006.csv), [s-busybox-scalar-callees-20261003.tar.gz.007.csv](s-busybox-scalar-callees-20261003.tar.gz.007.csv).
