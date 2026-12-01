# Redis TCP GET specialization (case study 1)

Question: can one Redis-cgroup kernel component answer cached small GETs
after TCP, improving real Redis GET throughput and p99 without changing Redis,
the image, other cgroups or the retained client settings? Assigned 2026-11-27
01:35 UTC under the existing case study 1; operator record 7b18ac8363.

The component replaces `tcp_recvmsg` and `tcp_sendmsg` in
`kernel/net/ipv4/tcp.c`. Both occur in item 6's retained Redis samples, as do
their locked callees. `tcp_close` is a supporting allocation-lifetime root;
its execution has not yet been witnessed. `selection.csv` retains every cycle
and the source coordinates. Samples establish observed reach only; they are
not call counts, hot-path percentages or a predicted speedup.

The existing producer compiles this one translation-unit component with
these three roots and their actual source helpers. Proposed source is a flat
overlay, not a second kernel tree. Original field facts remain derived from
unmodified source. Before any execution it must have the normal loader result
and item 19 site report. A missing symbol, refusal or open obligation remains
visible; it does not justify new contracts, image changes or a trusted run.

## Publication authority update (maintainer 2026-11-27 18:55 UTC)

Maintainer: verifier verdicts and site reports never decide publication.
Publish the current Redis component in the trusted tier and run the single
five-pair GET throughput/p99 cohort now,with the median rule written first.
No verified-first or preflight-success gate is applied. The prior verified
preflight2096 is retained as already-running execution evidence;the cohort
does not depend on it. Existing loader defaults select trusted for auto
entries. Preserve actual verifier and site outcomes beside performance;
trusted execution is not ordinary/site safety proof. Earlier verified-first
sentences below are superseded by this explicit authority. No verifier,
checker,contract or image changes are needed. Tier is reported,not a gate.

## Current first-number route (maintainer 2026-11-27 18:50 UTC)

The maintainer asks for a core-story gain rather than another limitation record.
The first end-to-end comparison therefore specializes the retained read-only
GET phase:16-byte keys,the 36-byte single GET frame and 256-byte values in
264-byte RESP bulk replies. Populate the kernel table with replies actually
read from Redis after its SET phase;the table is read-only to programs.
Both control and candidate retain the full unchanged SET/GET benchmark
command,seed,client count,data size and guest. After the retained100000-request
warmup,an untimed identically seeded SET prefill prepares the snapshot;the
measured command still executes its original million SETs and million GETs.
The prefill and the measured SETs write the same official client payload to
the same seeded key sequence;GET alone is the specialized primary metric.
The extra prefill is identical in both arms and its cost is retained outside
the timed command. Table bytes come from actual Redis GET replies,including
absent keys which remain misses;no benchmark value is fabricated. No writer,expiry,eviction,replication or external mutation runs during the
GET phase;the preceding benchmark SET phase writes the snapshot-identical
payload. This first result does not claim arbitrary concurrent-write support.
This is a prefetched GET snapshot,not online cache coherence. It is the
explicit smaller scope requested by the maintainer;online filling and
arbitrary framing wait until the first number exists.

Only tcp_recvmsg and tcp_close are changed in the one existing producer.
The receive wrapper keeps the complete original fallback,including ancillary
handling,and shares its original socket lock. Peek exactly36 bytes;only the
literal GET prefix/final CRLF and a table hit use the fast path. Any delegated
request permanently blocks acceleration on that connection,so later kernel
replies cannot overtake Redis output. Short sends retain the request and
reply in socket-address keyed map state;consume exactly36 bytes after all264
reply bytes have been accepted. Progress survives short receives too. The
close wrapper deletes state under the existing socket lock before the native
close,preventing address-reuse contamination. No mutex,cookie initialization,
stream parser,FIFO,reply observer,online table fill or tcp_sendmsg replacement
remains on this first route. Other requests go to the exact Redis path.

The prefill client and benchmark clients are outside the Redis cgroup. Publish
only after ordinary and existing item19 reports,table preparation and before
fresh measured GET connections. Retain actual map IDs/payloads,Redis values,
GET command counts and per-socket hits;these distinguish program loading from
real accelerated replies. Stop Redis/close connections before restoration;
retain publication/restoration receipts. A single untimed real preflight
establishes the path and checks binary fixed keys/values,miss/unsupported
fallback and same-connection ordering/short I/O as reachable. It does not
establish mutation coherence outside this read-only scope.

The already-written median decision remains:one five-pair cohort,alternating
control and candidate. Primary GET throughput;keep for positive median paired
candidate-minus-control throughput with integrity and publication/restoration
passing. Report p99 and every paired delta,host load and runqueue wait beside
it. No all-five,percentage,noisy-host or significance gate;no repeat except
maintainer authorization or a named execution bug. Full ordinary/site/entry and
performance results remain pending. Images,kernel,Native,compiler,verifier,
JIT,benchmark settings and paper stay frozen.

The earlier broad-cache design below is retained as superseded history;
it does not describe the current r27 implementation.

## State, ordering and invalidation

`protocol.h`, `state.h` and the three replacement definitions are the first
source proposal. `preamble.h` is inserted before the first replaced definition.
The three roots need **one shared cache, connection index and mutex**, not
three per-program copies. The initial mutable Native-global proposal failed
symbol resolution;the current source uses standard pinned BPF maps with
inline records:one ARRAY for shared state/mutex,one HASH keyed by socket
cookie for connections,one ARRAY zero template and one LRU_HASH for cached
replies. No Linux heap pointer is persisted in a map record. The retained
1997 syscall captures show all three roots sharing actual state map2 and
connection map3,and both I/O roots sharing cache map9;state key0 was all-zero
in each capture. This is one verify-only guest's allocation evidence,not
application lifetime or site proof. No kernel field,`sk_user_data`,existing
unrelated global or fabricated native address is borrowed as storage.

The component is selected only for the Redis cgroup; within it the configured
server's TCP port is 6379. Peer cgroups keep the image's functions. It must be
published before the first warm-up request, and all Redis sockets must close
through the component before withdrawal so allocated state is reclaimed.
That startup/shutdown integration and common state ownership are not yet
implemented or proven by the source proposal.

The receive root peeks at the post-TCP ordered stream under the original
socket lock. Only a complete small GET, with no earlier outstanding Redis
reply on that connection and no outstanding mutation on any connection, can
hit the cache. Its RESP2 reply is copied from an actual earlier Redis GET
reply, never synthesized from benchmark data. Cache lookup and all receive/
send bookkeeping share a mutex, always acquired before the socket lock.

A miss is delivered unchanged to Redis. A FIFO tracks the delivered requests;
the send root observes only the bytes TCP actually accepted, including partial
writes. A request remains outstanding until its full RESP2 reply is enqueued.
This prevents a later accelerated reply from overtaking a Redis reply on the
same connection. Successful GET replies fill the cache only if their request
epoch is still current and no mutation remains outstanding.

Every simple `SET key value` is delivered to Redis and clears the entire
cache before another connection can hit it. Its outstanding-writer barrier
lasts through the entire reply. An older GET reply cannot repopulate an entry
across that epoch. PING and CLIENT SETINFO also pass to Redis and invalidate.
Any other command permanently disables caching for this proposal, preserving
the application path rather than guessing its mutation, expiry, authentication,
database, push-reply or transaction semantics. An incomplete/oversized request,
unhandled framing/mode or allocation failure likewise disables caching.
Already-started cache replies still need completion; disabling cannot delegate
their requests after a reply prefix has been sent.

Short accelerated sends retain the entire request in the receive queue and
the remaining reply in connection state. Redis's level-triggered read retries
flush that reply before consuming exactly the request. No reply prefix is
followed by delegation of the same GET. This relies on the actual guest Redis
event loop and nonblocking read flags, which still need verification; the
[upstream 7.2 epoll source](https://github.com/redis/redis/blob/7.2/src/ae_epoll.c)
uses EPOLLIN/EPOLLOUT without EPOLLET. The retained cycle0 Redis version output
identifies 7.2.5; matching its exact source and read flags remains to be checked.
Blocking, urgent, timestamp and ancillary modes retain the
original path. The candidate is not a generic implementation of every TCP
recvmsg mode.

The correctness scope is the retained standalone, initially empty DB0 Redis
workload: no persistence, expiration, eviction, modules, replication, Unix
socket writers or commands outside the observed TCP stream. Kernel code
cannot infer arbitrary future expiry/eviction from a GET reply. This is an
explicit application specialization premise, not a guarantee about arbitrary
Redis deployments. Unsupported commands disable the cache rather than extend
this premise silently. All live connections must start after publication;
pre-existing request/reply fragments are not a valid initial state.

The cache uses the standard kernel LRU_HASH map implementation,a 64 MiB
key/value payload bound,keys up to128 bytes and values up to512 bytes.
That bound excludes kernel map bookkeeping;no custom digest is computed.
The retained
100000-key/256-byte client workload is unchanged. These implementation bounds
have not been tuned against a result. Every value used on the fast path must
be learned from Redis; a host framing check is diagnostic only.

## Execution and decision

After ordinary/site admission and state/startup ownership are resolved, take
one untimed hardware-entry witness under the retained redis-benchmark. Check
receive, send and cleanup entry behavior and prove actual cached replies were
consumed without incrementing Redis GET command processing for those requests.
A hardware function entry by itself is not a cache-hit witness. Also retain
same-connection pipeline ordering, cross-connection SET/read-after-write,
binary key/value and disconnect/short-I/O integrity outcomes. Compare returned
values against Redis's own uncached path, not a constant payload assumption.

Then submit exactly one five-pair cohort, alternating control and component,
using the existing Redis command and guest settings. Primary metric: GET
throughput; retain paired candidate-minus-control differences for it and p99,
and each arm's host load/vCPU runqueue wait. The maintainer's median rule applies:
keep for positive median GET throughput difference with integrity and
publication/restoration passing; report the p99 median and every pair beside
it without adding all-five-faster, percentage or host-load gates. If admission
or execution is missing, the result is not measured, not a performance loss.

Prior work: [BMC, NSDI 2021](https://www.usenix.org/system/files/nsdi21-ghigoff.pdf)
reports up to 18x throughput for its small Memcached GET workload and targets
UDP before the stack. Our question is a post-TCP Redis function specialization;
that prior result predicts no speedup here and does not imply that all
existing eBPF hooks lack TCP state.

Producer 1937 completed rc 0, emitting three component entries. Its request,
receipt, resource observations, compile results, source diff and binding entry
map are retained in `producer-1937/`. The host protocol check passed under
GCC AddressSanitizer/UBSan; an initial Clang attempt lacked its host sanitizer
runtime and produced no test result. Neither result establishes kernel safety.
The existing ordinary/site dry run plans six loads (three originals, three
candidates), no execution or publication, with unchanged 6144 MiB/4 CPU/4 load
workers/60-second limits. Replay 1938 completed: all originals verified/site
accepted; all three candidates fail normal loading at new-state `.ksyms`
resolution (-ENOENT, 0 instructions processed) and site is rejected by its
normal-load control. See `analysis.md` and `result.json`. No publication,
actual/cache-hit witness or timed cohort was submitted; the result is not
measured. Shared mutable component-state allocation remains unresolved with
the frozen producer/image; no verifier-body safety verdict is implied.

R27 ordinary2091 passes for both roots;item19 review2092 remains diagnostic
rejected:recv3fail169pending and close2fail10pending. No checker or contract
is changed to erase that result. The existing standalone tool explicitly
says "never publication/admission";its report is run and retained before
execution. Runtime publication uses existing --load-verified-tiers only and
must record actual verified2/trusted0 plus two publications/restorations.
The preflight validates actual accelerated binary GET bytes,Redis GET count
non-increment and live socket hit state,then same-connection PING/GET fallback
and a fragmented request. Table snapshots and after-run integrity clients
first send PING,permanently choosing Redis for those connections;the oracle
therefore does not read the accelerated table back as its own answer.
100001 values are compared before/after,including a distinct binary key/value
outside the benchmark keyspace. Redis shuts down before the loader child
exits,so close cleanup runs before restoration. Per-arm publication,GET count,
CSV,p99,host/runqueue observations and all raw failures are retained.
One untimed preflight of the real retained client precedes the single five-pair
cohort;its throughput is not a reported comparison or a kept-gain result.

Repaired real preflight2096 uses source2fd7e25b92/producer2090 and runner08f98d5f8a,
unchanged2GiB4vCPU/host0-3 and hostAS12GiB. Before the only timed cohort,
collect the actual load tier,publication/restoration,returned bytes,Redis GET
counts and input/output integrity from this run. Its benchmark CSV is an
untimed execution witness,not a paired gain. Once it succeeds,the single
five-pair command already uses the written median rule:
`python3 experiments/usecases/uc1-specialized/redis-tcp-20261127/run.py --tree /workspaces/store/trees/edit-loop-native --package /workspaces/store/trees/edit-loop-native/raw/redis-tcp-fixed-get-20261127/package --out /workspaces/store/trees/edit-loop-native/raw/redis-tcp-fixed-get-cohort-20261127 --cohort`.
All ten planned arms must be attempted once,failures retained;the runner
continues remaining arms after an execution failure and never reports an
incomplete prefix as the five-pair result. No timed arm has started yet.
