# Seventh source version: unchanged benchmark configuration preflight

Static source inspection found an application defect before any Redis
candidate was executed: Redis 7.2.5 redis-benchmark getRedisConfig sends
CONFIG GET save and CONFIG GET appendonly before the requested tests.
https://github.com/redis/redis/blob/7.2.5/src/redis-benchmark.c#L295
R1-R6 classify both as unsupported and permanently disable caching, so no
benchmark command would exercise a cache hit. No workload flag is changed.

R7 forwards precisely these two read-only configuration queries, invalidates
the cache and retains the existing outstanding-writer barrier until each
full RESP2 array reply has been sent. The existing nonrecursive array framer
already supports those replies. No configuration value is used as a cache
value. CONFIG SET and all other unhandled commands still disable caching;
they cannot silently alter database/value semantics. The one command
classifier moves to protocol.h so the existing host diagnostic exercises
the same implementation, not a duplicated model.

R6's producer 1954 compiled all three roots but no admission guest was
submitted while memory was below the unchanged guest reserve. R6 is kept as
a compiled, unexecuted intermediate version; it has no ordinary/site verdict.
R7 retains its iterator and read-path changes and needs the first report on
its own produced objects. No new gate, grant, synthetic contract, compiler,
image or benchmark setting is introduced.

Publication integration uses application_cases.py's existing
--scope-from-start --switch-application redis, whose outer loader publishes
the server cgroup before creating the servers and restores only after its
child exits. The retained Redis workload still starts with configuration
preflight and has warm SET/GET and timed SET/GET. The integral value client
must run before Redis shutdown and after the GET measurement, while the
candidate is still selected. Its final MGET is intentionally unhandled and
must never precede measurement. Existing --switch-diagnostic emits periodic
INFO commandstats during a build arm, which would disable this cache: do not
use that build-only progress path for the Redis cohort. A single INFO snapshot
after the GET window can compare fresh-server commandstats GET calls against
completed client requests, plus the untimed known GET probes; no INFO command
is sent before or within the cache measurement window. Lifecycle/value and
actual cache-hit witnesses remain unimplemented/unexecuted at this point.
