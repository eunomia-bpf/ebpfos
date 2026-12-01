# m2-whole-kernel-20261001

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/m2-whole-kernel-20261001`. Run date 2026-10-01 (name); workstream M2; stored allocation 0 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/m2-busybox-two-pipeline-recipes.md](../../../docs/history/m2-busybox-two-pipeline-recipes.md):

> ```sh
> mkdir -p /tmp/busybox-kernel-src
> git -C kernel archive 72237ebe70b95811fec4451d6a0c3fa141b6841c |
>   tar -x -C /tmp/busybox-kernel-src
> KERNEL_OUT=/tmp/busybox-trace-build \
>   EXTRA_CONFIG="$PWD/experiments/m2-busybox-set/trace.config" \
>   ./scripts/build-busybox-kernel.sh /tmp/busybox-kernel-src 4
> ./experiments/m2-busybox-set/run.sh \
>   /tmp/busybox-trace-build/arch/x86/boot/bzImage \
>   results/m2-busybox-set-20261001
> python3 experiments/m2-busybox-set/analyze.py \
>   --raw results/m2-busybox-set-20261001 \
>   --vmlinux /tmp/busybox-trace-build/vmlinux \
>   --baseline results/m2-whole-kernel-20261001/vmlinux/coverage.tsv \
>   --trace-kernel-revision 72237ebe70b95811fec4451d6a0c3fa141b6841c \
>   --report experiments/m2-busybox-set/joined.md
> ```

From [docs/history/retired-archive/experiments/p-planner/global-strict-preflight/summary.md](../../../docs/history/retired-archive/experiments/p-planner/global-strict-preflight/summary.md):

> Reproduce with `tools/componentizer/plan/global_preflight.py` using
> `results/m2-whole-kernel-20261001/` as `--census`,
> `archive/experiments/p-planner/x86-asm-table-round7.tsv` as `--legacy-table`, and
> `archive/experiments/p-planner/koperations-round-8/lowering-table.tsv` as
> `--strict-table`, and `d8cb0b8` as `--classifier-revision` to preserve
> the semantic labels recorded here. The driver reads the canonical units
> listed in `modules.tsv`; this avoids counting concurrent probe directories
> as modules. Full per-function raw results are under
> `results/p-kop-20261001/global-strict-preflight/`; the reusable report's
> raw outputs are under `global-strict-preflight-v2/`.

Recorded command/input/tool observations:

- Link target: `/tmp/ebpfos-m2-lto-20261001/census` (target bytes were not followed).

No admission or execution outcome was recoverable from the selected retained text. The extract records the available input/storage facts; it cannot support a successful experiment claim.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 0 regular files and read 1 selected text members. Images, IR, BTF and objects were not copied. Log extracts use bounded head/tail previews; the CSV coordinates refer to those previews. They preserve key observations rather than large raw logs.

Extraction limitations (current raw availability is recorded in the inventory):

- No regular raw files available in this entry; link targets were not followed.

CSV extracts: [m2-whole-kernel-20261001.key-001.csv](m2-whole-kernel-20261001.key-001.csv).
