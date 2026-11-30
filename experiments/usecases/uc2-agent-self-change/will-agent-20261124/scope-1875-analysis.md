# Proposal 1875 per scope in one boot

Question: can the Linux and LLVM builds use proposal 1875 while the npm
suite uses the original kernel function in the same boot?

Setup: kernel c6426300d8, existing Native image and original 1875 package;
no kernel/image/Native compilation. Existing Linux 7.1.8 tinyconfig plus
make -j4 vmlinux, LLVM 23.1.6 Release LLVMCore with four jobs, and npm
9.2.0 tests under node 18.19.1 (--no-coverage --jobs=4). The same three
read-only workload disks serve both phases. All three workloads start
together in each phase, first original and then split, with fresh writable
overlays and the same cgroup paths. Split publishes only for Linux and
LLVM; npm stays in its sibling cgroup on the original. Each publisher
holds the version through its child's completion and records restoration.

One boot, one original/split pair, four vCPUs, 12288 MiB (the sum of the
prior individual 2048/6144/4096 MiB guest allocations), ordinary shared host
load. This is a concurrent-workload comparison; the earlier separate
workload medians (-1.573127 s Linux, -40.947779 s LLVM, +19.159 s npm)
remain separate. Phase order and warmed caches may affect this one pair.
Every measured value and status will be reported; no decision predicate.

Host preparation on 8621168d9b: all seven generated shells parse; staged
files and three retained workload disks are present. This preparation
starts no guest and compiles nothing. Actual execution results pending.


Queued execution: 2923/trial1796036598558005871, actual kvm/VERIFY
request and live queue command checked. Start 2026-11-30 11:03:19 UTC;
16 GiB memory reference and prlimit AS 24 GiB. At selection there is one
actual QEMU process, recorded pinning and a growing host-contention trace;
no terminal receipt or exported workload timing yet. The original/split
pair is a new concurrent setup, not a repeat of the prior separate-workload
cohorts. Request and selection records are adjacent to this report.
