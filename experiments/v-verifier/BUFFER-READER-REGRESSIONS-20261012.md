# Counted reader regressions

Raw: `results/v-buffer-reader-20261012/`, `results/v-buffer-pairing-20261012/` and `results/v-byte-count-loop-20261012/`; [key CSV](BUFFER-READER-REGRESSIONS-20261012.csv).

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Infer byte spans for copying operations; retain probe-only contracts for read-only count/cursor loops | Pending WK; 21 of its 26 admission losses reach the five affected readers | 2,048 separate-native KVM pairs, zero differences; reader, copy and read-helper bodies independently admit |
| Refuse a shared count when other scalar arguments delimit buffer addresses | Pending WK; addresses the misplaced contracts reached by the remaining LZ4 regression | 2,048 separate-native offset-copy pairs, zero differences; 13 host cases |
| Require matching count decrements and byte-cursor strides when recognizing a counted copy loop | Pending WK; removes the misplaced contract reached by `special_hex_number` | 2,048 separate-native numeric-output pairs, zero differences; 16 description and 29 register-role controls |

WK's [named delta](../../archive/history/wk-runs/wk-20261012T115821Z-completed-name-delta.md) has 24 rejected bodies and two unmeasured losses. Actual-source checks remove ten reader tags, five LZ4 prefix/dictionary tags and `number`'s numeric-input size tag with identical instructions. That last misplaced tag points at format flags after old argument packing; it stays absent through the candidate's assembly/memory/type pipeline. Reachability is not admission. Verifier provenance checks and budgets remain intact.

The generic controls use mapped storage: copies up to 64 bytes, offset copies up to eight bytes at offsets zero through three, and numeric output up to sixteen bytes. Complete KVM loads process 3,206/1,738/2,027 instructions and independently verify the relevant bodies; native Linux runs separately. No original formatter, hub or BusyBox execution is claimed. Failed environment/plugin preparations and the unbounded reader's 8,193-jump stop remain compressed. Under [the assembly stage](../../docs/native-set.md#assembly-in-this-stage), REP work for copy hubs is dropped and no new KOperations are built. Original recovery and subsequent native-set failure ranks remain WK's measurement.
