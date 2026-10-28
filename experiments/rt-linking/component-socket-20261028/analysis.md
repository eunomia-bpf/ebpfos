# Socket operations as a mixed component object

The existing component library and rt command bind a real socket operations
table from one object containing two verified scalar members and one native
cleanup member. The final real KVM run passes **63 checks, 27 observations,
40 observed JIT calls and four observed native cleanup calls**, and unloads the
module. Global and creator-cgroup selections affect new sockets; existing and
duplicated sockets retain their table through update, detach, process movement
and version unpin. Library and command load/list, bind, update with expected-old
comparison, stale and competing-owner refusal, pin/reopen, unlink and unload
are exercised. [Results](results.csv), [checks](checks.csv),
[observations](observations.csv), [retirement](rmmod-attempts.csv).

The fixture registers a custom protocol family and allocates actual socket and
sock objects with the normal kernel allocator. Its native release calls
sk_common_release; protocol unhashing, reference release and object destruction
remain native. That complete native member is loaded through a
component.native descriptor, counted as staged and unverified, and populated
alongside the two verified methods in the same operations map. It is the
original resident cleanup body, not a newly compiled eBPF cleanup. Four loaded
component objects produce eight verified program instances and four native
program instances pointing to one resident cleanup function. Command listing
reports staged_native=1 per version. Native fentry counters observe that shared
function once per API/command phase; overlapping native observers are not summed
or assigned to separate versions. Four temporary selected sockets are closed
while the observers are active. Other original and retained sockets close
after observation ends, so four is the observed native count, not every cleanup.

Discovery finds all three members and native table slots automatically from the
actual module IR. The loader derives the proto_ops layout from native BTF;
there is no socket-specific loader or handwritten field-offset interface.
Cold map lookup checks every selected program ID, including native cleanup,
against the catalog bindings for both newly loaded and pinned/reopened versions.
The kernel's real program-info prefixes report getsockopt at 99 JIT bytes and
136 translated bytes, shutdown at 79/88, and the native member at 0/0. These
are complete BPF program sizes, including adapters, not isolated member-body
sizes. Native 0/0 means no translated or JIT code; its resident machine code
still exists and remains unverified. [Program CSV](programs.csv).

All six guest starts succeed: a separate native-only guest has five checks/rows,
three socket replacement guests pass (55, 55 and final 63 checks), and the file
and inode regressions pass 53/58 checks, 27/32 observations and 40/46 observed
JIT calls. The first socket run keeps the native count on its first observer's
row; the final format labels shared native cleanup separately. The later run
adds actual map-membership and code-kind reads. Each run's source archive and
raw counter output remain intact. Eleven host discovery/real-ELF controls pass.
The frozen canonical discovery catalog exactly preserves functions and
components; all 3,707 old and 1,997 current frozen IR names remain, zero losses.
This is discovery retention, not a new compiler, verifier or binding census.
[Names](frozen-names.csv).

The socket image is WK's published operations/network image, built from kernel
a4e399d76e760990ca550671a94cc2a56f90f978, SHA256
`e7eb95e43348ce2970f6d50f05073765abc2fa1ea735f5ed5172a46892f74cc3`.
Its actual banner is Linux 7.1.8 #1, October 28 00:32:39 UTC. Clang/LLD are
18.1.3, pahole is 1.31, and NET, UNIX, INET, SCHED_CLASS_EXT, CGROUP_SCHED and
the operations API are enabled. It includes the published framework/callx
changes and predates the inode-owner repair. This test selects proto_ops maps;
inode-owner reservation filters for inode_operations and does not take these
sets. The inode/file regression guests use the separate repaired inode image.
Their timing and outcomes are not a causal comparison between configurations.
No RT kernel change, full compile or kernel link is made. A private source SDK
is archived from a4e399d76, configured from the network image, prepared for
external modules, and supplied with the actual vmlinux and vmlinux export table.
No use or portability claim is made for WK's prepared-build archive. The same
component-library binary serves all three profiles. [Inputs](inputs.csv),
[configuration](config.json).

Raw output remains under `results/rt-component-socket-20261028-01/`, and reusable
inputs under `/workspaces/rt-inputs/component-socket-20261028/`. Every guest has
a recorded free-memory reading of at least 6 GB before launch; each uses four
vCPUs and 2 GiB. Independent regression guests run in separate output directories.
All module preparation, native and BPF compile commands, logs, ELF objects,
catalogs, program info, native/JIT counters, CLI output, unload attempts and
physical-memory export receipts remain raw. No raw evidence is deleted.

These are custom protocol scalar fixtures: getsockopt/shutdown ignore incoming
pointer bits and return distinctive errors. They grant no pointer access or
write authority, and no Linux-source function is admitted. There is no traffic
or Unix/IPv4 protocol replacement claim. Native setup and cleanup remain native;
source/differential contracts, shared and owned types, automatic native source
build/install, nested tables, final entry/inline coverage, scheduler-class
binding and accept/socketpair inheritance remain incomplete. The canonical
catalog still reports **zero replaceable Linux components**. No check is added
to a replacement method's call path, and no performance result is claimed.
