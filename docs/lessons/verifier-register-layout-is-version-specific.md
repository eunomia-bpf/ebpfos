# A verifier build referred to a missing register-state field

The [nullable-store preparation record](../history/data/u-nullable-store-20261010.md) retains a host kernel build stopping in `kernel/bpf/verifier.c`: the compiled `struct bpf_reg_state` has no member named `off`. The [build failure](../history/data/u-nullable-store-20261010.build-failures.csv) records the literal diagnostic and make failure. This is an API/layout mismatch in the source being compiled; it gives no guest or verifier verdict.

Consult the actual configured register-state definition and matching offset representation before transplanting code that assumes another version's fields. A missing field cannot be repaired by weakening pointer checks or substituting an unvalidated numeric address. The preparation is active; its eventual correction and stock behavior belong to its producer's later evidence.
