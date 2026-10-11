# Field argument screening

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Unconditional pointer-field argument projection, withdrawn | 0. Prepared `is_x86_event` has zero real callers; its nullable `pmu` regression remains open | None: candidate never ran |
| Prototype-size cluster diagnosis | 0. WK `052645Z` records 121 not-checked bodies; 108 reported slots map to `void *` in newer prepared IR | None: read-only diagnosis |

Raw: `results/v-field-argument-20261011/`, retained as
`results/v-field-argument-20261011.tar.gz`. [Key data](FIELD-ARGUMENT-SCREEN-20261011.csv)
include the archive digest, five regression rows and all 121 prototype rows.
The LLVM 18 candidate units build failed at the protected debug-info
`setOperand` API. Its product changes were removed. Read-only inspection
used WK `081925Z` prepared IR; the cross-snapshot parameter comparison
establishes no current verdict or missing-BTF diagnosis. No canonical input
copy, whole-image compile/load, verifier change or KVM execution.

The blanket V pointer hold was based on an incorrect interpretation of
U's two unmeasured real-body prerequisites. The original
[84d7786f criteria](https://github.com/eunomia-bpf/ebpfos/blob/84d7786f/docs/idioms/memory-model.md)
allow separately rejected real bodies; U's
[landing matrix and extracts](../u-imports/typed-store-landing-20261010.md)
record the required safety controls and 64 separate native insertion pairs.
That permits work under the approved typed model; it supplies no non-null
`perf_event.pmu` fact and no V admission gain.
