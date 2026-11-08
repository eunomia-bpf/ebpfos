# Reuse native storage identity inventories within compiler analyses

## Question

Can the existing compiler avoid rebuilding the same native ELF allocation
inventory for each local-global query, while preserving every allocation,
layout, alias and lifetime check and the emitted LLVM input to code generation?

## Mechanism

`uniqueStaticDataIdentity` previously constructed a complete
`StaticDataIdentities` for each call from the local-global loops. The constructor
opens the ELF and inventories its sections, symbols and allocation intervals.
Bound-object forwarding also constructed an inventory before discovering any
eligible call. The observed ordinary Source type-stage processes were doing
CPU work, rather than waiting on an argument error; existing completion-log
intervals identified this stage as a consumer cost but did not isolate a cause.

The existing `ImageTypes` analysis now owns a lazy map of the existing identity
objects keyed by the supplied ELF path. Local-global observations, global
object uses, bound-object consumers, CPU storage calls, typed kernel globals
and linker arrays reuse that analysis-owned inventory. Bound-call discovery
requests it only for a relevant actual operand. The lookup implementation and
all identity, size, section, overlap and ambiguity checks stay the same. The
old reconstruct-on-every-query convenience function is removed.

The cache lasts only as long as its analysis object. Distinct ELF paths keep
distinct inventories, including when the BTF input is a separate raw file.
Standalone tools which already create one inventory continue using the same
class. There is no daemon, cross-process cache, extra configuration, function
exclusion or runtime instruction.

## Actual source comparison

The comparison uses every completed ordinary Source receipt with retained
original input and a type-stage command at one observation boundary: 552
actual Linux units from the fifth rebuild attempt, rather than a chosen
example. The native image and optimized source IR, original per-unit source
and final lowered IR, command logs and pre-type plugins are retained under
`/workspaces/repro-inputs/identity-reuse`. Matching image/helper IR and the
original feature/table data were copied before a subsequent ordinary rebuild
could replace their original files.

That fifth attempt was stopped separately after the root established an
external canonical feature-table dependency. This is therefore a retained
diagnostic source cohort; it is not an accepted independent source-to-A/B
rebuild. The paired comparison preserves that cohort's original data and
options instead of silently changing them to the repaired sixth-run recipe.

Each pre-type input is reconstructed from the original Source stage commands.
The before and after arms then run the same actual type-stage pipeline with
consistent pass-plugin cohorts, alternating arm order between units. The
comparison checks exact LLVM bitcode equality and agreement with the original
retained lowered product. `wait4` records actual child CPU time and peak RSS;
wall time includes normal process startup. Concurrent Workspace work affects
wall timings, so these data cannot establish an end-to-end Source speedup.

## Results

All 552 before and after type-stage commands exit 0. Every output is byte
identical between the arms and to its retained original lowered LLVM product.
The complete replay, including pre-type reconstruction and orchestration,
took 10,932.231 seconds. The measurements below isolate the actual type-stage
child commands rather than that combined replay or an ordinary kernel rebuild.

| Measurement | Before | After |
| --- | ---: | ---: |
| Successful type-stage commands | 552 | 552 |
| Sum of child CPU seconds | 3131.229 | 3103.302 |
| Median child CPU seconds | 2.802 | 2.817 |
| Sum of process wall seconds | 4260.019 | 4168.590 |
| Median process wall seconds | 4.025 | 4.052 |
| Median process peak RSS, KiB | 137868 | 137912 |
| Maximum process peak RSS, KiB | 720544 | 720448 |

Total child CPU is 0.89% lower and summed process wall time is 2.15% lower;
both medians are slightly higher after the change. These results do not
demonstrate a substantial type-stage speedup or an end-to-end Source speedup.
The concrete duplicate parsing is removed with unchanged LLVM outputs, while
other type-stage work remains. This is a host compiler comparison of the
retained diagnostic cohort, not verifier/JIT admission, AOT boot acceptance,
or a causal comparison against the historical passing rung cohort.

Byte-identical transient pre-type and arm outputs are retired after each
completed pair. Original benchmark inputs, coherent tools, commands, individual
measurements and failed preparations remain available for audit. The compact
extract is [results.csv](results.csv); all per-input rows are retained in the
raw paired CSV below.

## Controls and retained failed preparations

The existing global-identity host controls pass all 62 positive/negative cases,
including local allocation extent, duplicate symbols, wrong debug identity,
nonallocated/TLS/executable/undefined storage, pointer observation and unchanged
executable operands. The same control now also checks repeated inventory
identity and separation of different image paths. Its initial nonallocated
fixture used a section merged by the ELF linker into allocated `.rodata`;
using an actually nonallocated output section corrected that fixture. The
original failed preparation is retained.

The first paired invocation found no `/usr/bin/time` in this Workspace and
produced no pair; the measurement uses the available `wait4` interface instead.
A later candidate invocation mixed a rebuilt type pass with an older subprogram
pass. Two real source units crashed in the old pass's `ImageTypes` use. The
backtrace and dependency scan identify the changed header layout across those
loaded plugins. Rebuilding the affected subprogram plugin as well restores
successful byte-identical output on both inputs. The mixed-version failures
remain under `mixed-version-000/`, separate from the coherent comparison.
The ordinary compiler builder already discovers these shared-header
relationships with `-MM`; no compatibility mode or extra build gate was added.
No active ordinary Source compiler binary was overwritten during this work.

After the complete comparison, 28 ended regenerable test/debug paths were
retired after checking live file-descriptor and mapped-file references.
Fixture assembly sources/commands, benchmark inputs and tools, measurements
and fault stacks remain. No core dump was found at the checkout root; the
kernel core handler routes through apport. Exact cleanup paths are in the raw
`cleanup.json`; no other owner's or active full-run output was touched.

Raw commands, build receipts, controls, original cohort, paired rows and failed
preparations: `results/repro-rung1/identity-reuse/`. Broader rebuilt-rung A/B
acceptance belongs to the root REPRO record, independently of these host tests.
