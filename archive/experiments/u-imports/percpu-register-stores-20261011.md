# Register GS stores, 2026-10-11

Kernel **9aa2fda47** extends the ordinary field-store proof to decoded register
MOVs of 8/16/32/64 bits. Original Linux templates/layouts remain; selection and
the native store are one GS memory instruction. A MOV into r6 preserves the
actual input type through stock `this_cpu_ptr`; the compiler declares r6
clobbered, and the existing x86 JIT scans the proof for callee-saved register
use. Register MOVs provide scratch/return ABI bookkeeping. No verifier rule,
limit, inferred non-null fact or annotation is added (**0 annotations**).

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Register GS field store, actual stored-value type retained | WK next full run pending; selected untouched `cr4_init` now emits | Independently admitted source global: 1,024/1,024 complete 64-byte native/BPF records across four CPUs |

KVM candidate image `3ae5111a06a5` uses the committed descriptor patch on
`10cd39cd2`, plus the existing private instruction-family storage definition;
it is not WK's clean measurement image. Native Linux uses the canonical guest
and executes the same original source IR separately, with GS relocation into
a private record. Sequential valid-object effects and neighboring bytes are
compared; kernel CR4 effects, migration and general concurrency are unmeasured.

The [verdict CSV](percpu-register-stores-20261011-verdicts.csv) records **6
admits/12 required refusals**, including a walked pointer and NULL, incompatible
pointee/scalar poison, missing/other-global authority, partial pointer store,
readonly scalar, bounds and NULL-reload destination. Each includes its verifier
message. The first source global rejected an unchecked nullable IO argument;
its diagnostic source now performs that check. Canonical bodies are unchanged.
`update_spec_ctrl` reaches WRMSR recovery; a dynamic event-filter store stays
unresolved. Scalar per-CPU writers, RMW and dynamic storage identity remain open.

Raw: `results/u-percpu-register-stores-20261011/`, including the aborted build,
pre-guest setup failure and both guest pairs. Key extracts:
[attempts](percpu-register-stores-20261011-attempts.csv),
[compile](percpu-register-stores-20261011-compile.csv),
[differential](percpu-register-stores-20261011-differential.csv),
[identity](percpu-register-stores-20261011-identity.csv),
[host checks](percpu-register-stores-20261011-host.csv),
[JIT instructions](percpu-register-stores-20261011-jit.csv).
