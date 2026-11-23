# Repaired upstream virtio-net preparation

Question: does the candidate-path correctness repair remove the old mutex_lock refusal on the same image headers?

Setup: job 2198 reuses the retained 59-component discovery and image baseline, then prepares the same v7.2-rc1 source selection. All 115 selected source functions emit. External C prototypes remain attached by the repaired units extractor, and private address-insignificant constants keep their original linkage. The existing image and all frozen executable parts remain unchanged. The new preparation archives prior metadata/logs and records a 6-GiB additional-storage estimate and actual volume sizes. Reader 2211 retains all outcomes; first reader 2208 exposed an empty-failure-table writer bug, corrected with explicit CSV fields and no producer/guest replay.

| Version | Components | Entry objects | Executable bytes | Producer failures |
|---|---:|---:|---:|---:|
| Retained image baseline | 59 | 101 | 6,028,888 | historical aggregate unrecorded |
| Upstream v7.2-rc1 | 59 | 101 | 8,344,040 | 0 |

The old mutex_lock mismatch is gone. This establishes a producer-path fault in the earlier refusal, not a real upstream prototype incompatibility. The selected upstream RX/NAPI changes and full source diff remain in the retained release-selection/source.diff records. Counts alone do not establish complete runtime replacement or a performance effect.

Real network controls 2203 Native/2205 AOT run nginx and Redis/replication through two actual virtio NICs; both complete with matching values, device identities and positive RX/TX deltas. Candidate global-replacement arms 2204/2206 print the first live marker then become inactive and time out. Their raw load/transaction state remains under raw/driver-upgrade/20261123-virtio-real-*. They do not supply successful upgrade/rollback or performance numbers. An independent Native hardware-body diagnostic 2217 is queued to locate the execution boundary.

Conclusion: all 101 upstream entry objects now prepare through the normal producer. Runtime global publication still requires diagnosis; the frozen kernel and candidate implementation are left untuned.
