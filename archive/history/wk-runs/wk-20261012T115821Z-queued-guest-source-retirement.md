# Queued verification guest: unused source copies

Raw: `results/wk-20261012T115821Z/queued-guest-source-retirement/`. [CSV extract](wk-20261012T115821Z-queued-guest-source-retirement.csv).

The already verified, queued SC guest at `.build/sc-fixed-memory/image` consumes its retained image/ELF/configuration and `source/tools/lib/bpf/libbpf.a`. Its extracted `source/drivers`, `source/Documentation` and `source/sound` copies are unconsumed by WK verification: 51,335 files occupy 1,325,793,280 allocated bytes. Every file/link matches committed kernel pin `7939ca97abd7be6d7b3b7d781c57eaf11b928883`; no authored change is selected. Current argv, descriptors, mappings, executable and working-directory checks find no references to the selected directories.

State: **retired**. After the inventory push, immediate inventory/inactivity checks pass; 51,335 files and 1,325,793,280 allocated bytes retire. Consumed asset hashes match before and after, and only empty directories are removed. Outcome: `retirement.json.gz`; disk measured 84.75%. Immediate inventory/inactivity checks and image/ELF/configuration/library readbacks pass before and after deletion. All other source directories/tools, the complete queued image, active compiler/guest, canonical assets and P9 cache remain in place. The queued refresh remains installed. This is host storage retention, with no new compiler/KVM call or verdict claim.

As with the active WK image's partial build, rebuilding this queued image later requires re-extracting the three omitted directories from its committed pin before Kbuild. The existing complete image/library remains ready for the normal verification boundary.
