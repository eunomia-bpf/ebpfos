# Preserve checked enclosing-object readers

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Closed read-only member arguments retain the checked reader ABI; each argument is proved independently | Pending WK; 15 argument views across 14 of the 24 saved enclosing-object regression roots change | 2,048 separate-native pairs, zero differences; baseline caller rejects before execution |

One scoped BPF type check covers all 24 roots from completed WK `025513Z`:
14 readers contain 44 checked read calls; ten retain enclosing-object obligations.
The existing use-graph proof excludes writes, escapes and unresolved calls.
Generic controls preserve mixed reader/writer separation, declaration profiles,
wrong-layout/image refusals and idempotence. The default family remains unchanged.

The shared record/byte family adds an embedded-root reader with an independent
scalar output. Eight globals verify at 574 processed instructions; baseline
rejects its caller at 67, with zero BPF executions. Native Linux runs separately.
LLVM 18.1.3; L1 `11d33b167c3e`, native `b068d04e3e74`; unchanged limits.
Initial x86-target source diagnostics skipped BPF readers; corrected scoped inputs
select BPF and remove unrelated image assembler labels, with no original KVM load.
[CSV](CONTAINER-READERS-20261013.csv) cites compressed raw
`results/v-container-readers-20261013/raw.tar.gz`. No whole-image run was launched.
