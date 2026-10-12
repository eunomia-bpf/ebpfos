# Counted reader regressions

Raw: `results/v-buffer-reader-20261012/` and `results/v-buffer-pairing-20261012/`; [key CSV](BUFFER-READER-REGRESSIONS-20261012.csv).

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Infer byte spans for copying operations; retain probe-only contracts for read-only count/cursor loops | Pending WK; 21 of its 26 admission losses reach the five affected readers | 2,048 separate-native KVM pairs, zero differences; reader, copy and read-helper bodies independently admit |
| Refuse a shared count when other scalar arguments delimit buffer addresses | Pending WK; addresses the misplaced contracts reached by the remaining LZ4 regression | 2,048 separate-native offset-copy pairs, zero differences; 13 host cases |

WK's [completed named delta](../../docs/history/wk-runs/wk-20261012T115821Z-completed-name-delta.md) has 24 rejected bodies and two unmeasured losses. Its provenance-erasure check remains intact. The archived WK compiler assigns ten size tags across actual `memcmp`, `strncmp`, `strncasecmp`, `__bpf_strncasecmp` and `__bpf_strnstr` sources; the candidate removes those inferred span contracts with identical instructions. Nine host cases preserve copy/user-address descriptions, exclusions and idempotence. Reachability identifies affected callers, not recoveries; the other five losses remain open.

The generic control covers unequal/equal reads, zero-length NULL operands and mapped copy effects. Its explicit source limit is 64 bytes; this does not prove admission of unbounded original readers. The complete load processes 3,206 instructions with unchanged limits. Separate native Linux is the execution oracle; no original hub was executed. Failed attempts retain an omitted binding environment, an old lifting plugin that restored reader tags, and the correctly untrusted but unbounded reader's 8,193-jump rejection. All consumers of the changed header were rebuilt together for the final differential. No kernel/per-CPU rule changed; WK's sole full run measures original recovery.

The second repair removes five misplaced prefix/dictionary size tags from two actual LZ4 helper sources with identical instructions. Independent input/output lengths and interior offsets cannot be replaced by the lone unsigned-word argument. Scalar payloads remain supported. The generic offset control uses mapped buffers, at most eight copied bytes and offsets zero through three; its complete load processes 1,738 instructions and independently verifies both copy bodies and the read helper. Original recovery remains unmeasured. Under [the current assembly stage](../../docs/native-set.md#assembly-in-this-stage), copy-hub REP work is dropped, existing KOperations stay, and V targets type/nullability failures in the eBPF callers.
