# Release-path handoff, 2026-11-28

The current assignment reuses the already executed corrected component and regression, not the superseded two-worker2136 package. Producer2169 compiles the private retained workers and entry_alloc as one component; entry_alloc stores component-local callback pointers. Publishing only worker entries in2151 did not redirect previously stored Native callback addresses. The named coverage defect and the corrected closure are recorded in the existing [regression report](../../obligations/loader-side/callback-release-20261124/release-bootstrap-results/analysis.md).

2171 completed the original real application workload once:11 segments/10 switches, entry publication/restoration800/800, operations36/36, errors0. Its single trusted entry_alloc repair stayed published. After the candidate loader exited,10 surviving work objects produced100 complete queue/start/end triplets in ext4_end_io_rsv_work; no unmatched events. The842 loaded candidate programs split into800 published programs still listed after rollback and42 unpublished programs no longer listed. The latter is inventory disappearance, not a measured physical reclaimed-byte total. Published JIT bytes24,217,537 and memlock14,647,296 are separate retained fields, not an additive physical-memory increment. No userspace candidate FD holder was used.

This is deliberate retention until guest shutdown, not early reclamation. Callback constructor probes failed EINVAL, so inode-constructor/work identity remains unobserved. Ten release probes failed; zero dispatch into physically invalidated text cannot be established from absent observations. Full raw data and the actual callback provider join are retained in the existing closure/run-2171 report; no second regression or new producer is needed for this completed step. The four high-frequency M10 guarantees remain separate from these bounded callback observations.

## Active correction, coordinator13:40

The13:40 assignment supersedes the earlier closeout above. The next component
uses the existing private release/retire closure through entry_alloc, retaining
published journals while restoring the original entry_free path for unpublished
journals. The frozen release worker frees a published graph after quiescence,
which does not establish that surviving stored callback addresses are dead.
The corrected worker retains those graph references and their journal; restored
source module release and retry behavior remain. This is a cold release path,
with no new call-path check or escape detector. Retention is conservative and
lasts until guest shutdown.

Compile only this component with the existing producer. Then run the retained
2470 callback regression once with the corrected closure published in the
trusted tier first: original11 segments/10 transitions/30s commands, same will
disks, no candidate userspace FD holder. Join publication flags, program IDs,
JIT and memlock fields with live/rollback inventories and post-loader workqueue
events. Separate held code, missing inventory, aggregate meminfo/vmalloc and
physical reclaimed bytes; missing observations stay unknown. Old2169/2171
results remain historical controls and do not close this new run.

## Corrected component2294 and single regression2295 completed

The13:40 follow-up above completed through the new corrected component and
unique regression2295;it does not reuse2171 as this step's result. The global
trusted entry_alloc/private-worker closure stays published as program6/link1
through before/live/rollback. Original11segments/10transitions,800entries/36ops
publication/restoration,all application return codes and8000 key checks pass.
800 published candidates remain;42 unpublished candidates disappear. Retained
published JIT24217537B/memlock14647296B and disappeared programs' prior
JIT207665B/memlock225280B are separate program-info quantities;physical
reclaimed-byte total is unknown.

Post-loader trace supplies114 complete BPF ext4_end_io_rsv_work triplets on11
work addresses,0 unmatched;100 witness writes finish. Only7 queues join a
unique witness write by PID/time. Ten failed release probes and three failed
callback probes leave private release-worker execution and constructor
identity unobserved. This establishes bounded conservative-retention evidence,
not complete safe physical retirement. Full [2295 report and raw data](../../obligations/loader-side/callback-release-20261124/release-bootstrap-results/release-2294/run-2295/analysis.md).
