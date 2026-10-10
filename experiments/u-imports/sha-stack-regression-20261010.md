# SHA stack regression — scoped repair

WK `035509` loses `sha256_blocks_generic` at code generation. Its prepared
source SHA is unchanged (`4cad50b72725a0d308e7371245f8fd4e35743040373a3c736fffa38f540f1399`).
The [CSV](sha-stack-regression-20261010.csv) records the one-function isolation.

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Large constant scalar muxes become ordinary switch/branch CFGs | **Pending WK.** Restores SHA emission for both frozen linear selects and V's pending bit-mask trees; eight muxes, maximum observed stack offset **456 bytes**. No original SHA load/execution claim. | **128/128** full-width scalar outputs match separate four-vCPU native/BPF KVM guests. Canonical stock admission: `processed 901 insns (limit 1000000)`; rules/limits unchanged. |

Only replacing `tables.so` with WK `001808`'s artifact restores the failing
`035509` recipe; replacing packets, ABI, subprograms or assembly does not.
Ordinary post-table optimization also fails. This is a constant-selection
regression, rather than the scalar-packet lifetime rule. The new pass recognizes
IR integer selections, preserves outer duplicate-key priority and defaults,
and freezes the selector before branching to avoid introducing poison UB.
It changes no pointer, data layout, write authority or verifier rule.

Cost remains material: the whole `.text` section grows from **1,118** slots
with the old table pass to **2,405/2,812** for repaired linear/mask forms.
Those are section totals, not WK's source-body instruction count. No performance
gain is claimed; WK must measure actual admission and closure deltas.

Raw: `results/u-sha-stack-regression-20261010.tar.gz`, retained `summary.json`:
exact recipes/identities, isolation and failed codegen logs, emitted objects,
one-function final bitcode, selector plugin snapshots and control input/objects,
guest commands, serial output and full verifier logs. LLVM **18.1.3**;
canonical IR/BTF/image referenced in place. Canonical guest loads the scalar
control; existing L1 image #32 executes it (syscall test-run moved unchanged
into BPF core); native source runs separately in canonical Linux. Initial
filename comparison, license symbol and unsupported `ctx_out` harness failures
are retained. No whole-image run or batch launched. Three pipeline recovery
tests pass. V's uncommitted table files were read and built, without alteration.

Follow-up: [original-source SHA control and CSV](sha-source-control-20261010.md)
now execute fixed one/two-block callers (256 matching results). The independent
global object remains rejected; this does not change the historical scalar
control or supply a WK admission delta.
