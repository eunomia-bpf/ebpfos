# Native argument-count ABI bulk

| Group / rule | Size | Newly compiled | Newly admitted | Validation |
|---|---|---:|---|---|
| Apply the existing actual-body C ABI exporter in bulk | 35 BusyBox roots / 23 interfaces; 12 interfaces exported | 12 of 19 affected roots, before 0 | Unmeasured; WK | 38 frozen-compiler scoped checks; 1,430 unchanged original functions/declarations; bulk BTF readback; owned KVM registration |

[Group/caller CSV](native-count-bulk-20261014.csv), [counts](native-count-bulk-20261014-summary.csv), [definition](native-count-bulk-20261014.def).
This is the remaining argument-count group from V/WK's 57-root census after
the completed 22-root mutex fix. All 23 interfaces were processed together;
11 retain explicit refusal reasons. Ten original modules receive C entries
calling their unchanged actual implementations. No compiler rule, missing
value, erased pointer capability, verifier change or KOperation is added.
No per-entry test or Linux entry execution; the exporter's prior 13 generic
controls/4,096 host comparisons remain the compiler-family validation.

Seven affected roots still stop at native prototypes; their exact messages
are in the CSV. `can_align_down` still receives source `i8` where the native first
argument is a pointer. V keeps type/return/extent obligations and SC
keeps indirect target closure. All caller body admissions await WK.

WK next scoped image: `.build/p-native-count-bulk-20261014/image`, bzImage SHA
`a532bcc16c0e27161cf7cb1403d33c2433ae215c4501f0ebb602d1c15040dc69`. Registration: **1,549 IDs, return 0**;
availability remains **1,410 / 1,480**, 70 unavailable. The prior mutex export
is retained. No whole-image batch was run.

Compressed raw: `results/p-native-count-bulk-20261014/`; compiler pin
`bd50987d7b379309b147975c57983934649b2d8e`, kernel `00643093e`.
The relinker first rejects ambiguous suffix `kernel/signal.o`; retry selects
exact retained member paths. Both attempts and the reclaimed guest receipt,
interface refusals, before/after lowering and BTF/code readback are retained.
