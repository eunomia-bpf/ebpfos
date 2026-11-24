# Build-driven agent loop on will (RQ7, RQ5)

Question: can a source version selected from a real guest build profile pass
item 19, run only in the build cgroup, and reduce task time while nginx and
PostgreSQL remain correct?

Setup: the restored c6426300d8 images and source, the existing compilation
runner's Linux tools/lib/api and libbpf targets, four make workers, four
vCPUs and 2 GiB guest memory. Service commands and windows are unchanged.
The existing userland-data producer can include Linux tools/lib/api without
downloading unrelated LLVM/npm sources. It builds no kernel or host workload.

The existing application QMP observer now accepts BUILD start/end events.
The build child emits these around its original command, with kallsyms and
the normal build metrics retained. Samples cover all guest CPUs during the
build, including service activity; they do not attribute every sample to
the compiler. Observer task times and service tails are diagnostic only.
Uninstrumented comparison arms will decide retention. The standalone item 19
report runs before any proposed version executes. A refusal is recorded and
the candidate is not published.

| Step | Current evidence |
|---|---|
| Linux co-run script | Shell syntax preview passed; BUILD events bracket the original build |
| libbpf co-run script | Shell syntax preview passed |
| Guest profile | Linux job 1448 started; libbpf job 1449 queued; results pending |
| Proposed C versions | None: selection awaits the real profile |
| Item 19 / scoped publication / retention | Not run |
| First kept gain / task delta / service p99 / integrity | Unmeasured |

At intake the old workload data volume is absent on will. Its producer and
the restored source can supply the Linux/libbpf userland volume in one
canonical output directory. No phobos raw result is replaced or inferred.
Guest jobs remain after VERIFY's timed cohorts and outside quiet.lock.
The image, Native base, kernel, census, benchmark definitions and paper are
unchanged. This is preparation, not a completed agent experiment.

## Userland data on will, 2026-11-24

Job 1427/trial1795549090000412998 returned 0 after its explicitly previewed
`data_disk.py --linux-tools` command. The canonical data device is
`/workspaces/store/trees/edit-loop-native/inputs/workloads/compilation/workload-data.ext4`.
It contains 4,275 installed userland files and 459 tracked source files;
the manifest and queue receipt are in `data-disk-1427/`. Worker CC/LD/AR
lines are 0/0/0. No host workload, boot image, kernel or Native was compiled.
This data device is mounted read-only beneath each guest's writable overlay.

The prior profile run names already had preparation receipts. They are kept;
the fresh Linux and libbpf names end in `-profile-r3`. Both exact
`switch-prepare` commands passed shell syntax preparation before submission:

| Job | Trial | Workload | Raw path beneath tree/raw/usecase-applications |
|---|---|---|---|
| 1448 | 1795550639454069899 | Linux tools/lib/api | 20261124-will-agent-linux-profile-r3 |
| 1449 | 1795550642414258267 | libbpf | 20261124-will-agent-libbpf-profile-r3 |

Both use the same restored Native, four vCPUs, 2 GiB, four make workers and
unchanged nginx/Redis/PostgreSQL co-run commands. These are observed controls,
not candidate runs or retention measurements. No C version is proposed before
the samples are available. The queue's heavy and KVM groups were paused;
1427 and 1448 were started individually with quiet.lock absent, leaving other
jobs and group settings intact. No new guest result is claimed here.
