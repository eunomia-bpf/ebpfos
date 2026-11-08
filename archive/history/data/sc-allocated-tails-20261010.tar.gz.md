# sc-allocated-tails-20261010.tar.gz

Raw: `results/sc-allocated-tails-20261010.tar.gz`. Date, storage and availability: [inventory](INDEX.md).

This is the completed archive of the [allocated-tail host analysis](sc-allocated-tails-20261010.md), retaining the same source inputs and results.

This is host source analysis of the canonical IR/BTF for `tracepoint_add_func`, `tracepoint_probe_unregister`, `tracepoint_update_call` and `ktime_get_with_offset`, with frozen baseline source `2a267a6783395ab6723d92bdd43203af08ff0cf7`. The CSV preserves before/after field effects, toolchain controls, plugin build and fixture discovery/lowering checks. Actual KVM and whole-image execution are explicitly absent; stock admission is pending WK.

The changed analysis recognizes allocated trailing `struct tracepoint_func.func` storage at source memory/store sites in `tracepoint_add_func`, while retaining the original read/write effects and identical selected IR. This is a field-span recognition result, not a closed callback target set, granted pointer authority or admission gain. Controls also preserve the failed scoped-enum API attempt and corrected syntax check, and libbpf union-member interpretation. Current compiler validation requires the containing WK results and native/BPF differential evidence.

CSV extracts: [sc-allocated-tails-20261010.tar.gz.001.csv](sc-allocated-tails-20261010.tar.gz.001.csv), [allocated-tails-20261010.csv](../../archive/experiments/sc-static-calls/allocated-tails-20261010.csv).

Reader inspection version: 9.
Table format revision: 2.
