# Receive-path Redis GET version

Coordinator19:59UTC,2026-11-27:stop syscall shortcut2107 as measured with no
application gain. Enlarge the existing2097 in-kernel GET gain by answering a
cached GET before waking Redis,consuming its request bytes in kernel. SET and
all misses retain stock semantics. Keep actual100000-key snapshot integrity.

First diagnose unchangedr27:existing2097 candidate hit shares are
63.3732/63.6160/65.0056/65.0046/61.9210 percent of one million GETs.
An expressly requested additional diagnostic,not a repeated cohort,uses the
same r27 package,guest2GiB4CPU/host0-3 and seeded payload/table preparation.
Its measured client is GET-only with unchanged threads4/seed42/n1000000/c32/
r100000/d256. Existing QMP0.1s all-vCPU RIP sampler,stock scheduler events and
per-Redis-thread CPU/context-switch counters observe this interval. Preserve
trace losses and sampling limits;low addresses need actual application ELF
mapping,not mislabeling every userspace sample as Redis. This is not a gain
comparison or a causal sum of non-disjoint costs. No image/helper/compiler
implementation is changed. Shared native_trace/realtime APIs are reused.

After that result,write a receive-side version through the existing producer.
The receive handler can run in softirq context:do not call a sleep-capable
send path or acquire lock_sock there. Inspect the actual existing socket
scope mechanism;current task in a loopback receive may be the client,so a
Redis-cgroup publication alone is not a positive execution witness.
Keep original locks,sequence/queue accounting,ACK/retransmit and all misses;
any source choice remains to be decided from the diagnostic and frozen APIs.

Decision written before new-version production/timing:one five-pair cohort,
alternating Native-stock/new-version order,each arm once. Primary median of
five candidate-minus-stock GET req/s differences >0 means keep,otherwise
withdraw;retain p99 deltas,fast-path hit share,snapshot integrity and actual
publication/restoration alongside it. Existing integrity/publication must
succeed for a complete retained result. No minimum-percent,all-pairs-positive,
quiet-host,zero-noise or site-acceptance gate. No repeat except named bug or
maintainer instruction. Same retained workload settings;SET/misses stock.
No new build disk,image,Native,compiler,verifier,JIT,settings or paper edit.

Chosen source after2113:inet_accept under Redis's existing socket lock
installs the compiled rc_ready function in the accepted socket's existing
sk_data_ready slot,only when it was stock sock_def_readable. This carries the
chosen receive body into client/softirq context without selecting client text
views. Original socket/receive serialization remains;user-owned callbacks
retain stock notification. A complete one-skb fixed GET/cache hit allocates
one linear reply skb with GFP_ATOMIC and stock TCP headroom/checksum/memory/
write-queue/sequence/push APIs,then tcp_read_done consumes the36bytes. No
sleep-capable sendmsg is called. Other traffic or allocation refusal delegates
unchanged and blocks further acceleration on that connection,as in r27.
A pipeline remainder follows the already queued fast reply through Redis.
No partial response is exposed before the full reply is queued. Request
bytes fragmented across skbs delegate unchanged,not a stream-parser claim.
Close restores sock_def_readable under the existing callback lock before
state removal and stock close. This bounded guest shuts Redis down inside
the loader child before withdrawal so no installed socket callback survives
the component graphs/maps. Abrupt-kill lifetime is not established;do not
claim a general persistent-install protocol. Actual emitted callback address
and real socket execution must be observed,not inferred from publication.
The next cohort is explicitly GET-only in both arms,as maintainer requests;
keep all other benchmark values and identical stock SET warmup/prefill.
Existing2097 SET+GET cohort is a different workload and is not rerun.

First preflight2116 and report2117 identify a named source literal relocation
failure:af_inet.c .str.8 is exactly the19-byte NUL-terminated GET prefix.
inet_accept fails-ENOENT before body verification/execution;close alone loads
trusted and publishes/restores1/1. No receive callback ran. Keep those raw.
Represent the same18 compared bytes as8+8+2 byte-copied little-endian integer
constants on this frozen x86 target;no protocol condition,guard,limit,compiler,
verifier,Native binding,workload or map is changed. This is a source expression
repair,not a timed-cohort repeat. A finite preflight still precedes timing.

Lifecycle diagnostic after2121:binaryhits2/RedisGETdelta0/wakeup0 and snapshot
integrity pass,but fixed20ms after shutdown leaves1 socket map record. The
shutdown command reply is not process/socket operation completion.2125 was
stopped for this named resource-completion bug after one completed stock arm;
its partial candidate and all raw remain in interrupted-2125. No gain verdict.
Replace the arbitrary sleep with completion of actual Redis process exit and
the already tracked socket callback state returning empty,while keeping the
loader child alive. This is post-workload resource drainage,not a call-path
check,host quiet criterion or a performance gate.2127 diagnoses this boundary
with the same compiled component before any further candidate timing. Preserve
and reuse the valid stock arm;retry an interrupted arm only under this named
bug if resource completion is established. Do not mutate the current runner
while a cohort is running. Full abrupt-kill lifetime remains outside the claim.

Source handoff correction:permanent delegation formerly retained rc_ready
until a task-scoped close. The last shutdown connection can leave that state
behind while process exit/deferred file release is outside the selected task
view. The retained2121 record is blocked1/pending1/hits0. Restore the original
sk_data_ready and remove the map entry at permanent delegation itself,under
the existing callback lock,before stock notification. This does not resume
acceleration after a miss/SET/partial frame;it removes its unused callback.
The accept-side initial queued-data path uses the same handoff. A user-owned
callback also permanently hands back to stock,rather than notifying Redis and
later allowing an accelerated reply to overtake its pending output. The close
root retains the same restoration for still-fast connections. No new callback,
helper,lock type,map,guard or permission is introduced. Existing payload tests
and actual resource drainage must decide this source repair,not the source
hypothesis about exactly which deferred close ran in2121.

2127 correction:the stopped diagnostic's retained serial was still in seeded
SET prefill and had zero shutdown-drain observations. It was stopped too early
and supplies no process-exit/drain conclusion. The source handoff repair is
based on2121's actual blocked1/pending1 state and the callback's ownership
logic;it is not proven by2127. Keep its original raw and this correction.
The repaired preflight is allowed to finish naturally;slow prefill/host load
is not a bug or a reason to stop. A resumed cohort reads its saved arm rows,
keeps the valid original control,and uses a fresh directory only for an
interrupted arm. The same GET median rule and all failed attempts remain.

2125 final-state correction:the stop raced with its result write. Its final
arms.json retains both the complete stock arm(33278.98GET/s,p992.743ms) and
one complete oldr2 candidate(83270.88GET/s,p990.655ms,1m kernel replies,
wrongvalues0),plus later interrupted work. The old candidate also retains1
post-shutdown socket entry,so it is not a qualified gain or reusable repaired
candidate. Preserve all values. Resume reuses only the valid stock arm;any
candidate reuse requires the same package identity and actual completed
socket drainage. No oldr2 candidate is silently mixed into the r3 cohort.

Coordinator02:46UTC withholds2134gain and authorizes one rerun for a named
runner defect only. Confirmed queue cancellation leaves detached-session
command/QEMU descendants after wrapper death (real probes2142/2143). After
the identity-journal/durable-callback fix,one full corrective5pair cohort
uses unchanged r3component and original GET settings/median rule,all10arms
fresh at T/raw/redis-tcp-receive-cohort-cancel-fix-20261128. No oldbaseline
reuse,no quiet-host exclusion/no further rerun.2134 remains withheld/raw kept.
