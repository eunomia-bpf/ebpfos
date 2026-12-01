# Reused output directories retained an obsolete optional report

A runner using an existing output directory can leave a previous optional file behind when the new invocation has no corresponding input. [Observed reuse and repair](https://github.com/eunomia-bpf/ebpfos/commit/219f5f477ecd7a2adf99bb433186a9bc7699ca89).

## What happened

At 09:08 UTC on October 5, [219f5f477](https://github.com/eunomia-bpf/ebpfos/commit/219f5f477ecd7a2adf99bb433186a9bc7699ca89) records two consecutive C++ data-pass runs: the first emitted 39 candidate rows; the second had no candidate input but left those rows in `candidate-opcodes.tsv`. The repair removed only that owned file when `P_X86_KOP_CANDIDATES` was absent or empty. Its regression exercised both settings, retained an unrelated log and compared generated headers unchanged; all twenty host tests passed. Raw: `results/q-kop-stale-report-20261005/`. [Whole dated report](https://github.com/eunomia-bpf/ebpfos/blob/219f5f477ecd/archive/experiments/p-planner/kop-opcodes/STATUS.md), [binding manual](https://github.com/eunomia-bpf/ebpfos/blob/219f5f477ecd/tools/componentizer/plan/koperation-data.md).

The report also records fresh data emission for a newly pinned 992-root IR: eleven headers and four constant manifests matched recorded bytes, while the intrinsic-site report was refreshed for that IR. It expressly makes no cross-cohort admission comparison. The unchanged intrinsic fixture separately passed stock admission and 64 executions in four-vCPU KVM with LLVM 18.1.3 and a Linux 7.1.8+ development image; the scalar cache-pointer control remained rejected at -13. No full census was repeated and no additional admitted or composed function was established. The stale-report repair changes diagnostic lifecycle, not those fixture bodies. [Whole dated report](https://github.com/eunomia-bpf/ebpfos/blob/219f5f477ecd/archive/experiments/p-planner/kop-opcodes/STATUS.md).

## Root cause

The C++ pass emitted candidate output only when input existed, without removing output on the other path. Inference: file existence was treated as evidence of the current invocation's inputs. [Source repair](https://github.com/eunomia-bpf/ebpfos/commit/219f5f477ecd7a2adf99bb433186a9bc7699ca89).

## Options and trade-offs

Always creating new directories reduces stale risk but adds disk/output overhead. Reuse is efficient if optional outputs are explicitly removed when not produced. Broad deletion risks unrelated or other-lane files. Removing only owned stale output costs small reporting work and preserves Linux behavior, unchanged stock-verifier outcomes and truthful measurement without adding an admission gate. No runtime performance improvement was measured. [Repair and retained-file control](https://github.com/eunomia-bpf/ebpfos/commit/219f5f477ecd7a2adf99bb433186a9bc7699ca89), [Design Measurement](../../docs/design.md).

## Decision and rule location

The observed defect was fixed in the C++ data-pass output lifecycle. [AGENTS.md Execution evidence and Git workflow](../../AGENTS.md) own truthful evidence and protection of others' files; current raw-run deletion also requires pushed analysis and CSV. That current requirement is distinct from retiring an obsolete generated optional report. [Historical scoped deletion](https://github.com/eunomia-bpf/ebpfos/commit/219f5f477ecd7a2adf99bb433186a9bc7699ca89).

## Notice it early

Run once with optional input, then with the variable absent and with it empty in the same directory. Check that the old report is absent, headers are unchanged and unrelated logs remain. These are the historical regression's three separate observations. [Original control](https://github.com/eunomia-bpf/ebpfos/commit/219f5f477ecd7a2adf99bb433186a9bc7699ca89).

## Related lessons

[Report field quoting](report-field-quoting.md), [disk pressure](../../docs/dev/lessons/disk-pressure.md), [offline cache validity](offline-cache-validity.md).

## Copy frozen inputs without copying an old successful image, 2026-10-16

The [PP file-constructor refresh](../archive/experiments/pp-process-versions/factory-analysis.md)
compiled its revised owner, then stopped because the frozen relinker refuses an
existing output directory. The orchestration had already copied the previous
run's compressed image and object beside the new build logs. Those files were
old inputs, not outputs of the stopped link; no KVM was launched from that run.
Raw: `results/pp-factory-image-20261016-02/`.

The refresh now copies only the frozen inputs, archives a successfully compiled
owner immediately and uses a fresh owned linker-output directory. A completed
link supplies the new image. The failed attempt retains the old files under
`base-` names and its actual partial objects under `executed-` names; nothing
is deleted to hide the stopped stage. This reuses headers and service objects
without turning file existence into evidence of a new executable.

In the [PP constructor follow-up](../archive/experiments/pp-process-versions/constructor-analysis.md),
a host fixture refinement reused its result directory before publication. This
overwrote the initial global-record variant's source/log names. The analysis
records that gap; current files describe the final controls, and the refined
global-pointer counterexample has a separately retained earlier-compiler
acceptance. Initial fixture success is not treated as independently replayable
evidence. The final image, KVM and source/control outputs remain separate raw
roots. The raw-retention requirement remains in AGENTS.md.

## FORMAL paper output, 2026-10-28

A reused Tectonic output directory produced an obsolete PDF during FORMAL
development even though a newer build log existed. A fresh output directory
produced the current theorem text. The paper Makefile now uses a fresh work
directory for each invocation and copies its PDF after successful completion.
Its outputs stay under `/var/tmp`; no generated paper is committed. This fixes
the observed artifact lifecycle without adding a theorem-name audit or a
product admission gate.
