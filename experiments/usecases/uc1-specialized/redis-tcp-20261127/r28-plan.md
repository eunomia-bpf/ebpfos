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
operator instruction. Same retained workload settings;SET/misses stock.
No new build disk,image,Native,compiler,verifier,JIT,settings or paper edit.
