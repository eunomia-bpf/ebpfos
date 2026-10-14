# Complete BusyBox symbol-failure group

| Generic rule / group | Size | Functions newly admitted | Differential test |
|---|---:|---:|---|
| Preserve source-only initializers in WK's load driver; `unresolved_symbol` | 222 roots | 2 against WK baseline; 1 additional to previous regression repair | 108 paired KVM loads; executable bytes and relocations identical; entries not executed |

`choose_new_asid` and the previously restored `flush_tlb_one_user` admit.
Three roots clear `init_stack` and next stop at `do_no_restart_syscall`;
217 retain their first failure. All 222 preparations were checked: 54 final
objects change, 168 stay identical. Recovery uses WK's actual standalone or
image-linked input and its native-boundary/LLVM stages, not a substitute
compiled unit. [Complete roots and priority ranking](open-symbol-group-20261014.csv).

Next indirect priority by overlapping CORE/image source reach: clocksources
(4 roots; 1,580/14,866), wait queues (1; 1,578/14,855), then dentry operations
(13; 1,577/14,853). The 117 indirect failures contain 174 sites; 154 retain
unattributed writers. Observed targets remain open. Missing direct bindings
use P's availability work; no new native entry is introduced.

LLVM 18.1.3; frozen WK `bd50987d7b37` plus initializer repair `e88632190`;
image `2922b6f3174a`, BTF `1e8a7570b1a3`, four CPUs / 4,096 MiB, unchanged
budgets. Raw commands, paired objects/triplets, scoped inputs and snapshots:
`results/sc-open-symbols-20261014/`. WK containing barrier table and closure
count remain pending; no execution differential or full-run gain is claimed.
