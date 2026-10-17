# Analysis

Raw `results/proto-link-call-directions-20261015-01/` retains every attempt.
Final compiled/native guests are `08-compiled` and `09-native`; their
controller and module return zero, including deferred-reference unload retries.
All ordinary result checks compare the same input and unsigned expression;
the separate native guest additionally retains its own timing controls.

The first build rejects a direct C cast from the program-entry function-pointer
type to the selected scalar type. The corrected carrier converts the address
only after checking the selected global's actual BTF contract. No program-entry
pointer is called under the scalar prototype. Three root-index negative
controls explicitly exercise that boundary.

Initial compiled guests load the programs but refuse publication. The diagnostic
shows three functions but zero function-info count when the current native
header reads the historical image's metadata. Actual image BTF places the count
at byte1152; the header has moved. The C++ libbpf tool reads the existing image's
BTF in place and emits only five metadata offsets. The carrier uses those
offsets at publication. It copies neither canonical BTF nor code, and performs
no metadata lookup at invocation. The observed refusal and diagnostic kernel
log remain in `04-compiled` and `06-compiled`; no failed target executes.

Every selected BPF function is globally checked on unrestricted scalar inputs.
Native callers use those same argument/result registers directly. This avoids
the preceding context adapter without discarding a pointer, lifetime or range
obligation. The proof here is limited to the scalar math and native-import
fixtures; BTF prototype equality alone does not establish execution-context
or helper requirements for arbitrary programs.

The fixed and switchable modes call the very same JIT function address. Their
paired hot medians differ by less than0.005 ns, with retained outliers and
clock quantization. Native implementation comparisons keep code generation
and layout differences, so the roughly+0.30/−0.31 ns contrasts cannot be
labelled pure call-instruction prices. Single-call brackets measure a larger
clock/dispatch floor. The small sample quantiles are empirical, not bounds.

The source import resolves to a module native C function with its ordinary
checked kfunc prototype. All four loaded import bodies contain one direct
relative call to the corresponding native symbol. Publication switches the
compiled global; it never rewrites an old caller's dependency halfway through
execution. Parent program references pin all their JIT functions until the
external task grace period. General context handling, closure/alias discovery,
layout migration and real Linux replacement coverage belong to RT/WK.
