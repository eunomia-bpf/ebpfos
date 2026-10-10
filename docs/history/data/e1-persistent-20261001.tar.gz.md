# e1-persistent-20261001.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/e1-persistent-20261001.tar.gz`. Run date 2026-10-01 (name); lane E1; stored allocation 929,792 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/retired-takeover/experiments/e1-carrier/README.md](../../../docs/history/toolchain-before-end-state/retired-takeover/experiments/e1-carrier/README.md):

> The next E1 entry, `entry_component.c`, combines the extracted Linux
> `anon_pipe_read` and `anon_pipe_write` bodies. It initializes a ring once
> for one object handle, keeps the pipe root at the arena's fixed first page,
> and allocates per-call wrappers inside that arena. This is a
> single-handle feasibility prototype, not a general componentizer output;
> poll, release, object migration and Linux pipe construction remain outside
> it. Clang 18.1.3 compiled the combined object
> (`results/e1-persistent-20261001/component.o`).

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

No admission or execution outcome was recoverable from the selected retained text. The extract records the available input/storage facts; it cannot support a successful experiment claim.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 7 regular files and read 4 selected text members. Images, IR, BTF and objects were not copied. Log extracts use bounded head/tail previews; the CSV coordinates refer to those previews. They preserve key observations rather than large raw logs.

CSV extracts: [e1-persistent-20261001.tar.gz.key-001.csv](e1-persistent-20261001.tar.gz.key-001.csv).
