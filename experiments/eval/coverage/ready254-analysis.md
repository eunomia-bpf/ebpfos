# 254 bindings work; whole-cohort call counting stalls

Two ordinary native/compiled KVM pairs complete with **254 functions installed
in place**, including 212/827 configured scheduler originals. Canonical
BusyBox membership is 65/1,012 installed. These are binding counts; current
compiled per-function execution counts remain unmeasured. Raw:
`results/ev-eval-20261016-08/`.
[Entries](ready254-entry-hits.csv), [modules](ready254-modules.csv),
[serial preparation progress](ready254-progress.csv),
[all guest outcomes](../safety/lifecycle-completions.csv).

| Scope | Outcome |
|---|---|
| 254 entries, 2 GiB, ordinary execution | Two compiled guests install, switch and restore all entries; workload output matches native |
| 254 entries, 2 GiB, all-entry counting | Native completes; compiled guest times out at 240 s before output archive |
| Same counting preparation with serial stages | Stalls after preparing io_schedule_timeout, before opening any binding set; diagnostic stopped |
| 254 entries, 4 GiB, serial stages and counting | Native completes; compiled stalls loading the second io_schedule copy; diagnostic stopped |
| io_schedule alone, 2 GiB, counting | Both copies load, accept observers, bind and restore; zero workload calls observed |

The first timeout is retained rather than rerun over its output. The two
explicit diagnostic stops and their reasons are in raw `*-stop.json.gz`.
The 4-GiB run makes no further stage progress for at least 80 seconds before
the stop. It last reports 3,862,616 KiB available (about 3.68 GiB); extra RAM
does not resolve the stall within that observation. These observations locate a cold-load problem
in the presence of many observers; they do not establish a faulty source
function, an out-of-memory cause or a verifier rejection. No partial cold
prefix receives publication/execution credit. RT can reproduce with the
retained full manifest and `progress254`/`coverage4g` CLI arrays; the isolated
manifest distinguishes the whole-cohort interaction from that root alone.

Native fixed work reaches 81 entries at 2 GiB (50 scheduler) and 80 at 4 GiB
(49 scheduler), including seven of the 24 arrivals in both guests. Both native
runs reach 54 canonical BusyBox members. Driver entries remain unobserved.
Blank compiled count columns mean unmeasured, not zero. The previous
230-entry cohort's 72 compiled observations remain historical and are not
promoted to this cohort. Complete-subsystem execution remains open.

No whole-image compiler batch or verifier/JIT change runs. The image remains
partial native Linux with its inherited 2,048-subprogram cap. The optional
RAM argument records the actual QEMU command; ordinary costs remain at 2 GiB.

Subsequent resolution: [the recovered-counting experiment](recovered-analysis.md)
replays this archived controller and payload with only the inherited file
limit raised. It completes and observes 79 entries, matching the new setup.
The incomplete attempts above remain historical evidence; their cells are
not backfilled with later execution.
