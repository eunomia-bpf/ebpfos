# Releasing a payload claim after count reservation fails

**Question.** If a producer claims an accepted payload but loses its pending-count
comparison, must it release the payload claim even though it reserved no work?

**Setup.** A parent publishes one continuation. CPU 2 claims its payload active
1→2 and pauses before pending-count comparison. CPU 1 publishes another
continuation in a separate slot and binding, raising pending 1→2. CPU 2 then
really loses its comparison (expected one, observed two). Compare releasing its
payload claim 2→1 with leaving it held. Neither refused producer publishes or
subtracts a pending contribution. Sixteen trials per policy run the same C
steps in separate native Linux and stock-JIT KVM guests with shared storage.

**Result.** Releasing the claim preserves both accepted increments in all
**16 trials per guest**: pending drains to zero, access releases once and layout
copying succeeds. Retaining the claim strands the original accepted continuation
in all **16 trials per guest**: pending remains one, access stays held, and
copying and reads refuse. The marker stays intact under both policies.

All **64 cases / 960 snapshots / 128 reports / 896 entries** match between
native and JIT. All **32 stock loads admit** (611 BPF instructions / 3,208 JIT
bytes); verifier budgets are unchanged. Both first builds and guests pass. An
initial extraction expected the old BTF field count; its corrected replay
passes, and the initial script/failure remain compressed with the raw evidence.

**What it teaches.** Payload ownership and accepted-work accounting are separate
resources. Failed count acquisition can still require releasing payload
ownership. This finite schedule does not establish a general ownership protocol.

[Analysis](analysis.md), [summary](summary.csv), [cases](cases.csv),
[stages](stages.csv), [reports](reports.csv), [attempts](attempts.csv),
[differential](differential.csv), [admission](admission.csv), [maps](maps.csv),
[layouts](layouts.csv), and the
[existing lesson](../../../../../archive/lessons/hash-map-value-reuse.md).
Raw: `results/proto-migration-access-claim-reservation-failure-20261011-01/`.

```sh
python3 experiments/proto/archive/runtime/migration-access-claim-reservation-failure/run.py --out results/NEW-RUN
python3 experiments/proto/archive/runtime/migration-access-claim-reservation-failure/extract.py --run results/NEW-RUN
```

C is prototype input; C++ uses libbpf's C API; Python orchestrates and extracts.
Canonical IR, BTF, libraries and images are reused in place.
