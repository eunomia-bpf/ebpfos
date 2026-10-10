# u-effect-tags-20261005.tar.gz

Recorded 2026-10-10 from `results/u-effect-tags-20261005.tar.gz`. Run date 2026-10-05 (name); lane U; stored allocation 4,096 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/u-imports/EFFECT-TAGS.md](../../../experiments/u-imports/EFFECT-TAGS.md):

> Clang 18.1.3 and the retained pahole 1.31 encoded a small fixture using the
> actual header. libbpf decoded three FUNC declaration tags:
> `context_acquire:lock`, `context_release:lock`, and
> `context_try_acquire:1:lock`; the GCC fixture also compiled with `-Werror`.
> Raw fixture, object, tags and tool identities are in
> `results/u-effect-tags-20261005.tar.gz`. This is a host BTF check, not a
> guest execution or a new callable kfunc.

Recorded command/input/tool observations:

- `u-effect-tags-20261005/versions.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)

No admission or execution outcome was recoverable from the selected retained text. The extract records the available input/storage facts; it cannot support a successful experiment claim.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 4 regular files and read 2 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [u-effect-tags-20261005.tar.gz.001.csv](u-effect-tags-20261005.tar.gz.001.csv).
