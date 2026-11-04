# v-integer-results-20261010

Raw: `results/v-integer-results-20261010`. Date, storage and raw availability: [inventory](INDEX.md).

The current retained snapshot contains `buffer-control/comparison.json` and its command list from an ongoing integer-result experiment. Its source fixture writes the sum and XOR of two scalar inputs into an output pair and observes both fields through the diagnostic entry. Saved commands compile native and BPF variants with LLVM/Clang 18.1.3, component-subprogram exports and BPF v3, then run separate four-vCPU KVM guests. Native uses the in-place canonical October 6 image; BPF uses the separately identified diagnostic image.

The linked CSV preserves the reported matching paired outputs, distinct results, first-argument range, exact image/compiler identities and command outcomes. It is a completed output-buffer fixture comparison within a broader unfinished run; it establishes no original Linux-function admission or execution, whole-image gain or untested integer-result mode. QEMU commands stop after a marker, so their recorded process return is kept separate from a complete independent guest exit claim.

Full console, verifier and source snapshots for this broader experiment are not present in the inspected retained directory. Raw remains held for later output/collection review, rather than treating the limited summaries as complete execution evidence. Existing reports and later archive additions need their own records. This review ran no compiler or guest.

CSV extracts: [v-integer-results-20261010.001.csv](v-integer-results-20261010.001.csv).

Reader inspection version: 9.
Table format revision: 2.
