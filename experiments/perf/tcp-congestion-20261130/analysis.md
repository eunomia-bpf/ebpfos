# CUBIC implementation in nginx task view

Current result (3035): six trusted CUBIC callbacks and one operations table
were published/restored, and one candidate cong_avoid hit was attributed to
a continuing nginx socket. All three service timing windows completed.
End-to-end correctness fails with4 WAIT errors and256/512 failed key checks;
all12 metric rows and prior failures are retained below. These numbers do
not establish a performance gain or verifier proof.

## Initial preparation and subsequent corrections

Initial question: compare a complete upstream CUBIC implementation under live
nginx/Redis traffic. The coordinator later selected QEMU periodic buffering
and the executable comparison uses nginx task/cgroup view; socket-owner
isolation and Redis immunity are not assumed.

The candidate is upstream v6.12 net/ipv4/tcp_cubic.c, compiled as one
component with all six algorithm callbacks and their private helper bodies.
The generic tcp_reno_undo_cwnd dependency is unchanged. The private bictcp
struct text is identical to the frozen image. The only API adaptation ports
the older two-argument TX_START event callback to the frozen one-argument
cwnd_event_tx_start entry, with matching ops/BTF names; no new hook or
runtime guard is added. Older HyStart round-detection source and writes
remain the candidate's implementation. v7.2-rc1 and v7.1 have identical
CUBIC source to the image; v6.19/v7.0 mainly differ at this callback API,
whereas v6.12 also contains the earlier HyStart round logic.

Planned workload: the existing live nginx and Redis services, one-MiB HTTP
responses and 64-KiB Redis values, 30-second image/upstream/restored windows.
Requested netem is 20 ms delay, 25 Mbit/s and 0.1% loss on the
actual guest TCP packet path; the same path and parameters serve every
window. The peer Redis sockets keep the image implementation. Every rate,
p99, error, scope observation and publication/restoration result is reported.
No direction of gain is assumed and no unchanged replay is requested.

Resource dependency: frozen guest CONFIG_NET_SCHED is unset. Workspace
unshare -n /usr/sbin/tc qdisc show returns Operation not permitted. A
coordinator-provided isolated host netem path is required before the actual
guest cohort. Source/component preparation continues independently; no
shared host interface is changed and no guest/network configuration is
silently substituted. No TCP guest has run yet.

## Prepared component and workload (2026-11-30)

Producer job2973, trial1796046238854209292, ran from
13:43:59.440766193 to13:44:12.840999555 UTC:13.400233362 seconds,
exit0. The existing producer emitted6/6 requested callbacks. Projected
source applies without fuzz; image_build=false, guest=false and
publication=false in preparation.json. Native entry ABI and original field
facts remain enabled. No kernel or image was rebuilt.

| Callback | Packaged object | Bytes |
|---|---|---:|
| cubictcp_init | object-0.o | 11376 |
| cubictcp_cwnd_event_tx_start | object-1.o | 23856 |
| cubictcp_cong_avoid | object-2.o | 55296 |
| cubictcp_recalc_ssthresh | object-3.o | 24008 |
| cubictcp_state | object-4.o | 10832 |
| cubictcp_acked | object-5.o | 29480 |

Total object bytes154848. readelf undefined symbols contain only shared
configuration/data (hystart settings, initial_ssthresh, jiffies_64,
cube_factor, cube_rtt_scale, tcp_friendliness, beta_scale, beta and
fast_convergence) and generic tcp_slow_start/tcp_cong_avoid_ai. No private
CUBIC algorithm body is imported from the image. This host inspection is
not a verifier verdict or evidence of executed socket selection.

The existing tools.eval.workloads.network runner accepts this config and
uses one nginx process tree in nginx-selected, Redis in the default scope,
and the existing --cgroup/--objects publication path. Eight continuing
HTTP clients and four Redis SET plus four GET clients retain connection
identity/data checks. GET responses exercise guest outbound TCP too;
64 read keys per reader bound setup data to16 MiB. Redis SET values include
the existing sequence prefix in addition to the65536-byte payload. Both
NICs' HTTP flows reach the same scoped nginx service.

The first30 seconds after clients start form the image window. The next
30-second measurement begins at the host-received live notification;
release follows that measurement without an additional hold in this mode.
The restored window lasts approximately30 seconds after the host-received
rollback event. All raw request timestamps remain retained, including
transition traffic and late completions. congestion-windows.csv reports
nginx, combined Redis, and separate SET/GET rates/p99, using request issue
time and the actual denominator. Connection errors are explicitly lifetime
counts rather than invented per-window attribution. Serial receipt times
are not exact kernel switch instants. Ordering/cache/contention effects
remain part of this single boot. Publication receipts and cgroup membership
alone will not establish executed per-socket selection.

Host dry runs of the unchanged-default and bulk/scoped launch scripts pass
busybox sh -n (8598/8791 bytes). Bulk payload, one nginx cgroup, --objects,
and immediate post-measurement release are present in the generated script.
A reducer check produces12 rows, retains a34-second response issued inside
the candidate window, counts both Redis operations and uses30-second rate
denominators. These are host diagnostics:0 TCP guest runs,0 throughput or
p99 measurements. Raw preparation and dry scripts are under
/workspaces/store/trees/edit-loop-native/raw/tcp-cubic-v6.12-20261130/.

The remaining resource dependency is actual packet-path netem. QEMU's
current usernet forwarding terminates TCP; shaping only host-forwarded
loopback connections does not establish20 ms on guest TCP acknowledgements.
The coordinator must supply an isolated actual guest-packet shaping path
and its parameters (for example, an established TAP path). Integrate that
transport in the existing runner, observe qdisc statistics and guest TCP
RTT/algorithm selection, then run the one4-vCPU/4096-MiB cohort. Do not
interpret this prepared usernet dry script as an executed netem experiment.

## Coordinator packet-path decision and current plan (14:30 UTC)

RQ2 verbatim: 整个子系统能在应用运行时换成另一个上游实现并回滚吗？带来什么差别、代价？
RQ3 connection: 两个进程能在同一个内核上同时跑不同组合吗？粒度能到文件、请求吗？
This supporting experiment tests whether the complete six-callback v6.12
CUBIC implementation can replace the image implementation for nginx sockets
under delayed ACK traffic while Redis keeps the image implementation. The
uncertainty is whole-algorithm execution and service-specific performance,
not compilation. Existing scheduler/driver results cannot answer this TCP
algorithm comparison. The image is the current-practice baseline in the
same boot; restored-image is the rollback control. A gain, cost or mixed
result bounds the tested implementation/services; a crash, missing executed
scope observation or indistinguishable mechanism stays explicit and does
not become a thesis-wide judgment. No result is removed by a direction test.

The coordinator replaces the earlier requested tc/netem resource with
QEMU's own filter-buffer, queue=all, between each guest NIC and usernet.
This is periodic buffering, not netem's constant delay/rate/loss model.
Official QEMU documentation/source describe the interval in microseconds
and periodic flush; unsent queued packets can be dropped. Record the actual
QEMU version and guest-observed RTT, without claiming25Mbit/s or0.1% loss.
Sources: https://www.qemu.org/docs/master/system/invocation.html and
https://gitlab.com/qemu-project/qemu/-/blob/master/net/filter-buffer.c.

Real preflight: one4-vCPU/4096-MiB frozen Native guest, using the shared
QEMU argument path and standard QMP client. Set/read back interval5000,
10000 and20000us through QOM, and run guest busybox ping to the usernet
gateway20 times per setting; retain each sample, packet counts, exit code
and RTT summaries. This is setup evidence, not an application result. Use
the requested20000us setting for the cohort, reporting the calibration
rather than treating the requested interval as an RTT guarantee.

Cohort command after preflight:

```sh
python3 -m tools.eval.workloads.network \
  --tree /workspaces/store/trees/edit-loop-native \
  --applications /workspaces/store/apps/static \
  --run tcp-cubic-v6.12-buffer20-20261130 --image native \
  --guest-vcpus 4 --memory-mib 4096 \
  --package /workspaces/store/trees/edit-loop-native/raw/tcp-cubic-v6.12-20261130/package \
  --congestion-config experiments/perf/tcp-congestion-20261130/config.json \
  --filter-buffer-us 20000 --measured-window --switch-rounds 1 --rules 1 \
  --switch-wait 30 --switch-hold 30 --seconds 30 --capture-loader
```

Raw calibration and
cohort outputs use the existing raw/driver-upgrade run directories. Host
syntax/QEMU option dry checks precede queued guests. One cohort, no unchanged
replay; payloads, continuity checks and issue-time metric definitions above
stay fixed. Report every service/window and all publication/restoration
errors. Periodic batching, serial phase boundaries, ordering/cache and
shared-host contention remain limitations. A fresh plan review precedes the
preflight; a fresh result review follows the completed cohort. Paper files
stay paused; hand off this report for evaluation-index updates.

First RTT preflight job2997 reaches the first TCP_DELAY_SET marker but has
0 QOM-setting records and0 completed RTT cells. Named runner defect: the
shared guest callback delivers serial byte chunks, while calibration
incorrectly treated each chunk as one line. Retain that attempt. The fix
accumulates chunks, recognizes complete marker lines and handles each
requested setting once; ping exit statuses are retained even on failure.
The revised shell dry run passes before the second preflight. This repairs
the measurement path; it does not change the three requested intervals.

## RTT results and component-table preparation

Job2997 exited1 after185.561461887s: first control marker1, QOM settings0,
RTT cells0, application measurements0. Raw failure is retained. The named
chunk/line callback repair is commitd3bec3453a. Job3000 completed0 in
10.483148745s, one4-vCPU4096-MiB KVM boot, QEMU8.2.2
(Debian1:8.2.2+ds-0ubuntu1.18). QOM readbacks match5000/10000/20000us.

| Buffer interval us | Sent/received | Mean RTT ms | Min ms | Max/p99 ms | Exit |
|---:|---:|---:|---:|---:|---:|
| 5000 | 20/20 | 3.82305 | 0.651 | 10.052 | 0 |
| 10000 | 20/20 | 7.1886 | 0.582 | 10.542 | 0 |
| 20000 | 20/20 | 13.94275 | 8.345 | 19.635 | 0 |

Samples and reports live under raw/driver-upgrade/tcp-buffer-calibration-r2-20261130;
rtt-calibration.csv records every cell. These are gateway ICMP RTTs, not
loaded-service TCP RTTs, throughput or a claim of constant20ms delay.

Discovery job3002 uses retained original CUBIC TU and the frozen Native
through existing Components.discover; it finds operations:cubictcp with
6 members,6 automatic field bindings,0 text entry bindings. Full discovery
contains20304 components/101415550bytes; only this selected compiler record
is copied here. Metadata preparation job3004 feeds the already-emitted
objects and compiler component through existing compiled_entry_records and
image.prepare. The resulting package-operations has6 table entries and
6 operations rows (442bytes), without re-emitting algorithm code. It
replaces the earlier text-only package in config. This is complete table
packaging evidence, not socket execution or verification.

Frozen configuration is PTVIEW=y/AUTOBIND=y, PLT unset. The initial review's
PLT example is superseded by direct frozen Native disassembly: TCP assign
stores the original table; TCP init loads sk+0x470, callback ops+0x90, calls
indirectly; inspected inet_create/sk_alloc/tcp_init_sock show no generic
operations-owner resolver. Object-only policy excludes zero-object task
resolution. The missing evidence is how ordinary existing service sockets
acquire the candidate operations map. No application timing is attributed
to CUBIC until this path is established. No manual socket hook, kernel
option, image rebuild or synthetic performance result was added.

Assigned BBR preparation proceeds through the same existing Source producer.
The frozen tree contains upstream net/ipv4/tcp_bbr.c with9 callbacks,
but no BBR object recipe or configured image implementation. Job3007 reuses
the existing CUBIC TU compile flags with the source overridden to BBR and
requests all9 callbacks. It changes no Kconfig/image and claims no Native
BBR entry or private-state compatibility. Its actual output/error is
reported separately; live BBR also needs new-state initialization and the
same unresolved socket owner path. Existing CUBIC state cannot simply be
reinterpreted as BBR state. The independently assigned scheduler feature
can run without this TCP lifecycle dependency.

BBR job3007 completed0 in8.396773995s: all9 requested callbacks compiled,
9 standalone entries,266208 unbound object bytes. All entries have
text_target=false because BBR is absent from the image. This establishes
source emission, not a resident target, table binding, load or socket run.
The nine names/source/recipe are in bbr-config.json. Original unchecked
field facts were not inherited for this unconfigured algorithm.

The BBR table-interface port renames only tcp_bbr_cong_ops and its two
registration references to cubictcp, the existing image table identity;
no algorithm/helper body changes. This permits the existing compiler to
discover the proposed operations slots against that known interface.
The next preparation applies bbr-table-port.patch through source_projection,
uses the existing Source producer without original-field authority, then
normal target binding/image preparation. It neither adds a socket hook nor
claims the still-missing lifecycle/state transition is implemented.

## Task-view plan deviation before the CUBIC cohort

The object-only condition was a lane choice, not a coordinator-required CLI.
Use the existing nginx task/cgroup view with the complete six-field table.
The final plan review finds this bounded comparison executable and useful:
it measures real service rates under that policy without claiming all
sockets are owner-bound or Redis immune to current-task/softirq effects.
Report observed leakage; unsampled cases stay unknown. No manual hook,
kernel change or another baseline is required.

Keep the same three30s windows, continuous connections, payload/data checks
and20000us buffer. Add --witness --witness-function cubictcp_cong_avoid to
the recorded command. The existing post-timed hardware observer reads RDI
and its context pointee and records socket family/local/peer ports. Image
BTF (including anonymous unions) gives dport12, num14, family16 bytes;
these observed offsets are retained in config for this frozen image. This
proves only an observed callback/socket, not all six callbacks or ownership.

Before allowing this observation, each sequential client completes requests
issued before measurement end, or terminates with a retained error. No
primary request is therefore delayed by the stopped-CPU observation. All
raw samples/errors remain; exact drain/observer/rollback times are retained.
This CUBIC task-view execution does not solve BBR initialization: BBR remains
prepared/unexecuted because CUBIC private bytes cannot become BBR state.

BBR complete-table job3010 completed0 in20.338909301s. Through the existing
projection/Source/target-binding/component discovery APIs it emitted9
callback programs and a17-member compiler component, with9 table bindings
and9 operations rows (414bytes); bound objects total266552bytes. The only
ELF undefined names are shared __SCT__WARN_trap, get_random_u8, jiffies_64
and minmax_running_max; no private BBR body is imported from the image.
All upstream private algorithm bodies belong to this Source component.
Original unchecked field facts remain disabled. No verifier verdict, kernel
build, socket execution or performance comparison is implied.

Next real load preflight: in one4-vCPU4096-MiB frozen guest, stage the existing
image-link and this package, publish its operations map into an empty
cgroup, run busybox true in the root cgroup, restore and retain full load/
publication receipts. This tests new nonresident callbacks/table admission
without executing BBR on CUBIC state. It is a dependency of the requested
BBR comparison; the comparison still needs valid fresh-state/socket scope.
No application metric is claimed from that load preflight.

## First application/load attempts: every retained observation

CUBIC cohort3017 exited1 after170.217014345s. All three requested timing
windows and12 operation rows are retained; the requested-upstream label
records intent, not successful substitution. Main rows:

| Requested phase | nginx RPS | nginx p99 ms | Redis combined ops/s | Redis p99 ms |
|---|---:|---:|---:|---:|
| image | 19.466666667 | 719.396532 | 113.8 | 108.346433 |
| requested upstream | 19.8 | 435.701306 | 118.4 | 73.291100 |
| restored | 19.728074661 | 413.902747 | 118.868314723 | 71.770668 |

HTTP continuity errors0. Redis has4 WAIT acknowledgement failures and256
writer-key mismatches among512 checked keys, with replication sync deltas0.
The full error/key lists stay in compressed host-results; error counts are
whole-connection lifetime and cannot be attributed to each timing window.
CUBIC loaded6trusted/0verified programs, but operations population=-22,
root/map IDs0, linked/restored0. No candidate hardware hit. No measured
algorithm replacement or benefit follows from these three rows. Inventory
function_counts.verified=6 is not the actual trusted execution tier.

BBR load-only3018 worker exits0 in4.455794021s, but controller=1 and
transaction return=-22. All9 programs load trusted/0verified; root/map0,
population=-22, linked/restored0. No BBR code/socket/performance claim.
Worker success alone does not mean publication. All receipts are retained.

Fresh independent review recomputed12/12 phase rows exactly, and confirmed
primary drain10526422.783140052 before witness arming10526422.974984005.
It identified the named packaging defect: both metadata-only packages have
zero actual operations maps (CUBIC0/6 objects, BBR0/9). TSV annotations do
not emit .maps/__ops_*; image_link never prepares the table root/fd, then
root0 slot lookup returns EINVAL. This repairs the earlier interpretation
of table-preparation success while preserving all its output counts.

Repair3020 uses the existing full image_source.compile_components and
native-component packager on retained lowered units, then normal target
binding and image.prepare. It does not change algorithm C, the kernel,
verifier, clients, metrics or thresholds. Verify map emission/load before
the next application attempt. This is a named packaging bug, not an
unchanged replay; all earlier failed rows remain alongside it.

The runner also prematurely raised on workload failure before writing the
transaction summary. network_report now writes that summary before exit1;
--report-only recomputes it from retained host/guest records with no guest.
This retained-data invocation reports passed=false and upgrade_executed=false,
keeping correctness and table errors visible. Timing CSV/latency files are
unchanged; no correctness condition was weakened or deadline increased.

## Full-map correction and queued load checks (2026-11-30)

Job3020 ended1 in2.936769008s with distinct outcomes: CUBIC6 entries,
6 operations rows,0 native/producer failures; BBR0 entries with1 compose
failure (missing member unit bbr_check_probe_rtt_done). Prior9-callback
units omitted8 private component members needed by the full linker.
CUBIC now has1 object/122264bytes and a real .maps/__ops_cubictcp map.

Job3026 sends all17 BBR members through the same Source producer, then
existing full component/linker/packager/binding APIs. It ended0 in
11.117079924s:9 callback entries,17 members,9 operations rows,0 native
or producer failures. One bound object331576bytes has1 actual operations
map. No algorithm body, Native image, verifier or budget changed; no original
unchecked field authority was introduced. All earlier metadata-only/failing
results remain in this record. composition-results.json preserves both
3020 arms and3026.

Targeted4-vCPU4096-MiB load/publish/restore checks are queued:3025 CUBIC,
3027 BBR. Both publish into empty cgroups without executing the algorithm
on sockets. Dry scripts pass shell syntax and6 file paths each (2205/2201
bytes). Runtime loaded tier, populated root/map and link/restore counts
remain unknown until the actual receipts arrive. No new timed cohort yet.

BBR semantic activation also needs more than map preparation. Frozen
operations.c:228-231 inherits each original callback when its supplied FD
is0. Thus the9-field BBR overlay alone retains original CUBIC cong_avoid/
pkts_acked; the latter must not mutate BBR private state. Fresh initialization,
correct obsolete-slot semantics and actual socket binding remain explicit
requirements before any BBR execution claim. No CUBIC state is reinterpreted
as BBR, and no ad hoc socket hook/state shortcut has been added.

## Permission-dispatch diagnosis and approved bootstrap

Correct-map load3025 CUBIC: controller1/transaction-1,0 programs,0 linked/
restored,6 pipeline-bug inventory entries. BBR3027: controller1/transaction-1,
0 loaded/linked/restored,17 pipeline-bug inventory entries. These are map
creation failures, not verifier refusals. CUBIC trace3029 confirms
BPF_MAP_CREATE(type35,key4,value192,max_entries1,typeID105828,VAR77704)
returnsEPERM despite CAP_BPF/SYS_ADMIN/SYS_RAWIO present and seccomp0.

An initial host diagnosis incorrectly counted enum lines and called the
number37. Two deprecated aliases do not increment values. Actual
clang++-18 against the frozen UAPI returns OPERATIONS35/ARENA33, recorded
in uapi-enum-check.json. Standard helper refresh3030 completed0 and CUBIC
recomposition3031 completed0 with6 entries/6 rows, but correctly still35;
no ABI defect was demonstrated and no source change followed that claim.
Both diagnostic outputs remain recorded.

The exact frozen source issue is map_create's privileged map-type switch:
OPERATIONS is missing, falling into unsupported/EPERM before map_alloc.
This already has an approved1963 single-component repair and existing
with_map_create_version wrapper (see uc1-specialized/map-create-20261122).
Reuse its Native package, changing no kernel image/verifier or permissions
beyond the already-approved supported-type dispatch.

3034 real4-vCPU4096-MiB load with that repair held through VM lifetime:
controller0/transaction0,6trusted/0verified, operations populatedtrue,
VAR77704/map5, linked/restored1/1, publication/restoration/pipeline errors0.
This is dependency/publication evidence, not socket execution. The next
CUBIC timing uses --bootstrap-package with the approved Native package,
which remains constant through image/requested-upstream/restored windows.
Same payloads,20ms buffering,30s windows, data checks/deadlines and untimed
post-drain witness; prior3017 failed rows are retained. The exact named
repair is full map packaging plus the omitted approved L1 bootstrap.

BBR line is reported to coordinator after three distinct blockers:
3018 no operations map -> population-22;3020 missing private member units;
3027 full-map creationEPERM. No new BBR run is added after that sequence.
The shared permission diagnosis does not solve BBR fresh-state/socket
binding or obsolete CUBIC callback inheritance. Those remain necessary
before a BBR performance experiment.

## Repaired CUBIC cohort3035 (all observations)

Job3035 exits1 after162.406202155s because the unchanged replication/data
contract fails; all3 measured windows and12 operation rows complete and
remain in results-3035.csv. One4-vCPU4096-MiB KVM boot uses the same20ms
periodic buffer, payloads, commands and30s issue-time windows as3017, after
the named package/bootstrap fixes. The approved map_create repair is held
through all phases:1trusted program,1 global entry linked, restored0 because
the link stays alive until VM shutdown. Image-CUBIC itself is the baseline.

| Phase | nginx RPS | nginx p99 ms | Redis combined ops/s | Redis p99 ms |
|---|---:|---:|---:|---:|
| image-CUBIC | 19.7 | 608.677301 | 116.533333333 | 111.078278 |
| v6.12 in nginx task view | 19.366666667 | 709.923847 | 116.2 | 113.174161 |
| restored image-CUBIC | 19.758939697 | 458.124660 | 118.586958483 | 74.040185 |

The CSV also retains separate Redis SET/GET counts, rates/p99 and actual
restored duration30.011731859s; all primary rates use issue-time assignment,
retaining late completions. No direction/ratio rule removes any row.

Actual candidate receipt:6trusted/0verified programs;6 text entries plus
1 operations map linked/restored6/6 and1/1; transaction0 and publication,
restoration/refusal/pipeline errors0. Bootstrap is separate. Inventory
function_counts.verified is not the executed tier; trusted/compat isolation
is not verification. Hardware observation after primary drain hits the
candidate cubictcp_cong_avoid with task_comm=nginx and an AF_INET socket,
local port8080/peer58614. This demonstrates that callback on an nginx socket;
it does not prove all6 callbacks, all sockets, or immunity of Redis/softirq
processing under this task-view policy. The alternate RDI-pointee probe
fails to decode and remains a diagnostic error, not a second socket hit.

HTTP continuity/payload errors0. Redis reports4 WAIT acknowledgement
failures and256 mismatched writer keys among512 checked keys. These are
whole-connection-lifetime results and are not attributed to individual
windows. Replication full/partial sync deltas0, link remains up, but this
does not establish that final writes reached the replica. Do not describe
this run as passing the end-to-end data contract. Source/body activation,
all measured service responses and the functional failures are separate.

Fixed phase order, startup/cache effects, delayed batching and shared host
remain in the comparison. Host load1 max1.72,128 samples over145.521600485s.
One candidate socket hit is engagement evidence, not semantic equivalence or
an isolated causal performance gain. Both nginx and Redis rates/p99 and the
restored arm remain beside the failed3017 arm. No unchanged replay is run.
Fresh independent raw-data/transaction/witness review follows in the record.

Independent3035 review recomputes all12 rows exactly and associates the
observed socket with selected HTTP worker2 (nginx PID115,program61).
Last primary completion10530058.957990885 precedes drain10530058.959174728
and witness start10530059.216713317/hit10530059.382895380. Each phase keeps
8 HTTP and8 Redis late completions. Mismatched-key reporting combines
master-or-replica mismatch:256 writer keys fail the end-to-end check while
256 read keys pass, without retained per-end values. Do not attribute all
mismatches solely to the replica. WAIT failures occur after the restored
window, but remain lifetime errors rather than per-phase labels.

Relative to first image window, candidate nginx RPS-1.692047377%, p99
+16.633862612%; Redis combined RPS-0.286041190%, p99+1.886852261%. Restored
p99 is lower than both earlier arms. Fixed order and the failing workload
contract prevent isolated causal/superiority claims. The useful bounded
result is actual component replacement/execution/rollback, all service
observations, and explicit end-to-end failure. No unchanged replay follows.

## BBR socket initialization route (16:30)

The coordinator replaced the old table-overlay route with a version of tcp_init_congestion_control that chooses the component-owned upstream BBR table by the socket cgroup. All 17 BBR bodies plus the initialization function are retained; only the initialization entry is a Native publication target. The table and every code/storage owner remain live until VM shutdown. Each measured phase opens fresh connections; nginx starts inside nginx-selected before creating its listeners, while Redis stays outside. The image and the 20 ms periodic NIC filters are unchanged. An independent plan review requested actual accepted-socket algorithm evidence for both services and confirmed that retaining owners through shutdown covers asynchronous retirement. The function can also be called during explicit algorithm reinitialization; this workload requests no such switch.

Producer3046 returned1 before compilation: direct script execution omitted the repository from Python import search (ModuleNotFoundError runtime). The corrected module invocation is a named launch fix, with the failed request and receipt retained.

Producer3048 returned1 before compilation because the extraction expected an EXPORT_SYMBOL_GPL line absent from this frozen source. Extraction now ends at the actual function closing brace; upstream body retained verbatim. Both preparation launch failures remain recorded; neither loaded a component or ran a TCP oracle.

Producer3049 returned1 at the first C frontend in1.929 s: sock_cgroup_ptr is not declared. This is the first compilation attempt, after the two launch/extraction failures above. The frozen configuration omits CONFIG_SOCK_CGROUP_DATA (CGROUP_BPF/NET_PRIO/NET_CLASSID all unset). Native BTF confirms sock_cgroup_data has size0 and0members. Its alloc/clone/free inline bodies are empty, so no creating-socket cgroup was stored. A task-cgroup test at TCP init would select RX softirq context rather than the creating socket, and a port predicate would change the requested scope. Neither substitution was made. Implementing this exact route requires a coordinator decision on a creation-time owner source under the frozen-image/no-manual-hook rules; no guest run was submitted. socket-cgroup-config.json records the actual Native layout. The existing standalone17-member BBR object remains available, and the new preparation script records the requested18-member candidate.

A read-only follow-up examined existing CONFIG_MEMCG=y as a possible retained owner. Fresh independent review found the ordinary TCP ordering does not support it: sk_clone_lock explicitly clears child sk_memcg (sock.c2543-2545), inet_csk_clone_lock does not inherit it, and __inet_accept assigns memcg only at application accept (af_inet.c761-765), after tcp_init_transfer/tcp_init_congestion_control (tcp_input.c6723-6726). mem_cgroup_sk_inherit is used by MPTCP, not ordinary TCP here. This alternative was not compiled, published or timed; no memory controller or kernel setting changed. The actual creating-socket owner source at the required init entry still needs a coordinator route.

## 17:30 socket-id map route: current Native recheck

The new coordinator route requests a global tcp_init_congestion_control
version comparing the socket cgroup ID with a map-provided nginx cgroup ID.
Rechecked the actual Native ELF and current configuration before another
producer or guest run. Kernel remains c6426300d83284b1a41d6fc039ca20944912e017.
Native BTF struct sock is type104295,size728; its named sk_cgrp_data member
is at bit5056/byte632 and references type104307. That sock_cgroup_data type
has size0 and0members. It contains neither a pointer nor an ID. The current
Native/config SHA256 values and complete selected BTF rows are retained in
socket-cgroup-config.json under coordinator_1730_recheck.

CONFIG_SOCK_CGROUP_DATA is absent, with CGROUP_BPF/NET_PRIO/NET_CLASSID off.
The upstream source supports a cgroup pointer only inside that conditional;
the compiled alternative is an empty struct (cgroup-defs.h971-976), and
cgroup_sk_alloc/clone/free are empty (cgroup.h850-854). The call at
sock.c2548 therefore stores/inherits no owner. Reading byte632 as though
it were a pointer would read a different field; enabling a macro only in
the candidate would not extend existing Native socket objects. No such
layout substitution was attempted. The earlier ordinary-TCP memcg ordering
audit also remains: clone clears it, accept populates it after this init.

A target-ID map supplies the comparison right-hand side, but cannot
recover the absent socket-side owner. Thus this is the same missing data
prerequisite under the current frozen image, despite the new map-driven
policy selection.0 new producer jobs,0 BBR loads and0 timed guest runs were
submitted for this recheck. No socket hook, owner registry, task/port scope
substitute, verifier change or image rebuild was introduced. The exact
route needs a coordinator decision on an available owner source or the
frozen-image boundary. Existing CUBIC and scheduler results remain published.

## 19:25 route: socket local port

The coordinator now explicitly authorizes matching the socket local TCP port
instead of the absent creating-cgroup field. Publish tcp_init_congestion_control
globally; compare inet_sport in network byte order with the component's
map-backed target8080. A matching new socket gets a fresh component-owned
upstream BBR table and its init; all others follow the original body. Redis
6379 stays outside. This is a port policy, not cgroup ownership isolation.
No cubictcp table alias or inherited callbacks. The original init remainder
is unchanged; this workload requests no algorithm reinitialization.

The component is prepared as the frozen BBR TU plus this initialization entry,
18bodies with Native C ABI. const-volatile target port must remain an actual
BPF data map read (verify emitted object; no constant-fold or Native auxiliary
allocation claim). The ops table and9callable callbacks use the existing
Source storage/initializer path. All program/data owners remain until VM
shutdown, covering connection-close asynchronous work. No Native/image/kernel
rebuild, verifier relaxation or new socket hook.

Reuse3035 payloads/services/4vCPU4GiB andboth20msQEMUperiodicbuffers. Three
30s windows use new HTTP/Redis connections per phase, image/BBRport/restored.
All8HTTP,4SET,4GET payload/key/replication/WAIT checks andallerrors retained.
Actual service algorithm/entry evidence is separate from publication and
inventory tier; no complete socket-isolation proof. Fixed order,sharedhost,
startup,per-phase connections andlatecompletions constrain interpretation.
Host dry andfinite real preflight precede one formal cohort; no other-kernel
baseline andno repeat of a finished scheduler cohort. A throughput/tail gain,
cost,mixed orflat result is reported withits numbers. Fresh plan review in
progress. The new device I/O scheduler task follows this BBR experiment.

The fresh-socket adapter now creates16measured clients independently per
phase and retains each phase's warmup,payload,identity,SET/GET/WAIT andfinal
key checks. Window timing starts after that phase's connection barrier;
rollback marker and restored measurement start remain separate. Raw arrays
are under phase-*; earlier continuous mode remains unchanged by default.
Cold/transition/WAIT periods stay outside primary denominators, not out of
error reporting. Fresh timeline bins use raw completion stamps and actual
phase spans. The legacy aggregate late_completions remains explicitly
labelled as initial-start+seconds (including later phases); primary window
rows now give their own issue-window completions_after_end.

Global publication reuses retained-command/whole-version FD handoff before
live readiness. All loader-owned programs, including Source allocation,
remain in the existing holder until VMshutdown while entry links restore
normally. No new lifetime framework. Untimed keepalive probes follow timing;
read-only pidfd_getfd/TCP_CONGESTION snapshots distinguish accepted sockets
from listeners for nginx/Redis. bbr_main instruction observation also reads
ops pointer/name at Native BTF offsets1136/96. Snapshot rc0 alone is not
algorithm evidence: inspect errors and accepted rows with peers. No new
kernel check,policy cache orworkload acceptance threshold.

Native has resident tcp_init_congestion_control ffffffff8175a790,size79.
Host dry-run parsed9755-byte shell with global scope,holder andobserver;
Python syntax andobserver source compilation pass. Fresh implementation
review confirmed window/WAIT/key-merge/global-scope/lifetime behavior and
reasonable code size (no test/framework growth), andidentified the legacy
timeline/late-count semantics corrected above. Actual component maps,
callbacks andguest behavior remain to inspect after queued producer3092;
these are setup facts, not BBR performance. No new kernel baseline is run.

Before any newguest, the executable command now explicitly sets --guest-vcpus4 --memory-mib4096. The config shape fields alone do not set CLI defaults (memory defaults2048); this host configuration mismatch was caught before execution. Updated host dry-run passes. No guest rerun or changed measurement contract. Final narrow review confirms corrected timeline labels/per-window late counts with no remaining implementation blocker.

Producer3092 completed0 in20.480597709s.18retained unit rows (all18requested bodies)
compile without errors. Discovery retains two tcp_init groups:the complete
18-body candidate is unbound;the original Native-only holder has no source
body in this appended BBR TU. Both raw groups remain in selected.json. No
candidate was loaded and no BBR execution is inferred from this metadata.

Use the existing explicit entry_bindings input for the coordinator-named
Native tcp_init_congestion_control target. The candidate's C prototype is
from frozen tcp.h,its Native ABI was prepared,andthe actual resident symbol
is ffffffff8175a790,size79. bbr-port-component.json records this explicit
binding origin;original discovery diagnostics,includingreplaceablefalse and
unbound_entries,remain visible. No debug source rename,identity/proof claim
or original unchecked field facts. The whole18-member closure andnative
storage package use shared image_source.compile_components;no Cubic table
binding. Actual target binding/load/dispatch andport map stillrequire guest
evidence. No new verifier or source-matching admission rule is introduced.

Composition3107 completed0 in1.932704175s: one tcp_init_congestion_control
text target with all18members,0Native-fallback entries and0producer failures.
The2502664-byte unbound ELF keeps target port bytes1f90 in .rodata with an
executable relocation in tcp_init_congestion_control (offset16); this is a
global-data map input, not a folded port constant or Native auxiliary export.
The Source export is one192-byte tcp_bbr_cong_ops named bbr,9deferred callback
pointer initializers;owner,cong_avoid andpkts_acked are zero. Raw observation
records include the callback names/offsets. Binding3118 completed0 in
1.654940179s,retains one18-member target,operations_bindings[],and a constant
pool. Bound ELF observations are retained separately. Neither artifact proves
guest map creation,callback execution orverification tier. Package3122 is
queued after3118;no duplicate submission and0BBRguest runs so far.

Package3122 completed0 in0.430358100s via the existing runtime.link.image
command. Its image.tsv has one tcp_init_congestion_control auto-tier entry;
operations.tsv is empty. All6package files exist. The actual-package host
dry-run and3s-per-phase preflight command both parse with busybox sh -n.
The preflight keeps4vCPU/4096MiB,two20000usNICbuffers,newphaseconnections,
existing lifetime holder,socket snapshot andbbr_mainwitness. The executable
preflight command is retained in bbr-port-config.json. This is a finite
activation diagnostic before the one30s-per-phase cohort;0BBRguest results
yet. Earlier35dde95dc6 is now an ancestor of origin/main;its push completed
through the concurrent shared checkout,so no duplicate commit was made.

## BBR port activation preflight3135

Real4-vCPU4096MiBKVM completed in69.827367623s,queue return0 andworkload
passedtrue, but upgrade_executedfalse. The transaction returned-2 before
publication:0/1entry linked,0restored,final loaded-program counts0trusted/
0verified. Loader log identifies the failure as Source initializer unresolved
symbol bbr_main. A transient tcp_init trusted program53 andcoldSourceinit
loaded,then closed during failure cleanup;neither was published. The log's
no-resident-target diagnostic is not the returned failure cause. Callback
programs required only by deferred native table initializers were not exposed
as entries:the input catalog lists only tcp_init in entry_points.

The two accepted nginx8080 probes andthreeRedis6379 connections allreport
CUBIC,snapshot errors0. No bbr_mainwitness orretained-versionhandoff completed.
Port2-bytearraymapcreation/update/freeze succeeded;this doesnot prove an
executed predicate. Allthreewindowlabelsbelow are the requested timeline,
with image CUBIC throughout. None is a measured BBR effect. The report's
passedtrue covers business integrity only anddoesnot establish publication.

|phase|operation|requests/s|p99ms|errors|
|---|---|---:|---:|---:|
|image|nginx|18.666666666666668|857.170402|0|
|image|redis|95.0|677.103572|0|
|image|redis-set|45.333333333333336|677.906109|0|
|image|redis-get|49.666666666666664|525.088532|0|
|upstream-nginx|nginx|21.333333333333332|442.930747|0|
|upstream-nginx|redis|112.0|211.011003|0|
|upstream-nginx|redis-set|53.333333333333336|211.176807|0|
|upstream-nginx|redis-get|58.666666666666664|90.986676|0|
|restored-image|nginx|21.333333333333332|437.413353|0|
|restored-image|redis|116.0|212.319322|0|
|restored-image|redis-set|56.0|212.874213|0|
|restored-image|redis-get|60.0|86.074093|0|

All12rows remain in results-3135.csv;requests,actual3sdenominators andlate
completions remain there. Business checks:424keychecks,0mismatch,0HTTP
continuityfailures,0requesterrors,0replicationresyncdelta,0probeerrors. Legacy
late_completions828includeslaterphases;per-windowlatecountsare8aggregate
and4perSET/GET. This finite activation diagnostic is retained in full.
Next inspect the existing load-only callable interface for the nine emitted
Source callback initializers;noimage,verifier,budget orkernelchange. Formal
30sphases have not run.

Named3135activation fix:export the nine Source pointer-initializer functions
as load-only callable entries through existing catalog.entry_points. Names
come from the emitted .BPF.native_initializers,not Native/Cubic slot aliases.
The catalog keeps only tcp_init_congestion_control in entry_bindings,so the
existing compiled_entry_records marks the other9as text_targetfalse. Same
18-memberSource component,data allocation,andexisting producer/loader. No
runtime/kernel/compilerchange. New raw composition-callables output retains
the original3135 package andallfailure artifacts. The same Native image and
compiler remain frozen. Updated3scommand hostdry passes;independent plan
follow-up reviews the load-only interface andlifetime before realactivation.

Composition3138 failed1 in0.492634865s before compilation: shared
Components.write references ExitStack while its import was removed by current
foreign cleanup edits. No compiled entries,publication orguest attempt
resulted. Request,receipt andfulltraceback retained. The shared path is
foreign-dirty;not modified by VERIFY. Sent the actualfailure to the RENAME
lane owning the active cleanup. Resume the existing producer after its fix,
without a monkeypatch ornewtoolchain. Independent review confirms the10-root/
1Native-binding input;its minorprivate-membersoverlap is now synchronized.
This is a host producer failure,not another TCP oracle run.

## Bounded bbr task, 2026-12-01

Shared ExitStack import restored by coordinator. Resumed composition3143
completed0in1.961949178s with10loadentries/1texttarget/9load-onlycallbacks,
0Nativefallbackand0producerfailures. Binding3144completed0in1.726917858s;
package3146completed0in0.431408452s. Allthreeuseexistingproducerandfrozen
Native/compiler.3135failedaftertransientJITloadatdeferredpointerresolution,
notaverifierrefusalorpublicationpolicy;the10-entryinputcorrectsthatcause.

To record measured connections rather than only untimed probes,eachfresh
phasebarriersendsaphase-readynotificationonceallsocketsarewarmedup. Existing
serialcommandlooprunstheread-onlypidfd/TCP_CONGESTIONsnapshotandretainsits
JSON+rcperphase. HostRedisrowsnowretainlocalendpointsasHTTPalreadydoes.
No connectionpause,additionalpayload,algorithmsettingorwindowlengthchange;
snapshotCPUworkmayoverlapwindowstartandiscommonacrossphases. Pythonand
embeddedobservercompile,andactualpackagehostdrypasses. The first host-only
observer-check command omitted __file__ while executing module text;using
ast literal extraction corrected that check without product changes.
Actualguestcoverageanderrorswillbereportedwithoutadmissionthresholds.

### Activation preflight3148

Real4-vCPU4096MiBKVMcompleted0in127.276998271s. Final result
upgrade_executedtrue;transaction0,entrypublished1/1andrestored1/1,
10actualtrustedprograms/0verified,0refused/pipelinebugs. Inventory
function_counts.verified18doesnotestablishverification:execution_tieris
trustedandtheloaderlogsayssafetyproofskipped. All9callbackentriesloaded;
Sourcepointerinitializationcompletedbeforepublication. Holderretained11
programFDs,includingcoldSourceallocationprogram50and10componententries.
Onlytcp_initisattached(targetBTF105922);noNativeCubicoperationstableoverlay.

Endpointjoincovers48/48measuredconnections:eachphase8HTTP+4SET+4GET.
ImageallCubic;candidate8HTTPBBRand8RedisCubic;restoredallCubic. Perphase
rawJSON/rcand48CSVrowsarekept. Snapshotsareasync,non-atomicguestobservations;
monotonic_nsisguestscan-endtime,notthehostwindowclock. Candidatehas1FD
readlinkENOENTraceatnginxpid97/fd10,butall16measuredendpointsarepresent;
otherphasesnapshoterrors0. UntimedprobesalsoobserveBBR8080/Cubic6379.
GDBhitsbbr_mainprogram58atitsJITentryinRXsoftirq,withactualsockport8080
andopsnamebbr;analternativepointercandidateisundecodableandretained.
Onecallbackwitnessdoesnotproveallcallbackcoverageorcompleteisolation.

|phase|operation|requests/s|p99ms|errors|
|---|---|---:|---:|---:|
|image|nginx|13.0|1081.40177|0|
|image|redis|69.33333333333333|229.297451|0|
|image|redis-set|33.333333333333336|228.25178|0|
|image|redis-get|36.0|229.297451|0|
|upstream-nginx|nginx|15.333333333333334|1310.006755|0|
|upstream-nginx|redis|93.0|455.556194|0|
|upstream-nginx|redis-set|44.333333333333336|453.039572|0|
|upstream-nginx|redis-get|48.666666666666664|469.02914|0|
|restored-image|nginx|18.666666666666668|874.124931|0|
|restored-image|redis|97.33333333333333|319.374333|0|
|restored-image|redis-set|45.333333333333336|320.987228|0|
|restored-image|redis-get|52.0|286.211831|0|

392keychecks/0mismatch,0HTTPcontinuityfailures,0requesterrors,0startup/
probeerrorsand0replicationresyncdelta. Loadercapturelivehas7partial
interface-readerrors;rawcaptureandloaderwarningsarekept,notinterpreted
asadmissionoralgorithmfailure. Therawhost-onlysummaryflagsstillshow
upgrade_executedfalse/baseline_onlytruebecausethatlayerdoesnotreadthe
transaction;finalresultandactualpublication/socketsaretheactivation
evidence. NoBBRperformanceclaimisdrawnfromthese3sdiagnosticwindows.

Freshplanfollow-upconfirmstheonce-per-phasebarriernotificationpreserves
payloads,socketsandduration,withoutwaitingforacknowledgement. Onlyactual
endpointmatchesestablishcoverage;observationCPUworkcanoverlapwindowstart.
Nextone3x30sformalcohort,sameNative,component,payloads,4vCPU4GiBandboth
20000usperiodicNICbuffers. Nootherkernelbaselineorfinishedcohortrepeat.

### Formal port-selected BBR cohort3153

One cohort completed0 in211.515363060s. Actual KVM (-enable-kvm),4vCPU,
4096MiB, frozen Native/compiler; both NICs use QEMU20000us periodic buffers.
This is packet batching, not fixed-delay/rate/loss netem. Same1MiB HTTP and
64KiB Redis payloads;8HTTP+4SET+4GET fresh connections per30s phase, fixed
image/candidate/restored order in one boot. Raw evidence is linked at
results/tcp-bbr-port-buffer20-20261130; no cohort replay or row exclusion.

|phase|operation|requests|requests/s|p99ms|errors|
|---|---|---:|---:|---:|---:|
|image|nginx|366|12.2|10841.626847|0|
|image|redis|1619|53.96666666666667|267.185691|0|
|image|redis-set|807|26.9|265.73756|0|
|image|redis-get|812|27.066666666666666|277.385398|0|
|upstream-nginx|nginx|446|14.866666666666667|1219.98826|0|
|upstream-nginx|redis|3171|105.7|155.899973|0|
|upstream-nginx|redis-set|1577|52.56666666666667|187.67999|0|
|upstream-nginx|redis-get|1594|53.13333333333333|145.225016|0|
|restored-image|nginx|556|18.533333333333335|791.537536|0|
|restored-image|redis|3299|109.96666666666667|140.435765|0|
|restored-image|redis-set|1639|54.63333333333333|143.570782|0|
|restored-image|redis-get|1660|55.333333333333336|120.680853|0|

All48 measured connections join exactly once to accepted guest sockets:16
each phase. Image8HTTP/8Redis CUBIC;candidate8HTTP BBR(local8080)/8Redis
CUBIC(6379);restored all CUBIC. Both HTTP NICs use8080 and are selected.
connections-3153.csv retains each endpoint,algorithm,request count,count/30
RPS,nearest-rank p99,error count and raw latency path. HTTP worker counts
34-70 mean per-worker p99 equals the observed maximum, not a confidence
interval. Snapshots are asynchronous, non-atomic guest observations.

Transaction0:entry published1/1 and restored1/1;10actual trusted programs,
0verified,0refusals/pipeline or entry errors. Inventory verified18 is not
verification evidence. The holder records11programFDs, including cold Source
allocation plus10component entries, through guest shutdown; safe early
reclamation is not measured. Only tcp_init binds Native(targetBTF105922);
no CUBIC operations slots are overwritten. An untimed hardware breakpoint
hits bbr_main58 on an actual8080/bbr socket in ksoftirqd/1. This observes
one callback, not all nine; alternate pointer decode failure is retained.
Restoration evidence is for the initializer and new connections, not an
algorithm switch on existing sockets. Port policy is not cgroup isolation.

Business integrity:512key checks,0mismatch,0HTTP continuity/request/startup/
probe errors,0replication resync delta; all12SET WAIT results equal1. Image
snapshot has1 transient /proc/421/comm ENOENT;other phase snapshot errors0,
with all48endpoints covered. Interface captures are partial(before1error,
rollback0);raw loader/capture warnings remain. Host-only raw summary flags
still have non-transaction defaults;final result,transaction and sockets
record actual activation. No verification or publication claim uses rc0 alone.

Candidate versus first image:nginx RPS+21.8579%,p99-88.7472%;Redis
RPS+95.8616%,p99-41.6511%. Versus restored image:nginx RPS-19.7842%,
p99+54.1289%;Redis RPS-3.8800%,p99+11.0116%. Functional selection and
coexistence are demonstrated; causal or stable performance benefit remains
inconclusive in this fixed-order boot. Redis remains CUBIC yet nearly
doubles its first-window rate, reinforcing the phase/order confound.

Four selected-NIC image HTTP requests above5s start at+6.17-7.23s and finish
at+17.53-18.08s, wholly inside the first window(max11.4021s). Their cause
is unresolved; subsequent cold loading does not explain them. Requests are
assigned by issue time and late completions retained:8per aggregate,4per
SET/GET per phase. Last measured completions are0.41985/0.57659/0.41475s
after window ends. Candidate drain ends10.08840s after its window, but that
is not a ten-second timed response; post-request WAIT/teardown durations
are not separately retained and no named cause is assigned to that gap.

Host load1 max11.99,135samples;host-vCPU scheduler wait is unavailable.
Zero reported guest steal does not establish a quiet host. Read-only
snapshot work can overlap window starts. One boot is not an independent
replicate set. Fresh independent review recomputes all12rows and48joins
and supports the bounded activation/restore claim, not a stable speedup.
No separate map_create bootstrap was loaded;all arms use the same frozen
Native L1 substrate. This algorithm-changing comparison does not isolate
runtime overhead. Detailed independent findings:result-review-3153.md.

Task code:production measurement tool network.py+12/-6lines,runtime/kernel0,
test-source0. Device jobs:activation preflight3148 and one formal cohort3153.
Host setup jobs3143/3144/3146 are producer,binding,packaging respectively.
