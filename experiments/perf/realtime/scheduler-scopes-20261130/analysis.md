# Per-scope NEXT_BUDDY decisions

Question: can nginx use the feature-on deciding function while PostgreSQL
uses the default in one boot, with both global settings reported beside it?
The preceding proposal-1875 concurrent-build result is published separately.

Source rationale and upstream numbers are recorded in the case-2
scope-1875-analysis.md scheduler section. This uses the existing nginx and
PostgreSQL applications. All three phases run both workloads concurrently,
with the same scale-1 read-only PostgreSQL database, 250 clients/four client
threads, nginx 200 connections/four threads, five-second warmup and
20-second timed window. One four-vCPU/8192-MiB guest, one cohort.

The frozen source has NEXT_BUDDY=false, CONFIG_SCHED_DEBUG/DEBUG_FS unset.
The global-on arm therefore publishes the same single feature-on function
globally through the existing publisher; the default arm uses the existing
function. The split arm publishes that component for nginx's cgroup only.
This varies function bodies, without requiring a new image or debugfs.
The replacement deletes just the feature predicate; the remaining deciding
function, eligibility logic, helpers and data structures are unchanged.

Producer 2932/trial1796037557483400712 completes with return 0 in
16.554 s queue interval, peak PSS 501314560 B, one entry and one
134760-byte object. No image or guest is built by this component producer.
All six application observations remain pending.
Publication tier is reported from actual loaded_programs/execution_tier;
a trusted load establishes execution, not verification. No result
selection predicate, quiet-host requirement or unchanged rerun is added.

The coordinator relocated the shared runner to tools/eval/workloads/realtime.py
with the prior experiment path retained as a symlink. This step extends that
same canonical module; it does not create a second runner. Host preparation
parses four generated shells and resolves 738 staged application/component
files. PostgreSQL max_connections=300 supports the requested 250 clients;
other server settings and workload commands remain the same across phases.


## Actual one-boot cohort 2936

| Setting | nginx requests/s | nginx p99 ms | PostgreSQL TPS | PostgreSQL average ms |
|---|---:|---:|---:|---:|
|global-off|15379.62|98.630|51286.705400|4.875|
|global-on|16235.99|52.910|54286.696209|4.605|
|nginx-on-postgres-off|9001.65|98.690|24978.404606|10.009|

All six timed commands and all three phase controllers return 0. Both
publishers load one trusted program, publish and restore one entry with
zero errors/findings: entry_link globally, kernel_rule for nginx scope.
The default phase has no publisher. Trusted execution does not establish
verification. All nginx socket/HTTP error counters and all PostgreSQL
failed-transaction/error-message counters are zero.

global-off: timed starts [15.9, 15.9], ends [36.73, 36.69], overlap 20.79 seconds of guest uptime.

global-on: timed starts [43.81, 43.81], ends [63.96, 63.95], overlap 20.14 seconds of guest uptime.

nginx-on-postgres-off: timed starts [69.23, 69.23], ends [89.43, 89.39], overlap 20.16 seconds of guest uptime.

Client memberships are sched-nginx and sched-postgres in every phase;
service processes were started in their matching cgroups. The same
component and service processes remain in this one guest. Phase order,
shared state and host contention are included in observations. Global-on
throughput rises for both workloads; the scoped phase records lower
throughput for both. This local cohort does not reproduce the opposite
directions reported upstream on Arm. Both global and scoped results
remain reported, without a new run or a selection verdict.

Host load1 max 6.9, summed vCPU runnable wait 49930.784506 ms. Kernel log 13940 B/251 lines has zero OOM, killed-process, WARNING,
BUG or Oops records. Queue interval 100.844 s, return 0, sampled peak
PSS 1161749504 B versus 12 GiB reference, no reference overrun. Full
compressed raw output stays at raw/realtime/20261130-verify-next-buddy-scopes.
The retained-row report reducer also supports later re-reading without a guest.


## Normal-verifier component diagnostics, 2026-11-30

The coordinator19:10 task asks whether existing headline replacements can
load through the normal verifier. Eight retained package maps supply11 root
programs: sched_tick; HTTP inet_accept/tcp_close; Memcached
inet_accept/tcp_close; slab kmem_cache_free/kfree; NEXT_BUDDY and
WAKEUP_PREEMPTION wakeup_preempt_fair versions; NI_RANDOM
pick_next_task_fair; TTWU_QUEUE ttwu_queue_wakelist. The request data is in
normal-verifier-requests.json. Existing trusted service results remain
unchanged; they are not normal-verifier observations.

Use tools.aot.prepare to join retained object maps without recompilation,
first with --dry-run. All diagnostic entries request verified; this avoids
carrying a trusted-only entry contract into a normal proof. One
tools.aot.export --verify-only guest loads the11 entries in parallel on the
frozen native image with the retained image_export. It publishes nothing
and exports no JIT bodies. Record each normal result and first diagnostic;
refusals and incomplete results remain alongside successes. This dependency
step adds no service or scientific performance result. Raw data goes under
tree/raw/headline-normal-verifier-20261130.

The code scope is replacement definitions only when their own code causes
the refusal, preserving behavior. The verifier, image, unchanged functions
and existing service protocols remain fixed. A component that moves to
verified gets its existing service measurement once, retaining every number.
A refusal in unchanged Linux code bounds this task rather than authorizing
a compiler/verifier/image modification. A fresh read-only plan review is
in progress before guest submission.


Normal diagnostic3084/trial1796066133387321365 returns1 in6.928129s.
All11 entries have a record:1 verified,6 rejected,4 load_infrastructure.
The verified entry is unchanged TTWU_QUEUE-off ttwu_queue_wakelist
(2 instructions,0 stack,221us verification). There is no trusted retry,
no publication and no service measurement in this job. The11-row
normal-verifier-results.csv preserves each errno and first diagnostic.

Rejected: sched_tick -13/insn39 ptr_or_null access; NEXT_BUDDY
wakeup_preempt_fair -13/insn4 R6 rcu_untrusted_ptr_or_null access;
NI_RANDOM pick_next_task_fair -13/insn2672 R2 trusted_ptr_or_null
write; WAKEUP_PREEMPTION wakeup_preempt_fair -13/insn1 R1
rcu_untrusted_ptr_or_null access; kmem_cache_free -22/insn14
unbounded pointer arithmetic; kfree -22 recursive free_to_partial_list
call to kfree. The four HTTP/Memcached inet_accept/tcp_close entries
return-22/load_infrastructure with empty verifier diagnostics. These four
are not verifier refusals and need the loader failure explained.

The retained exporter is tree/inputs/exporter/image_export,3895360B,
mtime2026-11-29 15:15UTC,older than the current loader source. The
actual export stderr says workers1 despite --load-jobs0 and4guestCPUs;
this retained executable therefore does not establish parallel loading.
No image/kernel/verifier was changed. The fresh plan reviewer found no
blocking issue, confirmed separate object identities for same-named roots,
and noted that the diagnostic-only combined map omits publication metadata.
The normal-load result is not an actual trusted execution count.

The TTWU_QUEUE component already has a normal accepted body. Its service
continuation uses the original retained package, requests its known verified
entry via tools.aot.prepare census_tiers, and invokes the loader's existing
--load-verified-tiers mode in the existing scheduler service runner. No
replacement body or workload setting needs a change for this component.


TTWU service preparation reuses the original single object through
census_tiers, yielding1 verified request/0 trusted requests. The combined
verdict object prefix is translated to its source object name, retaining
combined_object and combined_verdicts as data. The existing scheduler runner
adds the supported --load-verified-tiers option only when every manifest
entry explicitly requests verified. Auto/trusted packages retain their
existing command. This changes3 production lines and removes1; no new
configuration or test code. The current installed image-link help confirms
the mode exists. Package and service host dry runs pass:4shells parsed,
738staged files,4vCPUs/8192MiB;Python compilation passes. The original
ttwu-config settings and all three phases remain unchanged.

The independent result review matches all11 normal records against raw
loads and verdict JSON with0 differences. It identified that an
unconditional loader flag would also affect auto requests;that pre-commit
issue is corrected by the explicit-verified selection above. The final
review closes that finding with0 remaining blockers. Actual service
execution tiers and metrics remain pending until the new cohort completes.


The HTTP/Memcached infrastructure failure is named by export.stderr:
libbpf auto-pin of uc1_http_sock and uc1_http_zero fails because
/sys/fs/bpf is not a BPF filesystem (-22). The objects are valid ELF
(HTTP93760/36840B,Memcached59144/36840B),not compressed transport.
The shared diagnostic exporter now mounts bpffs before invoking its
unchanged loader. This guest setup correction changes1 exporter line;
no program/verifier/image code changes. Rerun only these four entries,
in separate HTTP and Memcached guests so their same-named pinned maps
remain in separate namespaces. The original four infrastructure rows
and diagnostic3084 remain.

TTWU service3085/trial1796066415533175227 is submitted with the exact
unchanged ttwu-config workload,normal-request package,VIEW/kvm/10GiB
reference. Available host memory before submission27GiB. Actual receipt
and publication/service observations are pending. Commit529f6c27da was
pushed after shared foreign paper edits prevented git pull --rebase;
the existing integrate_remote path preserved those edits.
