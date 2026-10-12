# Batched terminal input retention for wk-20261012T212637Z

Raw: `results/wk-input-retention-phase-20261012T222922299498Z/`. [CSV extract](wk-input-retention-phase-20261012T222922299498Z.csv).

21 readbacks cover 10420 distinct input paths. Operation totals: {"already_linked": 0, "decoded_readbacks": 10420, "invalid_blob": 0, "kvm_calls": 0, "linked": 10420, "missing_blob": 0, "released_bytes": 1565601792, "steps": 21, "unique_inputs": 10420}. Each step retains its selection, actual helper counter and decoded readback. Repeated attempts at unavailable blobs are included in operation totals. Captured-minus-retained allocation and shared-volume usage are separate snapshots; volume changes are not attributed solely to these operations.

Closed compiler outputs share equal, validated compressed P9 blobs; their consumed paths and decoded bytes remain available throughout the phase under the live cache lease. The phase accumulates readbacks while the full batch continues, then publishes one commit, with retention publications at least 15 minutes apart. Unused phase raw is deleted only after its analysis and CSV are pushed and read back. Canonical IR/BTF/images remain in place. No compiler, KVM, verifier, admission or closure result is added by retention.
