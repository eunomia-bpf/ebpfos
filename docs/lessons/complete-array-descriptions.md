# Reattaching a complete array declaration reported a false change

The L5 mixed-field integration reached a Native data-description regression:
first attachment reported two completed declarations, and a second attachment
reported one more change even though the resulting IR descriptions were the
same. The existing idempotence case failed. The full failure and focused
artifacts are retained under `results/v-l5-mixed-fields/` and recorded in the
[L5 CSV](../../experiments/v-linking/l5/results.csv).

Array completion was rebuilding an already-complete source array and
incrementing its change count. A complete source declaration already states
its extent. Preserve that description when its bound and physical extent are
complete; the matching image supplies an unspecified outer bound, not a reason
to rewrite every declaration on every pass. Ordinary source/type/allocation
checks remain responsible for import compatibility. This does not grant a
permission or replace the source's contract with a physical layout.

The generic repair in `tools/componentizer/native_set/data_descriptions.h`
preserves complete source extents before completion. The existing configured
case passes its 28 controls, including repeat attachment of mutable and constant
arrays. This is compiler metadata validation; the separate L5 Native KVM runs
test field execution and do not establish general lifetime or verifier proofs.
