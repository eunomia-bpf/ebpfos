# Whole-LTO strict KOperation preflight

This read-only comparison uses M2's saved upstream Clang 18.1.3 LTO
inventories: 50,286 vmlinux functions and 299 functions in seven module
link units. The archived build is kernel `596e8f0f5`; its image predates
most current KOperation descriptors. No BPF codegen, verifier admission,
KVM execution or takeover is claimed by this preflight.

The legacy x86 table marks 18,611 functions directly blocked by an
unmapped operation and 39,066 direct-call closures affected. P's current
strict KOperation table marks 23,328 directly blocked and 39,868 closures
affected. The strict table newly blocks 840 closures and releases 38 that
the legacy table blocked; the net difference is 802. These are potential
front-end stops, not an estimate of verifier acceptance. `units.tsv` shows
the per-link-unit counts.

`top-forms.tsv` ranks each closure's first observed unmapped source form,
propagated through direct calls. It is deliberately not an exclusive
taxonomy of all operations in a closure. The largest forms are current-task
access (9,750 affected closures), static-key jump-table asm (3,899),
per-CPU increment (3,164), bug-table address generation (2,972), and
`ud2` with bug-table metadata (2,886). The 64-bit `tzcnt` form affects
812 closures, including 213 newly blocked by the strict table, and is a
candidate for a generic KOperation proof. Typed per-CPU/current pointers,
static-key control flow and BUG trap semantics remain independent frontiers.

Reproduce with `tools/componentizer/plan/global_preflight.py` using
`results/m2-whole-kernel-20261001/` as `--census`,
`archive/experiments/p-planner/x86-asm-table-round7.tsv` as `--legacy-table`, and
`archive/history/retired-experiments/p-planner/koperations-round-8/lowering-table.tsv` as
`--strict-table`, and `d8cb0b8` as `--classifier-revision` to preserve
the semantic labels recorded here. The driver reads the canonical units
listed in `modules.tsv`; this avoids counting concurrent probe directories
as modules. Full per-function raw results are under
`results/p-kop-20261001/global-strict-preflight/`; the reusable report's
raw outputs are under `global-strict-preflight-v2/`.
