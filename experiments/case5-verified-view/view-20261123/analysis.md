# Census-selected container-view host preparation

Question: which retained service-path definitions enter the requested
verified publication set, and which regression/reproducer functions actually
exist in the frozen isolation image?

Setup: c6426300d83284b1a41d6fc039ca20944912e017, census1802 and the committed
census1802-all-paths-definitions.csv table. The common read_tiers routine
reads every page of the matching verification/compilation publication.
Job1242/trial1795443203425477708 on9a66778c35 prepares data only, rc0,
CC/LD/AR0/0/0. No graph is regenerated, source compiled or image booted.

| Retained definition category | Count |
|---|---:|
|Retained union names|2424|
|Unique exact matched definitions|2218|
|Requested verified definitions|1368|
|Matched trusted definitions excluded|716|
|Matched unknown definitions excluded|134|
|Absent names excluded|206|
|Candidate regression/reproducer cases|6|
|Cases whose named kernel functions are in the compiled image|6|

The requested matched share is1368/2218=61.6772%. The data files preserve
every selected/excluded row and its original source/tier, the exact function
list and a request for the existing prepared loader map. No name alias or
missing verdict is guessed. This is a definition set, not1368 observed
independent live entries. Program/target/member mapping and current cohort
correspondence remain actual phobos observations.

Three regression candidates come from the kernel selftests: overlayfs
mapping device/inode, layer-FD mount parameters and the retained x86 vDSO
mremap test. Three historical public-reproducer candidates are0386 copy-up,
Dirty Pipe and Dirty COW; primary URLs and expectations are in the committed
input list and handoff. All14 function-to-case records are present in the
compiled image table. Only ovl_mmap, one of those14 records, is in the
requested1368-name set. Thus none of the six candidate cases has every
listed function covered by this partial publication set. This is a concrete
coverage limit, not an exploit-blocking result.

The existing final1976/2016 selftest archive establishes a retained
x86__test_mremap_vdso_64 executable. Overlayfs binary and public-reproducer
availability remain explicit inputs to inspect on phobos. Missing executables
or FUSE/runtime inputs stay unavailable; nothing is compiled or cloned to
fill them. Function presence alone establishes neither reproducer
compatibility nor vulnerability. The pinned overlay copy-up source already
returns EOVERFLOW for unmapped uid/gid; no vulnerable Native control is
assumed or fabricated with another kernel.

The run plan uses Native-out, AOT-out and AOT-with-container-rule arms,
keeping the same container workload and trusted nginx/PostgreSQL beside it.
The data-only existing prepare adapter selects retained objects. Existing
image-link performs the ordinary cgroup publication and records all failures,
partial entries, flags and actual runtime tiers. Its --verified-only option
is a compatibility spelling; ordinary publication uses trusted loading.
Unreplaced calls retain the image baseline, including the850 non-verified
matched definitions. Accordingly these runs can measure the partial
census-selected view's behavior/performance, while complete verified-only
execution and isolation remain open with this frozen interface. No new gate,
fallback prohibition, loader build or runtime enforcement is introduced.

The host request-selection control covers accepted, trusted, unknown,
unmatched and duplicate rows in the existing133-control item. Final host
job1245 on0080e0e9ae succeeds; the earlier132-control jobs1241/1243 also succeed. These
are host diagnostics, not guest execution or reproduced vulnerabilities.
All worker/make-n CC/LD/AR counts are0/0/0. Sources and plans are ready for
USECASE; actual publication counts, container/peer performance and reproduced
outcomes remain unmeasured. Papers and numbers.tex remain unchanged.


## Phobos three-arm execution

Data-only job2352 mapped the1368 requested definitions into one existing
loader plan. Jobs2360 Native-out,2361 AOT-out and2362 AOT-census-view each
ran the same mount/UTS/IPC namespace and overlay fixture, selected nginx and
a trusted peer nginx/PostgreSQL pair, on frozen c6426300d8 with2048MiB,
four pinned vCPUs and the existing ext4 data disk. Each arm returned zero;
overlay mount/bind, copy-up, read/write/fsync/mmap, access/mode and complete
file-byte comparisons passed. The inside arm publishes the rule before
application startup and retains cgroup placement and descendant records.
The actual inside transaction published and restored1334 entries, with
returncode/publication_error/restoration_error0 and pipeline_bugs0.
All1368 loads used trusted loading; the historical census selection does
not make this a verified-only runtime view or prove callee closure.

phobos-performance.csv contains the observed single30s service windows;
full host load/pinning/contention and application logs accompany each arm.
Selected nginx RPS:51709.47 Native-out,50690.56 AOT-out,42350.73 inside.
These are one window per arm, run under the recorded queue contention;
they are not alternating-pair causal overhead estimates. The trusted peer
and PostgreSQL measurements remain in the same table and full logs.

Only the retained mremap_vdso executable exists for the six candidate
reproducers. It returned0 in every arm but TAP explicitly SKIPs because
/proc/self/smaps is absent: it supplies no exercised regression denominator.
The two overlayfs test binaries and three historical CVE executables are
unavailable at the recorded retained paths. Basic overlay and byte behavior
passed; no vulnerability reproduction or mitigation is claimed. Native-out
is not relabeled vulnerable. Full guest outputs are in phobos-2360 through
phobos-2362; plan/origins and availability are in phobos-preparation.
The images, loader, verifier, JIT, applications and compiler were unchanged;
workers/make invocation paths compile no frozen product (CC/LD/AR0/0/0).
KOPS retains analysis ownership; these are the actual phobos inputs/results.
Paper files remain unchanged.
