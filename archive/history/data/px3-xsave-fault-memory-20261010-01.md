# XSAVE probe stops at its first host build

Recorded from `results/px3-xsave-fault-memory-20261010-01/`. A native GCC 13.3 module was built against frozen Linux headers/source `b809cfaaf37b`. [Commands](px3-xsave-fault-memory-20261010-01.commands.csv) and the [build outcome](px3-xsave-fault-memory-20261010-01.build-outcome.csv) retain the actual make failure: `vmalloc_to_page` was implicitly declared and warnings were errors. No guest executed. The compressed source snapshots retain the failed probe independently of the repaired attempt.

The [reported observations](px3-xsave-fault-memory-20261010-01.cases.csv) preserve host notices without representing them as XSAVE memory or exception measurements. The [header lesson](../../lessons/vmalloc-page-lookup-needs-mm-header.md) identifies `linux/mm.h` as the direct declaration dependency in these frozen headers. The [completed producer analysis](../../../experiments/proto/archive/native-abi/xsave-fault-memory/analysis.md) separates this failure from the later native guest retry. Current assessment: the build failure remains valid historical evidence, with no KVM, BPF admission, fault-memory behavior or execution claim for this attempt.

Storage, date and raw status are in the [index](INDEX.md). Raw retirement follows publication of the analysis and all extracts, subject to age and active-use limits. No compiler or guest ran for this data review.

Reader inspection version: 11. Table format revision: 2. Key-data format revision: 2.
