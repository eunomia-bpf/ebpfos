# Which of the 339 installed functions actually execute?

Two KVM boots pass 64 fixed jobs and 1,583 controller checks. RT's entire
published339-function handoff is installed together in the compiled boot.
Its147 named entries record calls in fixed workload windows, including 86
outside kernel/sched and 115 members of the fixed 1,012-function BusyBox
worklist. All 147 also have hits in BusyBox command windows. There are153
observed entries across all measurement phases. This is recorded execution,
not just successful loading or entry-address agreement.
[Every installed entry, including zeros](linked-coverage-functions.csv),
[all 20 module groups](linked-coverage-modules.csv),
[nonzero per-job calls](linked-coverage-calls.csv).

| Source group | Installed | Recorded in fixed windows | Recorded in any phase |
|---|---:|---:|---:|
| kernel/sched | 239 | 61 | 61 |
| fs | 13 | 12 | 12 |
| fs/proc | 2 | 2 | 2 |
| fs/kernfs | 1 | 1 | 1 |
| mm | 15 | 14 | 14 |
| kernel/locking | 14 | 14 | 14 |
| drivers/tty | 5 | 0 | 5 |
| All 20 groups | 339 | 147 | 153 |

Fifty-seven functions are new to EV's prior 282-entry cohort;55 have fixed
window hits. Examples include dput, atime_needs_update, mmap_read_lock_maybe_expand,
fpstate_reset, fourteen locking functions and pcpu_block_update. The last
records 4,546/4,555 calls in the two compiled copies versus 9,067 native.
These are call observations, not per-function result equivalence or timing.
The two new-to-EV fixed-window zeros are tty_write_lock (105 calls in other
phases) and truncate_setsize (zero in every observed phase).

Native fixed windows record149 functions. account_system_time and
calc_wheel_index have native hits but no selected compiled-entry hits; no
semantic failure or cause is inferred. Serial functions and apic_ack_irq
also have hits only outside fixed windows. Module groups are directory
labels, not complete subsystem denominators. The scheduler 827 census and
BusyBox 1,012 membership list are fixed historical cuts; this experiment
neither recounts the whole image nor completes any subsystem. Installed
canonical membership is130/1,012, separate from115 recorded members.

Removable counter programs report213 recursion skips:91 native and 122
compiled, all on three already observed lock functions. Counts are lower
bounds; misses have no per-phase breakdown. One count program is attached
per object; attachment and loss tables share successful Watch insertion
order, so their join does not assume sequential program IDs.
[Per-program losses](linked-coverage-observer-loss.csv),
[loss totals](linked-coverage-misses.csv), [all positive phase/CPU cells](linked-coverage-hits.csv).
These are skipped observer invocations, not evidence that ordinary kernel
work was skipped. The source binding still calls compiled code directly.
Windows include background activity and measurement-induced work, especially
locking; no application-only call multiplicity or complete dependency closure
is claimed. Zero selected-entry hits do not cover inlined copies or other paths.

Raw: `results/ev-eval-20261017-38/`. [Runner](../linked_coverage_run.py),
[reader](../linked_coverage_report.py). Two real four-vCPU/2-GiB KVM boots,
Linux 7.1.8 build 6, boot SHA256
`9fee8d4a292ca8470fcab2b457ee99ba1284dcf529291308cddbedd06c4e8b8d`;
actual before/after TSC readbacks, no cross-CPU synchronization proof.
The RT context image/kernel 82e05fed7 and its 8,459 native interfaces are reused;
this differs from EV35–37's retained catalog image. Clang 18.1.3 builds the
C++ evaluation controller and BPF v3 manager/counter; GCC 13.3.0 builds the
unchanged C OS benchmark. Replacement bodies are RT's existing BPF v4 objects,
in two independent loaded copies, with its frozen source/authority/libbpf.
The inherited 2,048-subprogram ceiling differs from upstream 256; verifier
semantics and the million-instruction budget stay unchanged. No source
policy, kernel/product-runtime/verifier/JIT/authority change or whole-image
batch. The rest of Linux stays native under the declared boundary.
