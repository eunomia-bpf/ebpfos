# Current-image call coverage with one and four memory callers

Eight real KVM boots pass 80 fixed jobs. Four observed boots record 1,312,000
selected entries and 1,311,969 paired spans on CPUs 0/1/2/3, with
122,880 retained samples. 31 context-switched calls are excluded;
unpaired, migrated and entry-read-loss counts are zero, as are reported
recursion misses. [Counts/exclusions](catalog-call-calls.csv), [misses](catalog-call-observer-misses.csv).

Before timestamping, the removable observer reads source/target anon_vma,
mm_users and map_count. Accepted case-specific calls have equal non-NULL anon
pointers, one mm user and 0<=map_count<128. Other readable inputs are retained
in a separate bucket; it has zero calls. Original/native returns are true;
revised returns false. Both bodies execute on all four CPUs in the four-worker
case. Locked cases have zero selected-entry calls. Raw state buckets decode
as client configuration, direction and Boolean return, not exact paired source
arguments. [Distributions](../overhead/catalog-call-spans.csv).

The C Boolean argument and result are read at their declared eight-bit width.
This reuses the already corrected observer; there is no new width repair or
initial observer cohort. [Observer attempt](catalog-call-observer-attempts.csv).
Field snapshots do not prove ownership/lifetime or the policy's remaining map
headroom. Only one ordinary memory entry is replaced; other kernel code stays
native under the current boundary. This is neither the full 282-entry cohort,
a complete subsystem, nor per-process kernel selection.
Raw: `results/ev-eval-20261016-36/`. [Runner](../catalog_call_run.py), [reader](../catalog_call_report.py).
