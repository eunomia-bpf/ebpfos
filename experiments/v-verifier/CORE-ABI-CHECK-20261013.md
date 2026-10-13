# Core ABI source check

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Existing closed readers plus scalar packets | Pending WK; scoped `__next_mem_range` and `should_skip_region` emit with current rules | No new run or acceptance claim; existing rule differentials remain separate |

WK's completed run records unsupported argument ABI and 13,379 blocked compiled
functions. Complete preparation normalizes the helper's removed source argument;
two reader inputs become address words, leaving four memory inputs plus a packet.
No new rule is needed in this scoped graph. Actual whole-image integration and
admission remain WK's. A missing instruction stage first retained native
`FENTRY_CALL` and aborted; the complete existing stages emit. No original load,
KVM run or full-image batch. [CSV](CORE-ABI-CHECK-20261013.csv) cites compressed
`results/v-core-abi-check-20261013/raw.tar.gz`; LLVM 18.1.3, same saved L1 BTF.
