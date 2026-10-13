# Remaining hub writers

| Rule | Functions newly admitted | Differential test |
|---|---:|---|
| Join saved callback effects to the matching image's per-function authority | 0; diagnostic only | Six native-field joins and all 7,079 writer counts agree with saved WK rows; a different image refuses before joining. No compiler/KVM differential |

WK `025513` has 133,126 authority rows. APIC read/write authorize only
`restore_override_callbacks`; fwnode's integer-array reader and child iterator,
`devres.release` and `clocksource.read` have no callback-field grants.
The source effects still record three devres producers and two clocksource
producers. Their missing grants do not remove those source effects.

The remaining **24,432 unscoped effects in 7,079 functions** are retained in
the [writer CSV under 1 MB](hub-writer-authority-20261013.csv), including
each function's typed-field, unresolved-store, global and stack counts.
Authority membership excludes no effect here: raw/global memory writes,
memory intrinsics and opaque calls lack complete typed-store coverage.
Excluding all functions with absent grants would incorrectly close the hubs.

This is on the five-hub closure path: their last completed WK barriers span
13,270–13,277 compiled functions and 1,584–1,586 CORE functions each
(843–845 BusyBox paths; overlapping). Original target sets remain open.

Inputs: `results/wk-20261013T025513Z/{identity.json.gz,field-bindings.json.gz,
field-authority.tsv.gz,write-sites.tsv.gz}`; matching native ELF
`/var/tmp/sc-global-scalar-20261013-final-image/vmlinux`.
The [generic readback tool](../../tools/componentizer/indirect_calls/writer_authority_report.py)
reads these existing outputs and changes no compiler/verifier rule. No new
results directory, canonical copy or whole-image run was created.
