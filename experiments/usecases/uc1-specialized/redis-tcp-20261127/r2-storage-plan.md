# Second source version: ordinary pinned array-map storage

The first version's missing `uc1_redis_mutex` / `uc1_redis_disabled` symbols
are real failures (1938), not a reason to stop checking existing storage
facilities. The frozen kernel's existing libbpf implements
`LIBBPF_PIN_BY_NAME`: `bpf_object__reuse_map()` obtains an existing map's FD,
checks the ordinary map shape and reuses it. `image_link.c` delegates ordinary
maps to libbpf; its special operation-table reuse does not replace that path.
This permits a second source proposal without changing a loader or compiler.

The new `state.h` declares a standard BTF ARRAY map, `uc1_redis_state`, with
one key (zero), one `rc_shared` value, and pinning=1. All three root objects
declare that same map. A standard map-lookup helper obtains the value;
connection/cache rbtree roots, LRU head, mutex, epoch, bytes and writer count
are fields of that allocation. Source code no longer references new mutable
Native globals. Existing source parser and GET/SET behavior remain as proposed.
This is proposed BPF source storage, not a forged generated-caller role or
an invented Native address.

One atomic first-use initializer builds the mutex and LRU links, then release
publishes initialized=2. Other callers wait for that initialization; no writer
is silently delegated while the cache becomes active in another thread.
Frozen DEBUG_LOCK_ALLOC/DEBUG_MUTEXES are disabled, and the source's inline
`__mutex_init` accepts a NULL unused lock-class key. The normal compiler and
verifier still decide whether map lookup, atomics, blocking mutex operations,
kernel-heap pointers and subsequent accesses are representable and admitted.
No synthetic argument contract, new compiler role, tier override or instruction
rewrite is introduced.

The new source also avoids delegating an accelerated request after its reply
prefix if receive flags/state change: it returns zero for a zero-length read
and EAGAIN otherwise. This remains a specialization for the actual Redis
nonblocking level-triggered reader, not general TCP recvmsg equivalence.

Before executing this version, actual loader evidence must show that all three
entries refer to the **same map ID**, and that its value is initially zero in
the fresh guest's bpffs. Mere equality of map names/layouts is insufficient.
There must be no pre-existing pin from a prior component instance. Keep the
pin alive while the component and its heap allocations exist; drain Redis
sockets/cache through this version before dropping its pin and program FDs.
Pin lifecycle integration is pending, not established by this declaration.
No standalone cache benchmark or guest is used to bypass ordinary/site
admission. The single authorized five-pair application cohort remains unrun.

Build this changed component with the **same existing producer** into
`raw/redis-tcp-map-20261127`, then run the existing ordinary/item19 report on
the new objects. A successful build/map declaration alone is not common-state
identity, verifier safety, cached reply execution or performance evidence.
Prior 1937/1938 outputs remain unchanged and retained. This is a new source
version; no identical failed admission or application cohort is rerun.

Producer 1940 completed rc0 and emitted all three entries. Each bound ELF has
one 40-byte `.maps` definition named `uc1_redis_state`; the old missing mutable
Native symbols are not its storage definitions. This is retained ELF evidence,
not proof that a loader successfully creates or shares the map. The standard
libbpf map-creation path also retries a pinning EEXIST race by reusing the pin.

Preflight found that the ordinary report's minimal guest mounts proc/sys/dev,
but no bpffs. The report-only adapter now accepts explicit `mount_bpffs=true`
and records that mount's stdout/stderr/rc before the unchanged exporter. This
does not initialize map contents or change load flags, verifier inputs,
budgets or instruction bytes. The r2 report dry run has six inputs, no missing
maps and the unchanged 6144 MiB/four-CPU/four-worker/60-second setup.

Result: 1940 compiled all three roots; 1941 completed six diagnostic attempts,
with bpffs mount rc 0. Originals verified/site accepted. All candidates fail
inside libbpf before BPF_PROG_LOAD: `unsupported map linkage static`, -95.
Their normal result is incomplete and site is open, not an instruction-level
verifier refusal. Retained load.bc declares the map `weak_odr hidden global`
although its source debug declaration is nonlocal. `batch_units.cpp` turns
unique C initializers into weak_odr when splitting source units. The BTF map
declaration must instead be GLOBAL_ALLOCATED. Full diagnostic evidence is
retained in `sites-1941/` and `r2-result.json`; no program ran.

The untimed value-check client `integrity.c` compiled with cc -O2 -g -Wall
-Werror into the persistent build directory. It has not run against Redis.
It compares repeated GETs and cross-connection SET/GETs using distinct binary
values, checks ordered pipelined replies, then compares those replies with
Redis's own MGET array. MGET deliberately falls back and disables caching, so
the client belongs after the measured GET window, never before it. A passing
client alone would not establish cache hits or a kernel entry witness.
