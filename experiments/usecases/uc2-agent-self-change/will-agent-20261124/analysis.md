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
| libbpf co-run script | Pending corresponding preview |
| Guest profile | Not run |
| Proposed C versions | None: selection awaits the real profile |
| Item 19 / scoped publication / retention | Not run |
| First kept gain / task delta / service p99 / integrity | Unmeasured |

At intake the old workload data volume is absent on will. Its producer and
the restored source can supply the Linux/libbpf userland volume in one
canonical output directory. No phobos raw result is replaced or inferred.
Guest jobs remain after VERIFY's timed cohorts and outside quiet.lock.
The image, Native base, kernel, census, benchmark definitions and paper are
unchanged. This is preparation, not a completed agent experiment.
