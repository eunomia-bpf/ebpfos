# Existing state and fault-load component registration

Raw: `results/rt-instruction-context-20261018-01/`.

Kernel `ab1a7a3dd` registers five existing state-instruction descriptor/proof
service pairs and the existing fault-load family in the shared component
context hook. The same non-sleepable component predicate excludes ordinary
tracing observers and other attachment types. No instruction, proof, emitter,
verifier analysis, budget or per-call logic changes. Both configured kernel C
units build; ten host predicate controls pass. Host controls establish no
execution. The seven previously published registration refusals are the scoped
target; source admission, actual native-entry linking, separate native workload
differential and rollback on the new image remain pending.

[Builds](instruction-context-20261018-01-data/configured-builds.csv),
[host controls](instruction-context-20261018-01-data/context-controls.csv).
