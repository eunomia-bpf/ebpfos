# s-busybox-scalar-callees-20261003.tar.gz

Recorded 2026-10-10 from `results/s-busybox-scalar-callees-20261003.tar.gz`. Run date 2026-10-03 (name); lane S; stored allocation 214,368,256 bytes.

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

- `s-busybox-scalar-callees-20261003/control-shared/work/12217/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/s-busybox-scalar-callees-20261003/control-shared/work/12217/abi.bc -o /workspaces/repository/results/s-busybox-scalar-callees-20261003/control-shared/objects/12217.o
- `s-busybox-scalar-callees-20261003/control-shared/work/3551/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/s-busybox-scalar-callees-20261003/control-shared/work/3551/abi.bc -o /workspaces/repository/results/s-busybox-scalar-callees-20261003/control-shared/objects/3551.o
- `s-busybox-scalar-callees-20261003/control-shared/work/6345/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/s-busybox-scalar-callees-20261003/control-shared/work/6345/abi.bc -o /workspaces/repository/results/s-busybox-scalar-callees-20261003/control-shared/objects/6345.o

Observed results (source statements, including failed attempts):

- `s-busybox-scalar-callees-20261003/control-shared/work/12217/codegen.log`: LLVM ERROR: Not supported instr: <MCInst 26>
- `s-busybox-scalar-callees-20261003/control-shared/work/3551/codegen.log`: LLVM ERROR: Not supported instr: <MCInst 26>
- `s-busybox-scalar-callees-20261003/control-shared/guests/0/qemu-exit-code.txt`: 0
- `s-busybox-scalar-callees-20261003/control-shared/work/12217/codegen.log`: 1.	Running pass 'Function Pass Manager' on module '/workspaces/repository/results/s-busybox-scalar-callees-20261003/control-shared/work/12217/abi.bc'.
- `s-busybox-scalar-callees-20261003/host-tests.log`: PASS: constant pointer selects across direct calls, distinct roots and negative offsets; unknown/map conditions and oversized graphs retain the map root; source bodies unchanged
- `s-busybox-scalar-callees-20261003/host-tests.log`: PASS: copied and conditional pointers constructed; source body preserved; nullable inputs and unsupported copy extents retain established contracts
- `s-busybox-scalar-callees-20261003/host-tests.log`: PASS: fitting graphs unchanged; opaque comparison leaves stay unknown when keys run out; accessed children stay typed; real key/stack exhaustion retains fallback; source body preserved

The extract contains 44,766 observation/field/table rows from 102 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 11,366 regular files and read 10,889 selected text members. Images, IR, BTF and objects were not copied. Selected logs up to 2 MB were read in full; the CSV line column identifies their source lines. They preserve key observations rather than large raw logs.

Extraction limitations; raw is retained for further review:

- s-busybox-scalar-callees-20261003/koperation-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review
- s-busybox-scalar-callees-20261003/control-shared/guests/0/guest.log: 4997251 bytes of text not read
- s-busybox-scalar-callees-20261003/candidate-shared/guests/0/guest.log: 5058056 bytes of text not read
- s-busybox-scalar-callees-20261003/full/koperation-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review
- s-busybox-scalar-callees-20261003/full/control-shared/guests/0/guest.log: 4344956 bytes of text not read
- s-busybox-scalar-callees-20261003/full/control-shared/guests/1/guest.log: 4327766 bytes of text not read
- s-busybox-scalar-callees-20261003/full/control-shared/guests/2/guest.log: 2839598 bytes of text not read
- s-busybox-scalar-callees-20261003/full/control-shared/work/14917/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review

14 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [s-busybox-scalar-callees-20261003.tar.gz.001.csv](s-busybox-scalar-callees-20261003.tar.gz.001.csv), [s-busybox-scalar-callees-20261003.tar.gz.002.csv](s-busybox-scalar-callees-20261003.tar.gz.002.csv), [s-busybox-scalar-callees-20261003.tar.gz.003.csv](s-busybox-scalar-callees-20261003.tar.gz.003.csv), [s-busybox-scalar-callees-20261003.tar.gz.004.csv](s-busybox-scalar-callees-20261003.tar.gz.004.csv), [s-busybox-scalar-callees-20261003.tar.gz.005.csv](s-busybox-scalar-callees-20261003.tar.gz.005.csv), [s-busybox-scalar-callees-20261003.tar.gz.006.csv](s-busybox-scalar-callees-20261003.tar.gz.006.csv).
