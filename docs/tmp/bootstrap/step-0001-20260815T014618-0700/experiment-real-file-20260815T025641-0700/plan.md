# Revised Experiment Plan: RQ3 Already-Open tmpfs File Replacement

Status: **scientifically approved after three independent reviews; not yet
implemented or executed**. Review round 1 found shared-open-file serialization, an
unobservable shell-side syscall history, an underspecified concurrent fault,
an overbroad extinction claim, and nonexistent execution commands. This
revision repairs the scientific contract; the real commands remain an
implementation gate and are not evidence that the corresponding code exists.
Round 2 required resume-defined ptrace intervals, per-read linearization,
byte-string rather than broad POSIX semantics, and a userspace-direct E3 map
mutation witness; those repairs are now part of this plan.
Round 3 found no remaining load-bearing scientific defect and approved the
design. Execution remains explicitly implementation-gated: the real-file
route, providers, and tracer/checkers do not yet exist. The bounded
state-mutating formal extension now exists and passes its declared TLC
configuration; this discharges only the formal-model implementation item, not
the runtime implementation or C-to-model correspondence obligation.

The earlier CELL experiment remains unchanged in its original directory. Its
latest KVM run,
`results/cell-runtime-hardened-preflight-20260815T100259Z/`,
is classified here as **dependency preflight only**. It establishes that the
current build, KVM, capability-FD, BPF-load, epoch, and audit plumbing can run.
It contributes no independent RQ3 evidence because CELL is a project-created
object, its native nucleus still computes the object semantics, and its
single-worker schedule is serialized. It is excluded from the main matrix,
paper figure, and result count below.

## Research Question

- RQ exactly as written in the paper: **Can real unmodified applications
  continue while their live objects migrate until the covered workload
  executes no retired Linux implementation paths?**
- Specific uncertainty tested here: Whether an already-open, Linux-owned tmpfs
  regular file can keep its original inode and open file description while an
  unmodified static BusyBox application continues POSIX `O_APPEND` I/O and the
  authoritative byte string, `O_APPEND` placement, and read-data behavior move
  from the native tmpfs bodies to a verifier-accepted BPF-map V1 provider, then
  to a different
  BPF-map V2 representation, then
  through a provider that faults after mutating its own map and into a fresh V2
  rollback epoch. The experiment also tests whether state copy overlaps real
  calls, ordered deltas close the copy frontier, and the retired tmpfs read and
  write bodies receive zero calls after the first cutover.
- Why the answer matters: This is the smallest real slice that distinguishes
  the proposed system from a custom object or a policy hook. It begins with
  state and identity already owned by tmpfs, leaves the application's existing
  FD untouched, transfers the declared byte-string transitions and
  authoritative representation to BPF programs backed by Linux maps, and makes body
  retirement falsifiable at the actual tmpfs read/write entries.

## Paper-Value Admission

- Planned role: **decisive** for the first real-Linux-object slice and evidence
  toward RQ3; it is not a complete answer to RQ3 or a whole-OS result.
- Largest credible paper story this experiment could unlock: A stock process
  can keep using an already-live commodity-Linux object while its authoritative
  byte string, `O_APPEND` placement, and read-data behavior leave the tmpfs
  read/write bodies, change
  BPF-map representation twice, survive a state-mutating component fault, and
  cease executing those retired bodies for a precisely declared workload
  closure. BPF maps, VFS mediation, and the nucleus remain Linux mechanisms.
- Strongest reviewer reject argument or load-bearing uncertainty addressed:
  eBPFOS can pass its current test only because it creates a new object inside
  its own nucleus, retains native semantics after “cutover,” and serializes a
  quiescent schedule. This experiment is constructed so that each explanation
  fails a separate engagement or correctness oracle.
- Independent evidence beyond existing runs and published results: Existing
  KVM evidence covers stateless hooks and the custom CELL dependency. This run
  adds enrollment of an already-open tmpfs inode, a stock application binary,
  one surviving parent PID/FD/open-file-description, provider-owned BPF maps,
  heterogeneous V1-to-V2 state migration, concurrent snapshot/delta replay,
  an independent syscall tracer, complete body-entry accounting for the
  declared tmpfs closure, and rollback from an actual provider-map mutation.
- Why the result is not tautological, already settled, or dominated: K42,
  Bento, PROTEOS, and BPF Map Tracing establish strong protocol precedents, but
  they cannot establish that this Linux/eBPF implementation transfers an
  already-live Linux object's ownership or satisfies its runtime obligations.
  Conversely, the proposed checker does not trust the nucleus's state or
  digest: it derives the legal append order and final bytes from raw syscall
  entry/exit events captured independently of the nucleus and reads the result
  through the unchanged file UAPI. A planted native escape tests the
  retirement detector itself.
- Paper decision if positive: Keep the per-inode tmpfs route/opaque-provider
  protocol as the first system foundation, describe the result only for scalar
  `read(2)`/`write(2)` on one append-only tmpfs inode, and move next to a
  coupled real-object graph. Do not claim general filesystem, crash-durable,
  or whole-Linux extinction from this result.
- Paper decision if contradictory: A valid lost/duplicated write, visible
  poison state, stale rollback, mixed-epoch call, identity change, or retired
  tmpfs-body call blocks subsystem expansion and requires redesign of the
  nucleus/provider protocol. A failure caused by an unstated necessary
  protocol premise also reopens H1; an ordinary implementation bug only bounds
  this implementation.
- Paper decision if mixed or inconclusive: Failure to engage BPF providers,
  obtain nonempty deltas, overlap application progress with both migrations,
  export a complete history, or demonstrate retirement-counter sensitivity
  invalidates the affected run. It is not evidence for or against RQ3 and must
  be repaired and rerun under this same oracle.
- Best alternative experiment and why this one has higher decision value: A
  coupled file-plus-socket graph would support a larger eventual story, but it
  could still hide the same custom-object, native-semantics, quiescence, and
  circular-oracle defects. Repairing all four on one already-live Linux object
  first has higher expected decision value and is the prerequisite for making
  a coupled-graph result interpretable.

## Expected And Alternative Outcomes

- Current expected answer: Every main run has one stable parent BusyBox PID,
  its FD 3, four stable kernel file cookies, one inode and mount, access mode,
  credentials, and
  authority; all successful append calls occur exactly once in a legal
  real-time order; every traced read has a legal linearization point and the
  final public read equals that order byte-for-byte; both
  migrations have nonempty ordered deltas while application calls complete;
  epochs are monotone and each call commits wholly in one epoch; the faulting
  provider's map changes before it reports failure, yet the poison is never
  returned or retained; recovery publishes a fresh V2 instance and retries the
  one application call exactly once; and enrolled-inode tmpfs body counters do
  not advance after V1 publication.
- Strongest competing explanation: A VFS hook can preserve the Linux object
  while native tmpfs or native file-specific code still owns state/semantics,
  and a global object mutex can make migration appear correct by pausing all
  callers. This explanation predicts a post-cutover tmpfs/body or native
  semantic-path hit, no successful call during copy, an empty delta set, or a
  provider that only validates a native answer.
- Result that would contradict the expectation: Any falsifier in the explicit
  list below, including one post-cutover target-inode entry into
  `shmem_file_read_iter()` or `shmem_file_write_iter()` in a main run.

## Published Precedent And Real Assets

- Closest published protocols: K42's stable per-resource indirection, state
  transfer, and old-code retirement; Bento's Linux filesystem layout-changing
  replacement under writes; BPF Map Tracing's bulk copy plus concurrent delta
  protocol; and PROTEOS's transactional transfer and rollback. These are
  protocol/citation comparisons, not unfair numerical baselines.
- Official system and artifact versions fixed at plan time:
  - Linux base `v7.1.8`, commit
    `25c76bea853d0db65b51fb4697a47cbfd9e35e76`; the exact eBPFOS kernel and
    superproject commits or captured binary diffs will be recorded at run time.
  - QEMU 9.2.2 with `/dev/kvm`, `-enable-kvm -cpu host -smp 4`.
  - Static `/usr/bin/busybox`, BusyBox v1.36.1 Ubuntu
    `1:1.36.1-6ubuntu3.1`, copied byte-for-byte into the initramfs; SHA-256
    `dbac288c29ba568459550a2da9e7ae0ded6b1fc728ee9fad3044c44e62d6ac14`.
  - The repository's pinned kernel config, initramfs, BPF verifier/JIT path,
    and canonical `make kvm-test` KVM runner.
- What is reused: The ordinary Linux tmpfs inode and file operations, existing
  VFS scalar read/write path, Linux BPF loader/verifier/JIT and map
  implementation, RCU lifetime primitives, the stock BusyBox `ash`, `cat`,
  `dd`, `stat`, `sha256sum`, and `usleep` applets, and the existing raw-result
  capture.
- Necessary custom glue: A generic per-inode RCU route slot and opaque
  lifecycle/operation dispatch; a native tmpfs adapter; BPF V1, V2, and
  faulting providers with provider-owned maps; a privileged migration
  controller that is outside the application; per-enrolled-inode body-entry
  instrumentation; serial export of raw guest artifacts; and a host-side
  independent history checker. None may compute the expected file result in
  the kernel or modify the BusyBox binary.

## Frozen System Slice And Workload Closure

### Object and application continuity

1. The guest creates and prepopulates `/tmp/ebpfos-live` on ordinary tmpfs.
   Stock BusyBox `ash` then opens it with `exec 3>>/tmp/ebpfos-live`, so FD 3
   has `O_APPEND`, performs a native read/write prefix, and remains open until
   all providers and final checks finish.
2. Only after this prefix does the privileged controller enroll the existing
   inode. The application never opens an eBPFOS device, calls an eBPFOS ioctl,
   reloads the file, or receives a provider-phase signal.
3. The original `ash` parent PID and FD 3 survive all epochs and the parent is
   worker 0, so that same PID and FD issue routed operations in every epoch and
   successful appends before and after every publication/fault boundary.
   Before enrollment, three background `ash` workers each independently open
   the same pathname with `O_APPEND` and retain their own stable FD and open
   file description. Thus all four writers share the inode but not the
   `struct file` whose `f_pos_lock` would otherwise serialize the entire
   `vfs_write()` path. The three child PIDs and FD numbers may differ; each is
   frozen in the initial identity record and may not reopen the file.
4. The independent identity record includes parent PID, each writer PID and FD
   number, `/proc/<pid>/fdinfo/<fd>` flags and mount ID, inode/device, mode,
   uid/gid, and four non-address kernel `file_cookie` values assigned at first
   routed use. The parent FD 3 and each worker OFD remain stable. Every operation
   must carry its writer's original cookie, and all four cookies must resolve to
   the same enrolled inode.

### Declared syscall and retired-provider closure

- The claim covers scalar `write(2)` appends through the parent's persistent FD
  3 and the three workers' independently opened persistent FDs, plus scalar
  `read(2)` operations used by stock BusyBox readers on the same inode.
  The syscall trace must reject target-inode `writev`, `readv`, `splice`,
  `sendfile`, `mmap`, direct I/O, truncate, hole punch, rename, unlink, fsync,
  and persistence claims; those are outside this first slice rather than
  silently handled by Linux.
- The tmpfs `shmem_file_read_iter()` and `shmem_file_write_iter()` file-operation
  entries become routed wrappers around separately named native bodies. This is
  the lowest existing tmpfs boundary shared by scalar syscalls and direct
  `->read_iter`/`->write_iter` callers such as AIO and io_uring; routing only in
  `vfs_read()`/`vfs_write()` would leave those escapes. An unbound inode follows
  the exact native body. A bound inode dispatches one call wholly through its
  selected provider epoch, and the native adapter invokes the split body
  directly without recursive routing. The implementation must not hot-change
  `file->f_op`: `replace_fops()` is an open-time mechanism and would not
  demonstrate stable dispatch for this already-open file.
- `struct inode` holds one optional route pointer protected by a dedicated SRCU
  domain. A null-route wrapper keeps its SRCU read section across the native
  body. Enrollment publishes an ACTIVATING route, waits one SRCU grace period
  to drain every call that observed NULL, snapshots the native prefix, then
  makes the route ACTIVE. Calls that observe a route take a kref before leaving
  SRCU. Inode destruction replaces the pointer with NULL, waits for SRCU, and
  drops the inode's reference; live detach is not supported in this slice.
- The experiment admits only traced scalar syscalls. Managed-inode wrappers or
  gates for splice/sendfile, mmap, truncate/setattr, fallocate, and seek-data/
  seek-hole must prevent those paths from touching a retired representation;
  readv/writev/AIO/io_uring/kernel-I/O activity on the target inode is rejected
  by the syscall/route audit. Enrollment requires no existing VMA, and the
  experiment has no concurrent mmap; the general theorem still requires a
  mapping-freeze gate to close the check-versus-mmap race.
- After the native-to-V1 publication, the covered retired-provider closure is
  the enrolled inode's entries into the actual Linux bodies
  `shmem_file_read_iter()` and `shmem_file_write_iter()` in `mm/shmem.c`, plus
  the native tmpfs provider adapter. Counters are filtered by enrolled inode so
  history files and other tmpfs activity cannot contaminate them.
- This first closure does **not** claim that VFS, user-copy, RCU, allocation,
  scheduling, page tables, interrupts, or the generic replacement nucleus have
  left Linux. It claims that foreground scalar operations no longer execute the
  retired tmpfs bodies after V1 and that their authoritative logical bytes are
  held in the active provider's Linux BPF map. A stale tmpfs snapshot may remain
  retained as a recovery base; it is neither foreground-authoritative nor
  evidence that memory allocation has left Linux.
- The behavioral claim is only the append-only byte string, atomic `O_APPEND`
  placement for the declared records, read-data/offset results, and stable
  identity/authority fields named by the oracle. Timestamp updates,
  `file_remove_privs()`, seals, quotas, writeback, persistence, and other tmpfs
  metadata side effects are outside this first contract. The test creates an
  ordinary non-setid file and no application decision depends on excluded
  metadata. Any Linux compatibility calls that remain for those effects are not
  counted as provider retirement.

### Provider ownership and migration protocol

- The nucleus may mediate capabilities, bounded user-copy, epochs, RCU
  publication, operation references, opaque audit records, and generic
  `DESCRIBE`, `EXPORT_CHUNK`, `IMPORT_BEGIN`, `IMPORT_CHUNK`, `IMPORT_END`, and
  `INVOKE` messages. It must not decode the file layout, compute expected append
  results, call a native CELL/file semantic oracle after cutover, or encode V1
  or V2 state.
- Native epoch N uses the unchanged tmpfs implementation and exports a bounded
  immutable append-prefix snapshot. V1 owns its logical length and bytes in
  one provider-specific `BPF_MAP_TYPE_ARRAY` with metadata plus 256-byte flat
  blocks. V2 owns the same abstract byte string in one different ARRAY map
  definition with 1-KiB extent values, explicit logical offsets/used lengths,
  and per-extent checksums. The fixed key/value/max-entry tuple for each schema
  covers the largest declared file and is checked at attach. The provider
  programs, not the nucleus, implement append/read and import/export conversion.
- Providers load as sleepable `BPF_PROG_TYPE_SYSCALL` programs with a new
  eBPFOS-provider program flag recorded in `prog->aux`. The verifier—not an
  attach-time instruction scan—uses that bit to expose only the declared
  context and `map_lookup_elem`, reject all kfuncs and other helpers, and bind
  the program to exactly one ordinary ARRAY map with no BTF record, kptr,
  timer, spinlock, or mmapable state. Attach
  rechecks the aux bit and exact `used_maps` identity. Kernel execution mirrors
  the syscall test-run wrapper: enter sleepable/recur context, `bpf_prog_run`,
  then exit it. The existing broad syscall-program helper/kfunc surface is not
  delegated to a file provider.
- For both Native-to-V1 and V1-to-V2, `BEGIN` fixes snapshot frontier `b` and
  logical length. The append-only prefix is exported in chunks while four
  writers continue. Every successful operation after `b` is captured once as
  an ordered opaque delta and replayed through the candidate provider. A short
  cutover barrier may freeze publication at frontier `f`, but bulk copy must
  not hold that barrier. The run is invalid unless calls complete during each
  copy and each migration replays a nonempty delta set.
- Four independent OFDs can enter the route concurrently. A per-inode route
  mutex serializes the bounded provider transition, commit record, and delta
  append; it is the declared linearization mechanism, not a claim of lock-free
  append. Bulk snapshot/import occurs outside that mutex while old-provider
  calls continue through short critical sections. The publication barrier uses
  the same mutex only to close the delta frontier and swap epochs. Thus the
  experiment tests concurrent application histories and non-quiescent bulk
  migration, while explicitly allowing serialized transitions on one object.
- The route owns `visible_size`; provider output, not native code, supplies its
  successful new value. Routed operations update only `kiocb->ki_pos`, while
  `shmem_getattr()` and managed `llseek(SEEK_END)` project `visible_size` to the
  unchanged UAPI. Native `inode->i_size` and page-cache allocation remain a
  stale recovery representation after E1 and are not rewritten to pretend that
  tmpfs accounting has transferred. User data moves through full `iov_iter`
  copies before a write transition or after a read result; a partial copy never
  becomes a provider commit.
- The route sequence is Native E0 -> V1 E1 -> V2 E2 -> faulting provider E3 ->
  a newly constructed V2 recovery provider E4. E3 first mutates its own active
  map, then reports a typed
  fault before returning an application success. The first typed fault
  atomically changes E3 from ACTIVE to FENCED, preventing new E3 acquisitions,
  and elects one recovery leader. Calls that already hold E3 references drain:
  each successful call may commit once and is appended in commit order to the
  opaque rollback delta log; failed calls expose no result or effect.
- The retained E2 provider is the recovery base and remains immutable after E3
  publication. After the E3 drain, the nucleus creates a fresh E4 provider,
  imports E2's canonical state, replays every successful E3 delta in commit
  order, verifies the frontier, discards the poisoned E3 map, and publishes E4
  in a fresh epoch. Only then does it retry each faulting invocation once, in
  reserved sequence order. The configured provider mutates and faults on one
  ordinal only; nevertheless, simultaneous typed faults must coalesce into the
  same recovery and no invocation may be retried twice. It must not reuse E2
  as E4, reuse an epoch, restore a stale snapshot, or label a side-effect-free
  verifier denial as state rollback.
- The controller keeps an independent userspace FD reference to E3's otherwise
  private map. Once E3 is fenced and drained but before that FD is closed, the
  controller uses ordinary `BPF_MAP_LOOKUP_ELEM` to dump the dedicated forensic
  element and hashes its raw bytes itself. The pre-arm and post-fault dumps must
  differ by the provider's declared poison generation/value. The route drops
  E3 and its kernel reference, but the isolated userspace reference remains only
  long enough for this observation and is never attached as E4. A nucleus-
  reported checksum alone is not a mutation witness.

### Independent syscall history and ground truth

- Each of four stock `ash` workers issues exactly 4,096 one-syscall, 96-byte
  append records in a full run (16,384 total). Every payload contains a unique
  run/worker/local-operation identifier and deterministic bytes derived from
  the fixed seed. A full-length return is success; short writes and errors are
  retained and fail the main oracle.
- The BusyBox parent starts under a separate ptrace controller before it opens
  the target. The controller follows all three pre-enrollment forks and records
  raw `write(2)` entry and exit stops for the four target FDs: tracee PID/TID,
  syscall number, FD, buffer bytes, requested count, raw return value, and errno
  interpretation. The controller assigns one global event index immediately
  before every `PTRACE_SYSCALL` resume: resuming an entry stop defines the
  invocation event, and resuming an exit stop defines the response event. It
  also records
  `openat`, `dup`, and `close` events needed to prove each FD/OFD identity.
- The 96-byte payload itself contains the unique run/worker/local-operation ID,
  so the tracer does not need an eBPFOS phase signal or nucleus sequence. The
  controller may use `process_vm_readv` or ptrace memory reads at syscall entry,
  but it never reads nucleus state. It resumes all stopped tracees promptly and
  may have several syscalls executing in the kernel at once.
- BusyBox `printf` or `dd` is not assumed to issue one syscall. The engagement
  gate observes the chosen stock command in preflight and requires exactly one
  scalar `write(2)` with count 96 for every operation ID. A split, retried,
  vectored, short, or otherwise hidden write makes the run invalid; the shell
  cannot synthesize a return count or errno in the oracle.
- The independent host checker treats the final file's unique-record order as
  the candidate append linearization. It requires exactly one complete final
  record for every traced syscall that returned 96, no record for a failed
  syscall, no duplicate/unknown/torn record, per-worker program order, and
  real-time precedence: if response-resume A precedes invocation-resume B in
  the tracer's global event order, A must precede B in the file. Mere order in
  which `waitpid()` reports stopped tracees creates no edge. This directly
  checks the `O_APPEND` history for this workload without trusting kernel audit
  order.
- Stock BusyBox readers capture the native prefix, a bounded post-V1 prefix, a
  bounded post-V2 prefix, and the final file through the ordinary path. The
  tracer records every read invocation/response interval and copies returned
  bytes from tracee memory at the exit stop. For each read, the checker must
  find a write frontier between that invocation and response whose abstract
  bytes at the reader's modeled offset equal the returned bytes and whose EOF/
  offset advance matches the return count. Therefore an old prefix after writes
  that completed before read invocation fails, even if it is a prefix of the
  final file. The final capture must be byte-identical. Provider/audit records
  are used only for engagement, epoch, delta, fault, and theory correspondence,
  never as the source of expected bytes.

## Comparison

- Proposed system or method: The generic per-inode route and opaque epoch
  migration protocol above, with authoritative bytes and declared scalar
  semantics owned first by the tmpfs bodies and then by BPF-map providers.
- Main baselines: None for this binary semantic-feasibility hypothesis. Native
  Linux cannot perform the tested live representation transfer, and numerical
  comparison with historical K42/PROTEOS/Bento artifacts would not answer this
  correctness question. Performance and operational alternatives belong to
  RQ4.
- Citation/protocol comparisons: K42 must be acknowledged for per-object
  indirection and old-code retirement; Bento for in-Linux state-layout change;
  BPF Map Tracing for snapshot/delta migration; and PROTEOS for transactional
  rollback. A positive result differentiates only by starting from an
  already-live commodity-Linux tmpfs object, using verifier-accepted BPF
  providers, and
  binding the concrete run to the stated runtime witnesses.
- Controls and ablations, labeled separately:
  1. **Native/body positive control:** the same stock workload runs with the
     route disabled; both enrolled-inode tmpfs body counters must advance and
     application contents must remain correct.
  2. **Retirement-detector positive control:** after a real V1 cutover, the
     controller deliberately bypasses the route for exactly one target-inode
     write. The ordinary `--expect-retired-zero` checker must reject this raw
     run, and the body instrumentation must report exactly one planted write
     hit. This run is not included in the proposed-system result.
  3. **Quiescent ablation:** all writers are paused during state copy. File
     correctness may pass, but the same `--require-copy-overlap` engagement
     check must reject it for empty deltas/no progress. This demonstrates that
     the main condition cannot pass solely by stop-the-world copying.
  4. The native prefix inside every main run is an integrated sanity control:
     the target inode must produce positive native read and write body counts
     before E1; those exact counters must freeze from E1 through E4.
- Conclusion if a control matches or wins: A native correctness pass says
  only that the workload/model is valid. Failure to detect the planted escape
  or quiescent ablation invalidates the experiment. No control can establish
  migration or RQ3 by itself.
- Information and compute fairness: All active providers receive the same
  bounded read/write request, original credentials/FD flags, epoch token, and
  declared map-memory ceiling. All main schedules use four vCPUs, 512 MiB RAM,
  16,384 appends, the same initial bytes, and the same reader checkpoints.
  Provider-specific layout code is charged to that provider; native semantic
  validation is forbidden after cutover.

## Workloads And Metrics

- Real workload: Byte-for-byte unmodified static BusyBox `ash` keeps the parent
  FD 3 while four stock-shell workers, each with a stable independently opened
  OFD, append to the same inode and stock BusyBox readers exercise it. The shell
  script is workload input, not a replacement application binary, and contains
  no eBPFOS API calls. A privileged ptrace controller observes syscalls without
  changing the BusyBox executable or invoking eBPFOS from the application.
- Primary claim-matched result: a binary conjunction per main boot of (a)
  independently traced syscall linearizability/exactly-once and byte-identical final
  state, (b) stable parent PID/FD/open-file-description/inode/authority, and
  (c) zero post-E1 entries into the retired native tmpfs bodies for the
  declared closure.
- Correctness vetoes/mechanism engagement: BPF program/map IDs must be active;
  both migrations must have successful app operations strictly between BEGIN
  and FREEZE plus nonempty exact delta sets; every call must commit in one
  epoch; the original parent PID/FD must be observed at every provider boundary
  and successfully complete calls on both sides; epoch publications must be
  fresh; E3's map checksum/generation must change before the fault; the
  poisoned map must be discarded; E4 must be a fresh provider; and both
  detector controls must behave as predeclared.
- Secondary descriptive metrics, not RQ4 claims: snapshot bytes, delta count,
  calls completed during each copy, cutover-barrier duration, maximum app-side
  response gap, retry count, and recovery duration. They explain mechanism
  engagement but do not establish production performance.
- Repetitions and schedule coverage: one reduced real preflight, followed by
  three fixed concurrent schedules at ten fixed seeds each (30 fresh KVM
  boots), plus three single-boot controls. A valid safety failure falsifies the
  tested implementation. Thirty passes are bounded stress evidence, not a
  proof or an estimated universal failure probability.
- Fixed full-run seeds: `1103 2207 3301 4409 5519 6619 7723 8837 9941 11027`.
- Cost estimate: 34 KVM boots including preflight and controls, plus incremental
  kernel/initramfs builds; exact wall time and artifact bytes are recorded, not
  preclaimed.

### Full schedules

| Schedule | Initial native bytes | Writers and calls | Migration/fault emphasis | Required engagement |
|---|---:|---:|---|---|
| `copy-overlap` | 16 MiB deterministic prefix | 4 x 4,096 x 96 B | Long Native->V1 and V1->V2 bulk copies with continuous appends | At least 512 successful calls and 512 replayed deltas during each copy |
| `cutover-race` | 4 MiB deterministic prefix | 4 x 4,096 x 96 B with seed-derived 0–127 us pauses | Candidate catch-up and route publication at varying worker progress | At least 32 deltas per migration and calls whose intervals overlap each FREEZE boundary |
| `fault-race` | 4 MiB deterministic prefix | 4 x 4,096 x 96 B with seed-derived pauses | Four outstanding writers when E3 is armed; seed selects fault-attempt ordinal | Observed E3 private-map mutation, one app-level retry outcome, no E3-visible poison, fresh E4 |

Every schedule executes the complete Native -> V1 -> V2 -> fault -> fresh-V2
sequence. Schedule names change stress placement, not the hypothesis or oracle.

The phase schedule is fixed as follows. Initial bytes are zero-filled and their
length/hash are recorded. Before concurrent workers start, the parent issues
64 separately logged 96-byte native append records and a stock BusyBox reader
completes one native read; these calls establish the integrated positive
control and are included in the final model. Each concurrent record is exactly
95 deterministic printable ASCII bytes plus newline. Worker `w` and local
operation `i` use a unique identifier and, where pauses apply, execute
`usleep ((seed + 17*w + 31*i) mod 128)` microseconds before the invocation log.

Counting only successful concurrent-worker appends, the controller begins
Native-to-V1 after completion 256 and begins V1-to-V2 after completion 6,144.
For `copy-overlap`, each candidate is eligible to publish only after its bulk
copy has completed and at least 512 later successful appends have been captured
and replayed. For `cutover-race` and `fault-race`, the corresponding minimum is
32; publication occurs at the first legal frontier after that minimum. The
controller begins V2-to-E3 after completion 12,288 and publishes E3 after a
complete import plus at least 32 E2 deltas. E3 faults on its
`1 + (seed mod 17)`-th foreground invocation and targets the next worker-0
(original-parent) operation at or after that ordinal: it first changes its
active map generation/checksum, then returns the typed fault. Exactly one
application invocation may be retried internally; all four workers continue
through the fault. The controller must observe a worker-0 success after each
E1/E2 publication before beginning the next replacement, and the faulted
worker-0 invocation must return once after E4 recovery. `fault-race`
additionally requires four app invocations to be outstanding when E3 is armed.
Bounded stock readers run after the native prefix, after E1, and after E2; a
full stock reader runs after all writers and E4. The controller observes these
thresholds but sends no phase information to the application.

The reduced preflight uses 1 MiB of zeros, four workers x 256 records, begins
the two migrations after completions 16 and 96, requires at least 16 deltas in
each, publishes E3 after completion 192, and otherwise uses the same fault,
reader, identity, and oracle path. These reduced counts are preflight-only and
never enter the full result.

## Planned Runs

| Run group | Role | Workload | System/method | Repetitions | Decision consequence |
|---|---|---|---|---:|---|
| real preflight | dependency within this experiment | `copy-overlap`, 1 MiB initial state, 4 x 256 appends, seed 1103 | Complete real file route and all providers in KVM | 1 | Establishes only that the actual path, artifacts, and frozen checker execute |
| main/copy-overlap | proposed | Full schedule above | Native -> V1 -> V2 -> fault -> E4 | 10 | Any valid oracle failure contradicts the tested slice; all passes add decisive slice evidence |
| main/cutover-race | proposed | Full schedule above | Same mechanism | 10 | Same, with publication-boundary stress |
| main/fault-race | proposed | Full schedule above | Same mechanism | 10 | Same, with concurrent state-mutating fault stress |
| native body | positive control | Same fixed file operations, route disabled | Native tmpfs only | 1 | Must make both body counters positive and preserve correct bytes |
| planted retired escape | detector-positive control | Complete path plus exactly one post-E1 native write bypass | Deliberately invalid route | 1 | Zero-retirement checker must reject, proving detector sensitivity |
| quiescent copy | ablation/control | Complete path with writers paused during copies | Deliberately quiescent migration | 1 | Correctness may pass; overlap/delta engagement checker must reject |

The prior CELL KVM boot is not a row because it is an already-completed
dependency of implementation, not a run in this admitted experiment.

## Theory And Runtime Correspondence

The experiment supplies concrete witnesses for the current replacement
conditions without claiming an unbounded proof or open-system composition:

| Condition | Concrete runtime witness | Independent or cross-check | Scope/result |
|---|---|---|---|
| P0 mediation | Every enrolled-inode scalar read/write emits one route-entry record; post-E1 tmpfs body counters stay fixed | Native/body positive and one-bypass detector controls | Tests mediation only for the declared tmpfs file-operation closure and no-mmap premise |
| P1 contextual refinement | Ptrace resume-defined invocation/response history, read-return bytes, and final bytes through ordinary file UAPI | Host checks write order and a legal frontier for every read without nucleus state | Tests byte-string, O_APPEND, and read-data behavior; excludes metadata side effects |
| P2 exact snapshot/delta frontier | BEGIN frontier, exported chunk hashes, ordered delta IDs, replay frontier, FREEZE frontier | App successes in each migration window join bijectively to deltas; candidate export equals app model | Requires nonempty deltas for both migrations |
| P3 epoch linearizability | Per-call route acquisition/release, commit epoch, and monotone publication records | App intervals plus audit join; no call may commit in two epochs | Cutover may briefly freeze publication, never the bulk copy |
| P4 authority conservation | Stable credentials, mode, FD flags, inode, capability rights, BPF map/helper allowlist | App identity snapshots and a denied provider-rights expansion | No claim about global Linux authority graph |
| P5 failure atomicity | E3 map mutation; fault/fence/drain/discard; E4 has fresh provider and epoch IDs | Controller directly dumps/hashes the isolated E3 map; syscall history/final bytes contain no poison and faulted op appears once | Tests volatile provider fault, not power loss or external DMA |
| P6 open composition | No witness in this single-inode experiment | None | Explicitly untested; requires a later coupled-object graph |

Runtime records map to the formal actions as follows: migration BEGIN to
`BeginReplace`; old-provider committed appends to `CommitActive` and the exact
delta suffix; candidate replay to `ReplayOne`; the short publication barrier to
`FreezeFrontier`; route publication to `CommitReplacement`; an E3 route
acquisition to `AcquireE3`; successful pre/post-fence E3 commits to `CommitE3`;
the private-map mutation to `MutateE3`; the later admission fence to
`FenceE3`; the acquired-call drain, poisoned-map discard, and E4
initialization to `DrainDiscardBeginE4`; commit-ordered reconstruction to
`ReplayE3Delta`; and fresh E4 publication plus retry issuance to
`PublishE4AndRetry`.

`formal/EpochReplace.tla` now explicitly represents provider-private E3 map
state, mutation before a failed return, admission fencing, successful E3
drain commits in commit order, poisoned-state discard, E4 reconstruction from
the immutable E2 base plus E3 deltas, and one retry issue for the faulting
invocation. Its declared three-call/five-epoch TLC instance completed with all
nineteen invariants and `AbstractHistorySpec` passing (4,219 states generated;
2,620 distinct; depth 20). A coverage run observed every fault/recovery action,
including acquisition in the explicit mutation-to-fence race window. A
separate mutant gate also confirms that delaying the fence, publishing without
a new epoch, or rewriting the immutable E2 base while clearing the delta log
violates a named invariant. These checks make the bounded model non-vacuous;
they do not extend its scope.

This remains bounded supporting RQ1 evidence, not proof that kernel C refines
the spec. In particular, the model does not contain Linux, SRCU/locking, BPF
map/verifier semantics, byte strings, or ptrace histories. The runtime
correspondence checker can establish only that every observed event has the
declared action shape and required witnesses; it cannot prove C/KVM-to-TLA+
refinement.

## Execution

### Implementation and review gate

Before preflight, the real-file route/providers/workload export and the two
host checkers named below must exist, and a fresh plan review must approve this
same plan. The checker source and CLI, expected history semantics, workload
counts, fault point, controls, and interpretation are then frozen. Changing an
oracle, checker, schedule, or completion rule after a run is a recorded plan
deviation and reruns every affected cell.

The fixed result root for this plan is:

```text
results/rq3-real-file-20260815T025641-0700/
```

Each KVM run must retain the existing `command.txt`, `stdout.log`,
`stderr.log`, `status.json`, `source.json`, `source-status.txt`, `kernel.json`,
`kernel-status.txt`, `artifacts.json`, and `config`. The guest serial artifact
extractor must additionally preserve, without semantic filtering:

```text
syscall-history.jsonl   # ptrace-observed raw syscall entry/exit events
identity.json           # parent/workers, FDs/OFD cookies, inode, mode/creds
final.bin               # final bytes read through the ordinary file UAPI
reads/                   # native, post-V1, post-V2, and final reader captures
provider-audit.tsv       # route/provider/epoch/operation lifecycle witnesses
migration.tsv            # snapshot chunks, delta/replay/frontier witnesses
retired-tmpfs.tsv        # target-inode body counters and cutover snapshots
syscalls.tsv             # target-inode syscall-closure audit
fault.tsv                # E3 map mutation, fence, discard, E4/retry witnesses
```

`stdout.log` remains the raw source for extracted serial records. Extraction
must be byte-preserving and repeatable; the checker must fail on missing,
duplicated, malformed, or truncated records rather than synthesize them.

### Exact real preflight command

Attempt 01 uses the complete real path with reduced state/call counts. Attempts
02 and 03, if required by execution defects, use distinct directories and the
same command with only `RUN_ID` changed. No TCG or host-only substitute counts.

```sh
cd /path/to/ebpfos
root="$PWD/results/rq3-real-file-20260815T025641-0700"
RESULTS="$root/preflight" RUN_ID=attempt-01 \
VCPUS=4 EBPFOS_TEST=rq3-real-file EBPFOS_FILE_MODE=main \
EBPFOS_FILE_SCALE=preflight EBPFOS_FILE_SCHEDULE=copy-overlap \
EBPFOS_FILE_SEED=1103 make kvm-test
./scripts/extract-rq3-file-artifacts.sh \
  "$root/preflight/attempt-01/stdout.log" \
  "$root/preflight/attempt-01"
python3 ./scripts/check-rq3-file-history.py run \
  --result "$root/preflight/attempt-01" \
  --expect-linearizable-append --expect-stable-live-object \
  --ptrace-resume-order --check-read-linearization \
  --expect-retired-zero --require-copy-overlap \
  --require-stateful-fault --require-fresh-rollback \
  --output "$root/preflight/attempt-01/analysis.json"
python3 ./scripts/check-rq3-formal-trace.py \
  --result "$root/preflight/attempt-01" \
  --output "$root/preflight/attempt-01/correspondence.tsv"
```

Preflight succeeds only if the VM used KVM with four vCPUs, the byte-preserving
artifacts are complete, both checkers exit zero, BPF V1/V2/E3 program and map
IDs are observed, both copies overlap successful app calls with nonempty
deltas, E3 really mutates a map, and the main semantic/identity/retirement
oracle passes. Preflight is dependency evidence only.

### Exact full matrix command

This command continues after a failed cell so every planned raw run reaches a
terminal state; it returns nonzero at the end if any run or extraction failed.

```sh
cd /path/to/ebpfos
root="$PWD/results/rq3-real-file-20260815T025641-0700"
mkdir -p "$root/full" "$root/controls" "$root/analysis"
git rev-parse HEAD > "$root/source-commit.txt"
git -C kernel rev-parse HEAD > "$root/kernel-commit.txt"
git diff --binary --submodule=diff HEAD > "$root/source.patch"
git -C kernel diff --binary HEAD > "$root/kernel.patch"
sha256sum /usr/bin/busybox > "$root/busybox.sha256"
overall=0
for schedule in copy-overlap cutover-race fault-race; do
  for seed in 1103 2207 3301 4409 5519 6619 7723 8837 9941 11027; do
    run="${schedule}-s${seed}"
    if ! RESULTS="$root/full" RUN_ID="$run" \
      VCPUS=4 EBPFOS_TEST=rq3-real-file EBPFOS_FILE_MODE=main \
      EBPFOS_FILE_SCALE=full EBPFOS_FILE_SCHEDULE="$schedule" \
      EBPFOS_FILE_SEED="$seed" make kvm-test; then
      overall=1
    fi
    if ! ./scripts/extract-rq3-file-artifacts.sh \
      "$root/full/$run/stdout.log" "$root/full/$run"; then
      overall=1
    fi
  done
done
for mode in native-only one-native-escape-after-v1 quiescent-copy; do
  if ! RESULTS="$root/controls" RUN_ID="$mode" \
    VCPUS=4 EBPFOS_TEST=rq3-real-file EBPFOS_FILE_MODE="$mode" \
    EBPFOS_FILE_SCALE=full EBPFOS_FILE_SCHEDULE=copy-overlap \
    EBPFOS_FILE_SEED=1103 make kvm-test; then
    overall=1
  fi
  if ! ./scripts/extract-rq3-file-artifacts.sh \
    "$root/controls/$mode/stdout.log" "$root/controls/$mode"; then
    overall=1
  fi
done
exit "$overall"
```

Source cleanliness is captured but is not a semantic oracle. A dirty tree is
acceptable only when the two exact binary patches, commit IDs, per-run status,
kernel config, QEMU command, and built-artifact hashes make the source and
binary provenance reconstructible; otherwise the campaign is incomplete.

### Exact independent analysis and formal commands

```sh
cd /path/to/ebpfos
root="$PWD/results/rq3-real-file-20260815T025641-0700"
python3 ./scripts/check-rq3-file-history.py campaign \
  --result-root "$root" \
  --main-schedules copy-overlap,cutover-race,fault-race \
  --seeds 1103,2207,3301,4409,5519,6619,7723,8837,9941,11027 \
  --native-control "$root/controls/native-only" \
  --escape-control "$root/controls/one-native-escape-after-v1" \
  --quiescent-control "$root/controls/quiescent-copy" \
  --ptrace-resume-order --check-read-linearization \
  --output "$root/analysis/summary.json" \
  --table "$root/analysis/run-table.tsv" \
  --timeline "$root/analysis/epoch-timeline.tsv"

# The exact ordinary zero-retirement oracle must reject the planted escape.
if python3 ./scripts/check-rq3-file-history.py run \
  --result "$root/controls/one-native-escape-after-v1" \
  --expect-retired-zero --output "$root/analysis/escape-zero-check.json"; then
  echo "retirement detector failed to reject planted escape" >&2
  exit 1
fi
python3 ./scripts/check-rq3-file-history.py control \
  --result "$root/controls/one-native-escape-after-v1" \
  --expect-exact-native-write-delta 1 \
  --output "$root/analysis/escape-positive-control.json"

# The exact main engagement oracle must reject stop-the-world copy.
if python3 ./scripts/check-rq3-file-history.py run \
  --result "$root/controls/quiescent-copy" \
  --require-copy-overlap --output "$root/analysis/quiescent-overlap-check.json"; then
  echo "overlap detector failed to reject quiescent control" >&2
  exit 1
fi
python3 ./scripts/check-rq3-file-history.py control \
  --result "$root/controls/native-only" \
  --expect-native-read-positive --expect-native-write-positive \
  --expect-linearizable-append \
  --output "$root/analysis/native-positive-control.json"

make formal-check > "$root/analysis/tlc.log" 2>&1
python3 ./scripts/check-rq3-formal-trace.py campaign \
  --result-root "$root/full" \
  --output "$root/analysis/formal-correspondence.tsv"
```

### Full completion rule

The experiment is complete only when all 30 main boots are terminal, used KVM
and four vCPUs, exported all raw artifacts, and pass the unchanged independent
write and read-linearizability, identity, and retirement oracles plus all
engagement vetoes; the native
control has positive target-inode read and write body counts; the planted
escape is rejected by the ordinary zero oracle and reports exactly one planted
write-body hit; the quiescent copy is rejected by the ordinary overlap oracle;
the extended formal model passes the pinned TLC configuration; every main
trace maps to the declared formal actions; and the campaign command produces
the summary, table, and timeline at the exact paths above. A partial prefix,
29/30 pass, absent control, missing artifact, or changed checker is incomplete,
not a positive result.

Every failed or negative raw directory is retained. A repaired systematic
runner, export, provider, or checker defect reruns every affected comparison;
the original directories are never overwritten.

## Explicit Falsifiers And Invalidators

The following are valid falsifiers of the tested system slice when observed in
a complete, mechanism-engaged main run:

1. An app invocation that returns 96 lacks its unique final record, appears
   more than once, is torn, or violates per-worker/real-time precedence; an
   unknown record appears; a failed call changes final bytes; any read lacks a
   legal byte/offset frontier between its tracer-defined invocation and
   response; or the final public capture differs from the modeled bytes.
2. The original parent exits/restarts, FD 3 is closed/reopened, any writer's
   initial FD or file cookie changes, two writers unexpectedly share an OFD,
   any writer reopens the target after enrollment, the inode or mount changes,
   access rights grow, or application credentials/mode differ.
3. A call commits in two epochs, an epoch is reused or decreases, a returned
   call is absent from the commit join, or an internal retry produces two
   application-visible effects.
4. Snapshot/delta replay loses, duplicates, reorders, or invents an operation;
   candidate exported state differs from the independent application model at
   the publication frontier.
5. The E3 provider does not mutate its map before fault (invalid engagement),
   or the mutation/poison becomes visible, survives in E4, corrupts a
   concurrent call, causes more than one app-level effect, or recovers by
   stale-provider/epoch reuse (valid failure).
6. Either enrolled-inode `shmem_file_read_iter()` or
   `shmem_file_write_iter()` counter advances after E1 in a main run, or the
   native provider adapter is invoked. One hit is enough to falsify the
   declared retirement result.

The following make a run invalid or inconclusive rather than supportive:

- missing KVM/four-vCPU evidence; incomplete/truncated syscall history;
  missing final bytes; an unsupported target syscall; no active BPF provider
  or provider-owned map; zero migration-window progress/deltas; counters that
  fail their positive controls; an unrecorded source/binary change; a guest
  warning/oops/panic; or a checker/oracle changed after the campaign began.

## Interpretation

- Positive result: Thirty complete main runs and all controls support the
  narrow statement that this implementation transfers one already-open,
  append-only tmpfs object's authoritative byte string, `O_APPEND` placement,
  and read-data behavior from the tmpfs bodies into two heterogeneous,
  verifier-accepted BPF-map
  providers under concurrent migration, keeps the stock application's live
  identity/authority and O_APPEND history, retires the target tmpfs bodies for
  the declared post-cutover path, and recovers from one active provider-map
  mutation in a fresh epoch. Linux still supplies the maps, VFS, verifier,
  memory management, and nucleus.
- Negative or contradictory result: Preserve and report the first violated
  oracle and its raw history. Redesign the responsible provider/nucleus premise
  before adding objects; do not weaken the history, retirement closure, or
  failure point to manufacture a pass.
- Mixed or inconclusive result: A missing engagement or completeness witness is
  repaired within at most the allowed preflight attempts or the experiment is
  returned as incomplete. A correct file history without real provider
  ownership, overlap, fault mutation, or retirement sensitivity has dependency
  value only.
- Target paper artifacts: (1) an epoch timeline joining application intervals,
  snapshot/delta frontiers, Native/V1/V2/E3/E4 routes, the fault mutation, and
  frozen tmpfs counters; and (2) one 30-row safety/engagement table plus three
  explicitly separated control rows. No throughput or production-overhead
  graph is authorized by this experiment.

## Reproducibility Notes

- Exact commits/diffs, kernel release/config, QEMU command/version, KVM
  detection, vCPU count, BusyBox hash, BPF object/map/program IDs, source
  status, image/initramfs hashes, seeds, schedule, and raw/analysis exit status
  are retained at the fixed paths above.
- The ten seeds vary only workload pause and controller trigger placement; they
  do not claim deterministic control of the Linux scheduler. Raw invocation
  intervals and actual overlap, not the seed label, determine engagement.
- Known boundaries: one tmpfs inode; append-only bounded files; scalar
  read/write; volatile memory; no crash/power loss, mmap, fsync durability,
  external devices, graph split/merge, or P6 open composition. The generic inode
  route/nucleus and broader Linux machine services remain native.
- This plan deliberately makes the first result harder than the CELL
  dependency but smaller than the final paper: it must show transfer of the
  declared authoritative file semantics/bytes and zero reachability of the
  retired tmpfs bodies before breadth or performance can carry scientific
  meaning.
