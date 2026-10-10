# TRIED permits another wait, and final fput can leave release pending

The [third-fault prototype](../../experiments/proto/mapping-copy-third-fault/README.md)
ran 56 real KVM cases. After original page-one and page-zero callbacks slept
and returned RETRY, the replacement page-zero fault entered with TRIED set.
It took its own file pin, dropped mmap's read lock and slept too. Main removed
that mapping and either left a hole or bound a third owner. All third
callbacks resumed against their original replacement file and layout with
zero VMAs and their pin as the sole file reference.

TRIED was set in both the third sleeping entry and final owner's ordinary
entry. It is a legal repeated-retry context when ALLOW_RETRY remains set,
as Linux's own flag contract states. It does not mean another owner cannot
be entered, or that a further finite wait is forbidden. The native fixture
retains the mmap lock preconditions; signals and arbitrary retry chains were
not tested. No kernel or verifier rule changed.

A second measured trap concerns deferred release. In every third-sleep
snapshot, the first owner had zero VMAs and zero explicit pins and its three
fault callbacks had completed, but its reader release had not run. The copy
thread had put the final pin before entering the third wait. Linux fput
normally queues final release as user-task work, explaining why that release
waited for the later copy to finish. Its timestamp was 10.12–11.94 ms after
the second callback's end marker, including the next intentional wait.
This is supported by source and observed snapshots, without a task-work trace.
A pin put and an entered callback's completion do not establish that all
future methods associated with that owner have run.

An effect ledger therefore needs to account for deferred release methods
and their effects independently from entered-call pins. The pending owner
snapshot is not a usable reference after final fput. Native writer/module
references retained code/data here, and end markers precede fput/return;
no code quiescence or component retirement was demonstrated.

Hole copies returned `64 + offset` uncopied bytes. Rebound copies returned
64 and finished the prefix with 112 bytes from the third owner: 56 overwrote
stored first-owner bytes and 56 filled sentinels. The middle owner contributed
none. All four blocked snapshots matched. Ordinary hole cases erased 28
stored bytes; underscored hole cases retained 28 beyond reported progress.
All 140 objects, 420 pages, 252 VMA opens/closes and 168 explicit pins balanced.
Third-unmap bodies took 4.55–26.44 µs; three deliberate 10-ms timers account
for most of the copy time of 30.443760–32.302810 ms. ERMS/FSRM were absent.

Extraction found an output-name collision too: `a_third_faults` named both a
page-two count and a third-sleep total. Both raw values were retained. The
extractor failed before publication, then preserved them by explicit schema
position and renamed the first to `a_page_two_faults`; the client output label
was fixed. Validate unique field names before building a dictionary so one
observed value cannot silently overwrite another. Exact serial insertions,
including the module summary inside a client number, are joined only in the
parsing view; raw retains every fragment and every notice.

The [analysis and adjacent CSV](../../experiments/proto/mapping-copy-third-fault/analysis.md)
cite `results/px1-mapping-copy-third-fault-20261010a/`. Compressed raw is
retained. No BPF admission, layout migration or per-process kernel was tested.
LS maintains the lesson index.
