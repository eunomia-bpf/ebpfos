# Process policy versions with RT's shared ready set active, 2026-10-16

Two unprivileged BusyBox process groups now use different memory policies
while **all 272 functions of RT's published ready set remain linked in place**,
including 230 scheduler functions. The separate native/compiled KVM pair
passes; RT restores all 272 bindings afterward. These are installed shared
bindings, not 272 observed function executions or new function coverage.
Final raw: `results/pp-integrated-20261016-05/`.

| Observation, per guest | Native | Compiled |
|---|---:|---:|
| Shared functions linked together / restored | 0 / 0 | 272 / 272 |
| Shared-entry byte checks, all matching | 0 | 2,062 |
| Complete BusyBox blocks equal to native output | 2 | 39 |
| Concurrent process updates / fresh split requests | 96 / 776 | 96 / 776 |
| Settled / racing requests | 392 / 384 | 392 / 384 |
| Concurrent VMA replacements | 20,252 | 19,960 |
| Racing results matching only old / only new / both | 247 / 9 / 128 | 241 / 15 / 128 |
| Shared-alias bytes checked in concurrent workload | 67,108,864 | 67,108,864 |
| Errors | 0 | 0 |

The reused RT controller finishes its on-demand publication and switching,
then runs the PP experiment inside its final BusyBox workload block. The
shared active count reads 272 before and after PP, and RT subsequently checks
and restores every original entry. Its two journals retain their graphs;
no physical retirement or full suspended-stack drain is established here.
All 272 rebased objects have identical executable sections, source-write
authority tables and native function IDs compared with RT's selected inputs.
The 272 set is the explicit published `rt-ready272` cohort, rather than a
claim to include every later RT arrival.

Each process creates mappings, imports a newly admitted policy and rebinds
its mm as real/effective/saved UID/GID1000, with zero capability sets and
supplementary groups. The exec-isolated matching-UID courier exits before
new-policy calls. Root-owner imports and view creation refuse `EPERM`;
missing/closed-source imports refuse `EBADF`. Eight old-policy batches remain
correct after refusals. Three versions use the same backing pages and
unchanged fault operations: the Linux-source constant-denial export and
intentional allow/aligned variants. The unused VMA argument remains erased;
the aligned version uses the real address argument.

The six-phase workload passes nine updates, three no-ops, 79 replacements,
28 real split checks and 24 MiB of shared-alias reads. Four calling threads
then race 96 further mm updates against fresh aligned/unaligned `mprotect`
requests, checking 64 MiB of shared aliases. Completed epochs keep the two
mms on different versions. A pair of syscalls may straddle an update; 128
race results per guest match both possible versions and remain ambiguous.
VMA growth matches successful splits, including 383/379 native/compiled
permission restores. Different interleavings explain replacement counts;
they are not a performance comparison or a proof over arbitrary schedules.

RT's standalone view publisher verifies at 21 instructions and publishes
three views. Policy graphs verify at 6/8/11 instructions, two functions each.
Imported tables and VMA references retain them after source handles close;
their registry IDs disappear after final unmap. The old compiled callers
complete at least 877,568 whole calls during late admission/publication,
versus 6,144 native; this interval includes logging/capture, not a throughput
comparison. Earlier 1,130 object/file/COW/fork checks were already published
and are **not rerun or counted** in this integration.

Callback-plus-loop medians for the aligned policy are **2.441 ns unaligned /
2.744 ns aligned compiled**, versus **3.057 / 3.086 ns native**, from 640
windows of 1,024 calls per argument class before the concurrent stress.
All windows/tails remain in the CSV. These are one-copy window averages,
not syscall costs, single-call tails, a causal speedup or a comparison with
earlier loaded copies. No new timing study of the 272 shared functions runs.
Selection/rebinding remain outside the timed loop. The actual 71-byte
`__split_vma` caller prefix equals RT's preceding image; no per-call version
selector, manager invocation or counter is added.

The native diagnostic image appends the existing function-view service and
VMA owner alongside RT's current entry linker to P's retained native
aggregate. Kernel source is unchanged at f01585d73. A generic C++ metadata
tool copies the new service's original prototype/type closure, deduplicates
split BTF against an immutable base, then appends six records. All 74,648
old records remain identical in the seed. Native linking changes only four
old DATASECs for actual coordinates/extents; all 24,678 old FUNC records,
layouts, qualifiers and contracts remain unchanged. Nine further storage
records are appended. Both guests boot this exact Linux7.1.8 #6 image;
Clang/LLVM/LLD18.1.3 and GCC13.3 build the scoped tools/callers. The historical
2,048-subprogram cap remains; no pristine upstream256-budget claim is made.
No kernel/verifier/JIT/budget change or whole-image compiler batch occurs.

[Attempts](../../archive/experiments/pp-process-versions/integrated-data/attempts.csv) retains both image preparations,
three host stops, the earlier passing pair with disordered parent output,
the final ordered pair and two host-control runs. The first prototype copied
13 records without deduplication, making common type names ambiguous; ABI
status6 was a real layout refusal. An intermediate runner continued to the
emitted-entry check, which also refused. The final runner requires ABI0;
all 272 corrected checks return0. Another host stop finds retired RT scratch
tools; recovery uses its published compiler archive. The earlier KVM pair's
parent printed before configuring stdout buffering, so collector ordering
checks correctly failed. Final code sets line buffering before output and
reruns both guests with unchanged rebased objects. Raw failures are retained.

[Shared runtime](../../archive/experiments/pp-process-versions/integrated-data/shared-runtime.csv),
[process calls](../../archive/experiments/pp-process-versions/integrated-data/three-calls.csv),
[updates](../../archive/experiments/pp-process-versions/integrated-data/three-updates.csv), [costs](../../archive/experiments/pp-process-versions/integrated-data/costs.csv),
[rebase](../../archive/experiments/pp-process-versions/integrated-data/rebase.csv), [image types](../../archive/experiments/pp-process-versions/integrated-data/image-types.csv)
and adjacent tables are the extracts. Execution tables reproduce with
`integrated_report.py --run results/pp-integrated-20261016-05 --out <directory>`;
image/rebase tables with `integrated_image_report.py --image-run
results/pp-integrated-image-20261016-02 --rt-image
results/rt-export-symbol-20261016-01/execution-image/vmlinux --rebase-run
results/pp-integrated-20261016-04 --out <directory>`.

This closes the separate-image integration gap. Native VMA attachment and
rebinding remain experimental; general task-entry/direct-call routing,
VMA-field-reading policies and larger per-process components remain open.

After evidence commit `cd0ab8a35` was pushed, all nine owned build trees
were removed: 1,444,532,224 allocated bytes (1377.6 MiB), with no live process
references and no PP build trees remaining. [Retirement CSV](../../archive/experiments/pp-process-versions/integrated-data/build-retirement.csv)
and raw `results/pp-integrated-20261016-05/build-retirement.json.gz` retain the
record. Exact compressed images, source/header snapshots, tools, all failed
attempts and complete KVM output remain. Borrowed builds were untouched.
