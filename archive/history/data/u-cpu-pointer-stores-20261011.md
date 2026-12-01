# u-cpu-pointer-stores-20261011

Recorded 2026-10-10 from `results/u-cpu-pointer-stores-20261011`. Run date 2026-10-11 (name); workstream U. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/u-imports/cpu-pointer-stores-20261011.md](../../archive/experiments/u-imports/cpu-pointer-stores-20261011.md):

> Raw `results/u-cpu-pointer-stores-20261011/` retains compressed source,
> commands, compiler logs and complete guests. The first harness reads across
> BTF fields and rejects; exact-width reads correct it. A shared map then
> rejects exclusive ownership, and userspace updates after successful load are
> also refused. Each program now owns its own map and generates test inputs
> inside that program. Native GS setup initially requests a negative delta;
> a static template plus stack-backed private storage supplies a valid base.
> All four failed attempts remain. The 2,102-row CSV
> extracts final controls, effects, source fields and identities. WK alone
> measures full-image admission.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `u-cpu-pointer-stores-20261011/orchestration/control-fourth.log.gz`: if out.get('rc',b'').strip()!=b'0':raise RuntimeError(label+' failed')
- `u-cpu-pointer-stores-20261011/orchestration/control-fourth.log.gz`: RuntimeError: native failed
- `u-cpu-pointer-stores-20261011/lower.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/.build/u-cpu-pointer-stores/products/kop-bindings.so", "-load-pass-plugin=/workspaces/repository/.build/u-cpu-pointer-stores/products/assembly.so", "-passes=ebpfos-koperation-bindings,p-x86-lower,verify", "/workspaces/repository/.build/u-cpu-pointer-stores/control/source.bc", "-o", "/workspaces/repository/.build/u-cpu-pointer-stores/control/lower.bc"], "rc": 0}
- `u-cpu-pointer-stores-20261011/bpf/control.log.gz`: CONTROL static admitted=0 errno=13
- `u-cpu-pointer-stores-20261011/bpf/control.log.gz`: CONTROL trusted admitted=0 errno=13
- `u-cpu-pointer-stores-20261011/artifacts/host-pointer-facts/summary.json.gz`: [15].passed=true
- `u-cpu-pointer-stores-20261011/artifacts/host-pointer-facts/summary.json.gz`: [16].passed=true
- `u-cpu-pointer-stores-20261011/artifacts/host-pointer-facts/summary.json.gz`: [17].passed=true

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 360 regular files and read 129 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- u-cpu-pointer-stores-20261011/artifacts/host-pointer-facts/nullability.tsv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [u-cpu-pointer-stores-20261011.001.csv](u-cpu-pointer-stores-20261011.001.csv).
