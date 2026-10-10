# Constant scalar muxes can exhaust an otherwise compiling frame

WK `035509` loses `sha256_blocks_generic` although its prepared-source hash
matches `001808`. A one-function replay restores emission by replacing only
`tables.so`; replacing scalar packets, ABI, subprograms or assembly does not.
The newer table pass folds eight reads into large scalar muxes. Its linear
select form and the pending bit-mask tree both fail LLVM 18's BPF stack limit.
Post-table instcombine and O2 do not restore emission.

An ordinary CFG for the same choices emits both forms with maximum observed
stack offset 456 bytes. The pure scalar control is admitted by canonical stock
KVM and matches 128 separate native/BPF four-vCPU outputs. Original SHA admission
and execution remain unmeasured. Evidence: [report/CSV](../../experiments/u-imports/sha-stack-regression-20261010.md),
`results/u-sha-stack-regression-20261010.tar.gz`, retained `summary.json`.

The isolation establishes the responsible pass; attributing every excess spill
to a particular backend scheduling choice remains an inference. The repair
trades register pressure for branches and more code: section totals rise from
1,118 to 2,405/2,812 slots. This is not a speedup or an admitted-count gain.
Reverting all table coverage would lose other source reads; moving source data
or raising stack limits would change the design. The compiler now exposes the
same integer choices as ordinary stock-verifiable control flow in
`tools/componentizer/idioms/constant_scalar_switches.cpp`.

The selector is frozen: a select with a poison condition produces a poison
value, while a branch on poison introduces immediate UB. Freezing leaves all
defined indices unchanged and gives only a refinement for undefined/poison
inputs. Duplicate keys preserve the outermost choice; defaults and all
full-width defined indices retain their values. Pointer muxes are excluded.

Compare pass artifacts and prepared source hashes before assigning a later
stack failure to the preceding lane's repair. Inspect the emitted frame and
code size; shorter expressions or branch-free IR need not use fewer registers.
