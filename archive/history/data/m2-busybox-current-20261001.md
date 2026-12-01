# m2-busybox-current-20261001

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/m2-busybox-current-20261001`. Run date 2026-10-01 (name); workstream M2; stored allocation 0 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/m2-busybox-set-precanonical.md](../../../docs/history/m2-busybox-set-precanonical.md):

> - Pinned kernel `72237ebe7` builds without `CONFIG_NET` or `CONFIG_BLOCK`; `scripts/build-busybox-kernel.sh` and `make kvm-test` passed. Raw checks: `results/busybox-netguard-20261001/`.
> - ACPI brings all four guest vCPUs online. The trace starts after `/init` mounts tracefs, covers the BusyBox command through shell return, and has zero overrun/drop on every CPU.
> - 1,239 distinct ftrace-visible functions executed; 1,077 exact-name joins to the earlier vmlinux LTO baseline, of which 145 compiled to BPF and 30 passed its stock verifier. Report: `experiments/m2-busybox-set/joined.md`; raw trace: `results/m2-busybox-set-20261001/`.
> - Exact-form frontier under the current strict KOperation table: 924/1,077 matched executed functions have an unmapped form in their same-IR direct-call closure; 51 have just one distinct unmapped form. The shared preflight pass agreed on every executed function. Report: `frontier.md`; raw: `results/m2-busybox-frontier-20261001/`.
> - Selected rerun with newer committed P/U passes and the strict KOperation table on the saved matching LTO image: 111/1,077 compiled, 29/1,077 passed the stock verifier in two real 4-vCPU KVM guest batches. Earlier baseline: 145/30. The 18 initially incomplete classifier rows were retried under the same pinned pass revision. Report: `current.md`; raw: `results/m2-busybox-current-20261001/`.
> - Matching-image BusyBox LTO build (kernel `860ca4a0`, Clang/LLVM 18.1.3) booted in 4-vCPU KVM. All 1,038 traced functions join to that image's IR; 76 compiled to BPF and 6 passed its stock verifier. Raw: `results/m2-busybox-same-image-20261002/`; report: `same-image.md`. LLVM's direct object path failed for the ready KOperations; the 76 ELFs used `llc` assembly plus `llvm-mc`, with raw failures retained.
> - Generic BTF line-record normalization in the whole-kernel driver preserves executable sections, BTF types and first source locations. Matching-image 4-vCPU KVM rerun: 1,038 joined, 76 BPF, 10 stock-verifier admissions (previously 6); no verifier regressions. Raw: `results/m2-busybox-btf-normalized-20261002/`; joined table: `btf-normalized.md`.
> - L1 proof expansion BTF bookkeeping fix `f1b88ef8f` validates original FUNC offsets then aligns temporary proof-image offsets. Real 4-vCPU KVM: all 7 former `func_info` stops reached later checks, 10/10 previously admitted objects still pass, malformed original offset rejected. Raw: `results/m2-kop-funcinfo-20261002/`; report: `kop-btf-sync.md`.
> - Clean pinned `f1b88ef8f` Clang LTO image and four-vCPU KVM trace/loader: 1,039 traced functions, all exact IR joins, 76 BPF, 10 stock-verifier admissions; no function-info layout stops. Raw: `results/m2-busybox-clean-census-20261002/`; table: `clean-pinned.md`.
> - L1 line-info timing fix `08c459978` validates submitted offsets before KOperation proof expansion. Four former line-info stops reach normal verifier checks; 10/10 admitted controls remain; malformed first line offset rejected in real 4-vCPU KVM. Raw: `results/m2-kop-line-trial-20261002/`; report: `kop-line-sync.md`.
> - Clean pinned `08c459978` Clang LTO image, traced and loaded in four-vCPU KVM: 976 executed names, all exact IR joins, 72 BPF, 10 admitted; 977 selected names including an untraced control yielded 73 BPF and 11 admissions. All ten earlier admitted controls pass; `__file_ref_put` is a new admission. Ten previous BTF line-metadata stops (four explicit `Invalid line_info`, six `Invalid insn code at line_info`) are cleared. Raw: `results/m2-busybox-clean-line-census-20261002/`; table: `clean-line-pinned.md`.
> - A recursive initializer-function closure trial grew three selected units past 11,000 definitions, reduced BPF emission among five traced roots from five to one, and produced no new admission; the trial change was removed. Raw: `results/m2-global-fptr-trial-20261002/`; report: `extern-closure.md`.
> - Fixed the global driver to read actual selected-unit `closure_defs` from its streamed split manifest. `__file_ref_put` now reports two [context excerpt ends]

From [docs/history/m2-busybox-two-pipeline-recipes.md](../../../docs/history/m2-busybox-two-pipeline-recipes.md):

> ```sh
> sh experiments/m2-busybox-set/run-current.sh \
>   results/m2-whole-kernel-20261001/vmlinux-ir.bc \
>   /tmp/ebpfos-m2-lto-20261001/build/arch/x86/boot/bzImage \
>   results/u-imports-final-20261001/pairs.tsv \
>   results/m2-busybox-frontier-20261001/generator/lowering-table.tsv \
>   /tmp/ebpfos-m2-busybox-current-20261001
> test -e results/m2-busybox-current-20261001 || \
>   ln -s /tmp/ebpfos-m2-busybox-current-20261001 results/m2-busybox-current-20261001
> python3 experiments/m2-busybox-set/analyze-current.py \
>   --executed results/m2-busybox-set-20261001/executed-functions.tsv \
>   --rerun results/m2-busybox-current-20261001 \
>   --table results/m2-busybox-frontier-20261001/generator/lowering-table.tsv \
>   --report experiments/m2-busybox-set/current.md
> ```

Recorded command/input/tool observations:

- Link target: `/tmp/ebpfos-m2-busybox-current-20261001` (target bytes were not followed).

No admission or execution outcome was recoverable from the selected retained text. The extract records the available input/storage facts; it cannot support a successful experiment claim.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 0 regular files and read 1 selected text members. Images, IR, BTF and objects were not copied. Log extracts use bounded head/tail previews; the CSV coordinates refer to those previews. They preserve key observations rather than large raw logs.

Extraction limitations (current raw availability is recorded in the inventory):

- No regular raw files available in this entry; link targets were not followed.

CSV extracts: [m2-busybox-current-20261001.key-001.csv](m2-busybox-current-20261001.key-001.csv).
