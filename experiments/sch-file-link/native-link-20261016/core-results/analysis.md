# Core entries with the complete native boundary

**core.c88/331 linked (+3); scheduler216/827;258 bindings together.**
New originals: ttwu_queue_wakelist, resched_cpu and
call_function_single_prep_ipi. [Files](files.csv), [all827 originals](functions.csv).

Raw: `results/sch-native-link-20261016-01/core/` and `core-kvm/`.
Replay215 unresolved compiled core originals, using the same image and
rebound255 residents as the preceding baseline. Twenty-six emit with checked
entry sites;23 fail guest admission, retained in [arrivals](arrivals.csv).
The three new bodies verify after124,73 and72 processed instructions,
respectively. In particular, the ordinary runqueues getter now resolves;
its real native prototype and nullable result remain checked.

Two owned four-vCPU/2GB KVM boots admit/link258 and restore258, with zero
cold-link or controller errors. The positive workload passes; forced failure
fails as intended and still restores258. Both arms retain all255 baseline
bindings and agree on the three additions. [Arms](arms.csv). Every recorded
entry-byte observation matches. [Entry bytes](entry-bytes.csv).
The separate native oracle is the preceding baseline boot. This is binding
and bounded workload evidence; individual hits, return/state equivalence and
per-call costs remain unmeasured. The existing verifier and budgets are unchanged.

P/RT: the complete native image resolves the missing getter class without new
kernel source. U/V: wake_up_q still refuses its cyclic list pointer store for
missing source-derived authority; task and loaded-pointer trust obligations
remain. SC: do_task_dead still refuses the trace callback's opaque first
argument. Other refusals include non-attachable entries, incomplete source ABI,
unmatched old storage types and numeric per-CPU root arithmetic requiring
source-level symbolic emission. None is bypassed. The retained
`core-ready.json.gz` has258 stable artifact triples for the new image.
