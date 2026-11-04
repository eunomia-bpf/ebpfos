# The live ordinary-memory benefit spends mapping capacity

The existing agent proposal changes ordinary `mm/vma.c:is_mergeable_anon_vma`,
with no extension hook: defer populated shared-anonymous-VMA merges only for
one mm user, map_count<128 and more than 16 free mapping slots. It was compiled
from the complete C translation unit and is reused here with all 339 functions
installed. The other 338 source/authority pairs are unchanged. The measured
[unlocked benefit](cohort-policy-analysis.md) remains conditional; this run
adds resource outcomes, not another benefit estimate or a new policy edit.

| Retained-state phase | Native/unchanged arena / total maps | Revised-policy history arena / total maps | Allocation at limit 37 |
|---|---:|---:|---|
| After protection warm-up / pressure | 17 / 29 | 33 / 45 | controls pass; revised ENOMEM |
| After all-entry native restoration | 17 / 29 | 33 / 45 | controls pass; revised history still ENOMEM |
| After ordinary protection repair | 17 / 29 | 17 / 29 | all pass |

All three revised-policy boots show this sequence; five native/unchanged-copy
controls pass. The 16 extra VMAs contain 3,072 bytes of `vm_area_struct` payload
at the measured BTF size 192, excluding other metadata. [Resources](cohort-state-resources.csv),
[all states](../safety/cohort-state-states.csv).

The new sweep makes 192 one-page anonymous mmap/munmap probes without touching
the returned pages; this measures virtual mappings, not physical-memory
exhaustion. There are eight tested limits in
three phases per boot. With fragmented history, tested limits 29/37 fail and
44/45/46/53/61 succeed, before and after code restoration. After repair all
tested limits 28/29/30/37/45/53/61 succeed, as in the controls. Duplicated
limits remain actual repeated probes. Counts stay unchanged after each probe.
The table records smallest *tested* success and largest *tested* failure;
it is not an exact allocation threshold or search of all limits.
[All probes](../safety/cohort-state-pressure.csv), [sampled bounds](cohort-state-thresholds.csv).

Counts here are `/proc/self/maps` lines, not direct reads of `mm->map_count`.
Success at limit 28 with 29 lines is retained without inferring equality of
those two measures. A one-page probe does not establish arbitrary allocation
capacity, and the policy's guard before fragmentation does not reserve future
headroom. Native-code restoration alone supplies no state inverse. Default-
locked zero-hit, shared-mm/fork, larger-pool regressions and workload/copy
variation from earlier experiments remain. This is an ordinary-memory
resource control; no scheduler policy or whole-image batch.

Raw: `results/ev-eval-20261017-40/`. [Runner](../cohort_state_run.py),
[reader](../cohort_state_report.py), [C client](../safety/cohort_state.c).
Linux 7.1.8 build 6 on the retained context8459 image, four vCPUs/2 GiB;
boot SHA256 `9fee8d4a292ca8470fcab2b457ee99ba1284dcf529291308cddbedd06c4e8b8d`.
Actual clock readbacks stay TSC; no separate cross-CPU clock proof.
EV39's controller, manager, all 339 original/revised objects, authority tables,
entry locations and faulty object are reused unchanged. The controller was
built with Clang/LLVM 18.1.3; the new C client uses GCC 13.3.0, the counter
Clang 18.1.3/BPF v3 at capacity 339; policy bodies remain BPF v4 from the
previous full-C proposal. Healthy loads use stock log level 1; negative
control logs use level 2. The inherited 2,048-subprogram ceiling differs from
upstream 256; no verifier budget or semantics changes in this experiment.
The remaining Linux code runs native under the declared boundary. The first
host build named the prior client filename and failed before any guest;
its source/command/stderr are retained separately. Correcting the filename
starts the eight successful boots. [Setup diagnostic](../safety/cohort-state-setup.csv).
