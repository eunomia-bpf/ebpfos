# Narrow scalar index regression

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Load bounded 8/16/32-bit index arguments at source width through the existing scalar argument buffer; preserve its ABI choice through extraction | Focused KVM restores independent admission of Linux `inat_get_avx_attribute`: baseline rejects table offset 8,160; repaired object loads (65 instructions, 66 processed). Expected recovery: one named WK regression; next WK full-run delta pending. | Existing scalar control: 4,096 paired cases, zero differences in all six output words. Native Linux and eBPF run separately in KVM; compiled exports initialize the table and exercise valid/invalid OR/AND bounds. Three named control bodies verify independently. |

The source checks now constrain the same loaded value used for indexing.
No bound is promised by the slot annotation; source logical prototypes and
caller effects remain intact. Verifier rules and limits are unchanged.
Branch splitting, comparison widening, and word-load/truncation trials failed;
their verdicts remain in the [CSV extract](SCALAR-REGRESSION-20261010.csv).

Raw: `results/v-guard-regression-20261010/`, compressed to
`results/v-guard-regression-20261010.tar.gz`. The CSV cites individual verdicts,
commands, compiler snapshots and separate guest logs. `prepared-source-width/`
uses fresh preparation of just the touched Linux function, then WK's frozen
lowering stages. Host diagnostics cover 4,044 value/effect comparisons across
three widths, extracted callers, big-endian field layout, native no-op and
idempotence; existing address and scalar-buffer tests also pass. These host
checks establish no guest execution.

LLVM 18.1.3, BPF v3. Focused verification uses the canonical Linux image.
Differential execution uses canonical native Linux separately from the existing
Linux 7.1.8 BPF test image (#108); exact image and compiler hashes are in the CSV.
WK `wk-20261010T035509Z` had admitted this source in its preceding run and lost
it here. No workstream-local full run was launched; whole-image acceptance remains
pending WK. Earlier pointer losses that stop before their bodies at verifier
budgets are not claimed repaired by this scalar rule. Pointer-provenance work
remains on hold for U's approved typed-pointer control.
