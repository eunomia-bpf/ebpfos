# Implementation TODO

The one current TODO. Architecture: [`design.md`](design.md). Abandoned paths:
[`history/2026-10-01-abandoned-paths.md`](history/2026-10-01-abandoned-paths.md).
Raw evidence goes under `results/<run>/` (untracked).

## Goal

Fully automatic compilation of existing kernel code into eBPF components that
run on the stock verifier and take over live objects, measured by the share
of a kernel build that compiles and passes differential tests (coverage), the
per-subsystem cost of each added generic rule or L1 service, and `D_L`.

## Lanes

| Lane | Model | Work | Oracle |
|---|---|---|---|
| Z | assistant | Componentizer on the `ebpf` arch port; first target `fs/eventfd.c` | Unmodified eventfd compiles, loads on the stock verifier in KVM, takes over a live eventfd |
| M1 | assistant | Module track, block: `brd`, then `null_blk` | Checksum workload on `/dev/ram0` continues across takeover and rollback |
| M2 | assistant | Whole-kernel baseline: upstream Clang LTO IR, every function lowered and verified as its own unit (main coverage metric) | Global table: functions compiled / verified, failure patterns by functions affected |
| P | assistant | x86-IR front end, whole-tree loop, and the KOperation generator (proof/simulation sequence + bound native emit) for assembly and machine-level operations | One atomic KOperation verified and executed in KVM; codegen/verifier counts per round |
| U | assistant | Import resolution per design.md: transitive compile-in of callee C, binding to compiled exports, KOperation candidates, counted donor edges | Imports removed by compile-in and verifier admission of P's objects in KVM |
| G | assistant | State-migration generator from BTF | Round-trip export/import of a live eventfd and pipe in KVM |
| W | assistant | Generic lowering of blocking (wait queues) | Blocking read in the compiled eventfd wakes on write; signals interrupt it |
| F | assistant | Per-function vs closure compilation experiment | Pass rates and ranked rejection reasons for eventfd, pipe, brd |
| E1 | assistant | L1 effect services; state lease replacing measurement | Persistent-arena provider loads; difftest against Linux in KVM |
| R | assistant | L1 runtime; removal of self-added restrictions (`runtime/RESTRICTIONS.md`) | `make kvm-test` passes with only the kept rules |
| S | assistant (assistant model) | BusyBox executed-function coverage: generic compiler rules for the largest movable blocker class; composed-call performance work delivered | Matching-image set compiled / stock-verifier admitted counts, with paired KVM evidence |
| contributor duty | contributor (cluster `ebpfos-supervisor`, local-large with local-small subagents only, no assistant) | Differential tests for every passing generated package (`tools/difftest`); layer-4 assembly inventory (`experiments/a-asm`) | Zero divergences or a fixed defect per package; inventory with per-class totals |
| H | assistant | Phase-by-phase record of the June–September history (`docs/history/`) | Every phase with goal, real evidence, reason it ended |
| M3 | assistant | Char devices complete; ramfs page-cache boundary blocked; `null_blk` no-storage completion complete | Live fd and request queue cutovers, fault fallback and return to native in KVM |

Done: K (kernel delta reduced to L1, `554d10e`), E2 (ownership analysis,
`experiments/e2-ownership/`), contributor duty (differential for every passing
generated package — char `a4f0b07`, dummy `78f18d0`, veth `e4c04b92` — plus
the `experiments/a-asm` inventory `1460542`, extended to the whole kernel
image `14f7b59b` and cross-referenced against P's lowering table `53ba6be9`).
Paused: X (paper draft
`d439246`; experiments first). Stopped: C, E3, T (hand-written components).

## Key results so far

- Kernel delta is L1-only, unsigned, upstream 1M complexity limit (`configs/KERNEL-DELTA.md`).
- `make kvm-test` passes in real 4-vCPU KVM; shared minimal kernel builds in ~4 min (`93f58ea`).
- Generated `file_operations` route carried 30,000 BusyBox pipe records in KVM; per-handle routing in kernel `b19450ad7`.
- E1: reduced pipe read/write/poll/release load on the stock upstream 7.1.8 verifier (≤112 B stack, ≤4 frames).
- E2: 12 object classes, 571 crossings → 36 transaction families; only 15.6% have a static lock/RCU scope; measured crossings per 4 KiB syscall: pipe 2/1, tmpfs 11/6.
- First source-derived component takeover (M2, `e75d6a7`, `e10ac9f`): a component compiled from the unmodified `dummy_xmit` source passed the stock verifier and took over a live device's transmit path in KVM, with fault fallback and return to native.
- G (`e3a8a97`): BTF-generated state migration round-trips a live eventfd and pipe in KVM.
- D (`86a05f5`, char kind uncommitted): `tools/difftest` replays seeded
  `pipe`, `eventfd`, block (`/dev/ram0`) and char (`/dev/{null,zero,full}`)
  traces through two adapters and diffs the full emitted byte stream. Host
  `check.sh` passes all kinds with the buggy adapter caught; real 4-vCPU KVM
  runs of every kind show 0 divergences. The char kind drives lane M3's
  source-derived `mem.c` provider through the live-fd route in KVM
  (`experiments/modules/char/run-difftest-kvm.sh`): seeds 7/300 and 99/500
  match native `mem.c` exactly. It found one real divergence — a readv whose
  total exceeded 16384 B returned only the first 16384 B because the
  provider's read budget was `steps = 4` pages with a 16384-byte clamp
  (raised to 16 pages / 65536 B; `results/m3-char-difftest-{fix2,seed99}/`).
- Layer-4 assembly inventory (contributor duty, `1460542`): `experiments/a-asm`
  scans the x86 assembly surface layer 4 must cover — 148 `.S` files / 1809
  distinct forms / 23279 occurrences and 162 `.c/.h` files with inline asm /
  936 forms / 1440 sites. Per-class totals reconcile with per-file and grand
  totals; primitive classes (entry, interrupt, context_switch, page_table,
  msr, atomics, barriers, percpu, fpu_simd, io_port, string_ops, syscall,
  time, crypto, alu) sum to 10595 on the arch surface (9840 `.S` + 755
  inline; after directives, symbol/frame/CFI macros, stack-frame push/pop,
  data-movement and branch mnemonics are split into their own classes; the
  `.S` table is matched case-insensitively so its uppercase executable macro
  alternatives — `LOCK_PREFIX`, `POP_REGS`, `SAVE_ALL`, `SWITCH_TO_USER_CR3`,
  `PMDS`/`KERNEL_PAGES`, `CLAC`/`STAC` — are reachable rather than dead). The
  `--whole-tree` scans add the x86 asm outside `arch/x86` that the x86 build
  also compiles
  (ISA-split .S and the kernel-image `.c/.h` inline sites);
  committed as `SUMMARY-nonarch.md` / `SUMMARY-nonarch-C.md` and described in
  `experiments/a-asm/STATUS.md`. `form-coverage.py` cross-references the
  inline-asm inventory against P's live lowering table: 37 of 481 inline-asm
  mnemonics (993/4636 sites) are named by a table form.
  `check.sh` re-runs both arch scans and both `--whole-tree` scans, then the
  cross-surface and form-coverage analyses, and asserts all sixteen committed
  deliverables (the twelve scan outputs plus the four analysis reports) are
  reproduced byte-for-byte against HEAD in that order, that each scan
  reconciles, that the
  STATUS per-class/subtotal/grand table equals the scans, and that the
  cross-surface table has no unclassified difference.  It also asserts
  form-coverage *values* — the 481/37/993/4636 headlines and the 8
  table-only mnemonics' surface split — and the per-summary
  file/form/site totals, because the byte-diff only proves reproducibility,
  and `form-coverage.py` exits non-zero on a missing lowering table or
  inventory instead of degrading silently to all-`?` coverage.
- Generated-package differential (contributor duty, `a4f0b07`): the auto-generated char
  package (`tools/componentizer/package/build.py` from unchanged
  `drivers/char/mem.c`, `null+zero+full` fops, mask `0xce`) takes over
  `/dev/{null,zero,full}` and matches native KVM `mem.c` with 0 divergences at
  seeds 7/300 and 99/500. It reproduced the same read-budget defect through
  the *generator* path — `wrapper.py` still emitted `steps = 4` / 16384-byte
  clamps — so the clamp was raised to 16 pages / 65536 B there too
  (`results/omp-char-generated-20261001T192509Z/{run2,run3}/`).
- Generated-package differential, net kind (contributor duty, `78f18d0`): the `net`
  trace kind drives a live netdev through the netdev route and the generated
  `dummy` package (`net_device_ops`, mask `0x7e`) matches native `dummy0` in
  real KVM with 0 divergences at seeds 7/300, 99/500 and 1234/800. The route
  reports `component=405 linux=0 faults=0`, so every operation was dispatched
  to the compiled provider rather than falling back to native. Determinism
  required engine-owned tx counters (`dt_net_tx`/`dt_net_get_stats`) instead
  of `/proc/net/dev`, whose device counters race asynchronous background
  frames (`results/omp-net-difftest-20261002T0132{57,7}Z/`, `...013411Z/`,
  `...013420Z/`).
- Generated-package differential, veth (contributor duty): the `veth` trace kind opens
  a private `ve0`/`ve1` pair in the throwaway namespace and drives it through
  the route, so the generated `veth` package (`ndo_start_xmit` bit 1,
  `ndo_set_mac_address` bit 4, `ndo_get_iflink` bit 7, mask `0x92`) matches
  native `ve0` in real KVM with 0 divergences at seeds 7/300, 99/500 and
  1234/800. The route reports `component=190 linux=0 faults=0 mask=0x92`, so
  every operation was dispatched to the compiled provider rather than falling
  back to native. veth rejects `IFLA_CARRIER` (`EOPNOTSUPP`), so the base
  state leaves carrier to the peer; the peer stays down/unaddressed so
  received frames do not loop
  (`results/omp-net-veth-difftest-20261002T0222{24,33,46}Z/`). With char,
  dummy and veth all passing, every passing generated package has a
  differential, enforced by `tools/difftest/{packages.tsv,check-coverage.sh}`
  (run by `check.sh`): the claim is checked against the committed batch table
  `experiments/modules/batch/coverage.tsv` and every coverage table under
  `results/`, not just asserted (source-derived `null_blk` excluded).
  `check-coverage.sh` also parses `run.py`'s `FIXTURES` and rejects any
  non-source-derived fixture without a manifest row, so admitting a new
  fixture cannot silently broaden the claim.  A full-pass row outside the
  mirrored fixture set now fails the check (`OFF_ADMITTED`), as does a
  manifest row whose source no longer reaches full-pass anywhere (`STALE`),
  instead of being silently dropped; evidence must record exactly one zero
  guest exit (`GUEST_LINUX_RC=0`, bound to the run, so a replayed log with a
  stale passing line fails) and a `verdict.txt` naming `vs component(guest)`,
  the row's `difftest_kind` and its own evidence `out=` (the guest log does
  not name the adapter); every row's `package_mask` is bound to the evidence —
  net rows to the `M3_NET_STATS mask=` lines, all of which must report
  `linux=0 component>0 faults=0`, the char row to the `difftest.mask` marker
  the driver derives from the package's `method-mask.h`, and the char row
  additionally to every `M3_FOPS_STATS` line reading `linux=0` (the route's
  native-fallback count, so neither a merely-loaded package nor a later
  fallback batch that never dispatched can pass); claim, mask, faults and
  verdict path are matched as whole tokens.
  The scan accepts the old `compile` column name, and fails on
  `FIELDS_DRIFT`/`SKIPPED_TABLES` if
  `run.py`'s field names or a coverage-shaped table change, so the claim
  cannot silently shrink; a manifest with a missing column, a duplicate
  `source` row, an unknown `route` or a `kind` the batch run does not observe
  fails (`MANIFEST_*`/`KIND_MISMATCH`); each admitted source must reach
  full-pass in the committed canonical `coverage.tsv` itself, not only a
  historical `results/` table (`CANONICAL_WEAK`).
- Differential drivers fixed and re-verified (contributor duty): a source removed in
  `2edf90a1` (`cmd/ebpfos-sha256.c`) left all three char/net/veth drivers
  unable to compile at HEAD; dropping the link input (the load path no longer
  digests) restores them, and all three passing packages were re-run against
  the newest batch packages on the current build with 0 divergences
  (`results/omp-reverify-{dummy,veth,char}-20261002T2*`). The char driver now
  takes a generated package directly (`M3_PACKAGE_DIR`), and `check-drivers.sh`
  guards against the same class of breakage — it also requires each driver to
  set the component guest adapter (an active assignment, not a mention) and to
  declare a single kind matching its manifest rows.
- Generated-package differentials re-verified at the current HEAD (contributor duty):
  the three passing packages (`char` mask `0xce`, `dummy` `0x7e`, `veth`
  `0x92`) were rebuilt and re-run through their KVM drivers against a private
  kernel build at the pinned gitlink `515e6c58`, at three seeds
  (7/300, 99/500 and 1234/800), with 0 divergences and `GUEST_LINUX_RC=0` each
  (`results/omp-reverify6-{char,dummy,veth}-20261003/` plus the `-s99-`/
  `-s1234-` siblings); `tools/difftest/packages.tsv` points at those runs, so
  the differential evidence is bound to the committed kernel content rather
  than a pre-fix HEAD.  The evidence gate binds each run's trace seed to a
  `seeds` manifest cell (so the three-seed claim cannot be met by same-seed
  re-runs) and each console's `Linux version …-g<hash>` build hash to the
  current `kernel` gitlink (so a gitlink move with no re-verification fails
  the gate instead of leaving stale evidence green), and fails unknown
  manifest routes loudly (`MANIFEST_ROUTE`).
  (`kvm-run.sh` now drains the serial tty before the
  guest powers down: with `-no-reboot`, qemu could exit while the tty buffer
  still held the tail of the log, truncating `GUEST_LINUX_RC` and turning a
  real pass into a false `DIFTTEST_KVM_FAIL` — observed 4/8 at seed 1234/800
  before the drain.)  The earlier `omp-reverify3/4/5` runs are kept as prior
  re-verifications.
- Paper draft rewritten for the current design (`d439246`, `docs/paper/`).
- Source-derived takeovers in KVM so far: all six post-init `dummy` ops (M2), `/dev/null`, `/dev/zero`, `/dev/full` read/write/llseek (M3, `bc78be7`); veth traffic across takeover/rollback with a hand-written xmit (source xmit pending).
- G: quiesce + generated export/import with blocked eventfd reader and pipe writer, abort restores native (`a0d66da`).
- F (`e7401d8`): closure vs per-function both verify 4/64 — size is not the bottleneck; imports (mutex 12, spinlock 7, folio 4) and cross-function pointer types are.
- Shared blockers now assigned: spinlock sections (Z + E1), mutex (W), foreign-object handles (M1, used by M2/F), arch-port gaps for the whole-tree loop (P), arena VMA lease bug (M1).
- Algorithm change: per-effect-kind service design is frozen. Lane U builds one uniform import mechanism generated from BTF (kfunc wrapper per unresolved symbol, BTF-typed foreign pointers, acquire/release pairs, imports rebound to components or native wrappers). Z and E1 pause until U lands (last results: spin-region audit `7b9bcf3`, IRQ-save scalar transaction kernel `716cc3f15`).
- P rounds 1-4: separate arch port stays at 0/139 reaching codegen (header surface keeps growing; layouts must match vmlinux for BTF-typed pointers). P now tries x86 Kbuild IR + one generic inline-asm replacement table, retargeted to the BPF backend.
- `null_blk` no-storage takeover from unchanged source in KVM with zero new effects and zero arch headers (M3, `results/m3-nullblk-native-20261001T121028Z`).
- G: live eventfd/pipe state exported into Z's arena roots; compiled `mem.c` provider publish, failed-publication rollback and return to native (`b680bc3`).
- M1: arena lease close-path fix (kernel `7c786b7f4`) and foreign-object handle pass; brd waits for U (30 unresolved crossing kinds).
- U round 1 (`12078e0`, `13848cf`): 117 distinct imports across eventfd/pipe/brd/dummy, BTF prototypes for most, wrappers generated, but 0 bound automatically — BTF lacks ownership, lifetime, sleepability and lock semantics. Round 2 derives them from kernel annotations (`__acquires`/`__releases`, might_sleep reachability, `DEFINE_FREE`/get-put) with a guard-token acquire/release protocol.
- M2: unchanged `veth_xmit` compiled through the foreign-handle pass; plain/GRO/XDP traffic across takeover and rollback in KVM (clean-image rerun pending).
- F rerun (`21dc55c`): still 4/64 in both modes; waiting on U's bound imports.
- Automation status (honest): discovery, granularity, route generation and method compilation from unchanged source are automatic; per-target package glue (wrappers, packaging, path selection) is still lane-written. M2 now builds a package generator from ops-table BTF + planner contract; batch must be rerun with generated packages only.
- P x86-IR front end (`c481125`, `9fbb2db`): 24/139 reach BPF codegen; 0 reach the verifier yet (20 missing external BTF = U's imports).
- M3 batch (`477b97d`): 5/18 take over live instances with no new effects (reusing existing packages).
- Per-kind lock work (W mutex) stops after its current step.
- First KOperation (P, `95f9ecd`, kernel `596e8f0f5`): the verifier accepted the eBPF semantics sequence for 64-bit atomic xadd, the bound native instruction executed, and 4,000 concurrent calls matched a native atomic counter in 4-vCPU KVM.
- Algorithm comparison with measured evidence and the recommended build algorithm: `docs/algorithm.md` (`90b0e7c`). Front ends are chosen by verified coverage, not codegen reach.
- Lanes self-continue via `lane-loop.sh` (see `coordination.md`).
- Minimal BusyBox kernel: `configs/busybox-minimal.config` (tinyconfig + serial console, initramfs, ELF, devtmpfs/proc/sysfs/tmpfs, SMP, BPF/BTF/eBPFOS), `make busybox-kvm`. Without eBPFOS: 1.7 MB bzImage, 584 options, 76 s build, BusyBox runs `echo EBPFOS | cat; cat /hello` in 4-vCPU KVM (`results/busybox-min-20261001/kvm-noebpfos`). With eBPFOS it does not link yet: `services.c` uses networking symbols without `CONFIG_NET` (fix queued for M2).
- BusyBox metric on the matching image (`2abdf38f`): 82/1,021 executed functions compile to BPF, 9/1,021 pass the stock verifier. First-failure ranking: 898 unmapped x86 machine forms in the closure, 44 verifier invalid accesses, 38 inline-asm stops, 15 missing BTF. P now works only on ranking and implementing the top unmapped forms as KOperations with a rerun per round.
- 2026-10-02: the Workspace was down for about 12 hours because cleanup `d46a0ee` deleted the envbuilder Dockerfile; restored in `8da2b81` (spark-manage incident record `incident-logs/2026-10-02-ebpfos-dev-dockerfile-deleted.md`).
- 2026-10-02 20:26: the workspace volume reached 100% and all assistant runs exited at start; stale build output of stopped lanes was deleted (20G freed) and finished lanes' results are being compressed in place. Disk budget rule in `coordination.md`.
- 2026-10-03: BusyBox set on the matching image at about 163/1,021 compiled and 50/1,021 verified. Composed run still 0%: verified functions load only as probes; R builds generic per-function substitution on the kernel's ftrace-based redirection (as used by livepatch), then M2 runs the composed oracle.
- S matching-image caller-context round: the newer 990-function BusyBox trace
  on image `6660ff9e…` stays at 156 compiled and rises from 58 to 60 stock
  verifier admissions (+0/+2). Generic locked-memory root selection and
  preemption effect composition fix diagnostic unlock entries without
  changing source callee instructions. All 156 objects were loaded afresh
  in each arm in real four-vCPU KVM; no admissions were lost. This remains
  synthetic-entry admission, with no live execution or `D_L` increase.
  See [`entry-context-round.md`](../experiments/m2-busybox-set/entry-context-round.md).
- S per-CPU counter-field round on the matching 993-function trace (image
  `1ace4c65…`): generic counter lowering raises BPF objects 159→215 (+56),
  with stock admissions unchanged at 59 (+0), and no lost objects or
  admissions. All objects were loaded afresh in five real four-vCPU KVM
  guests. New objects expose 55 missing static-tracepoint BTF imports and
  one typed per-CPU pointer rejection. Corrected an observed serial-log case
  attribution bug; original logs and tables are retained. This remains
  synthetic admission with no `D_L` gain. See
  [`percpu-counter-fields.md`](../experiments/m2-busybox-set/percpu-counter-fields.md).

- S shallow pointer-field caller roots on the matching 993-function trace
  (image `1ace4c65…`), combined with the committed M3 wide-product rule:
  **221 compiled in both arms, 59→63 stock admitted (+0/+4)**. One extraction
  feeds identical unit IR to both arms; all 221 objects per arm are freshly
  loaded in six four-vCPU KVM guests. The generic diagnostic caller copies
  unknown scalar data and supplies checked child pointers through stack
  spills, preserving source callee instructions. No admissions or objects
  are lost. This remains synthetic admission, with no live takeover or
  `D_L` gain. See
  [`pointer-field-roots.md`](../experiments/m2-busybox-set/pointer-field-roots.md).

- S nested diagnostic pointer graphs on the matching 993-function trace
  (image `1ace4c65…`): **220 compiled in both arms, 63→64 stock admitted
  (+0/+1)**, adding `can_vma_merge_left` with no lost admissions. The
  generic LLVM rule follows pointer fields and direct compiled callees,
  using actual constant integer caller arguments for layout discovery;
  source bodies and unknown map scalars stay intact. Six fresh four-vCPU
  KVM guests load all 220 objects per arm. Both arms lose one codegen result
  relative to the earlier 221-object extraction (`_raw_read_lock`, inline
  assembly); this is not attributed to the rule. An initial graph variant
  gained one admission and lost another; the final layout preserves the
  latter without changing the L1 map-ownership gate. This remains synthetic
  admission with no live takeover or `D_L` gain. See
  [`pointer-graph-roots.md`](../experiments/m2-busybox-set/pointer-graph-roots.md).

- S required graph arguments on the matching 993-function trace (image
  `1ace4c65…`), using the committed signed-offset root layout (`d71f81e0`):
  **222 compiled in both arms, 65→68 stock admitted (+0/+3)**, adding the
  three interval-tree/vmap rotation functions with no lost admissions.
  The census mode preserves existing roots and also binds required inputs
  with finite LLVM-derived graphs, keeping source bodies intact. All 222
  objects per arm were loaded afresh in six four-vCPU KVM guests. Corrected
  an observed split PROGRAM status; an earlier apparent +1 was the same ELF
  admitted in both arms, so that trial is honestly +0/+0. This remains
  synthetic admission with no live takeover or `D_L` gain. See
  [`required-graph-arguments.md`](../experiments/m2-busybox-set/required-graph-arguments.md).

- S constant pointer-select layout discovery on the matching 993-function
  trace (image `1ace4c65…`): **221 compiled in both arms, 68→69 stock
  admitted (+0/+1)**, adding `is_mergeable_anon_vma` with no lost admissions.
  Actual integer caller context selects an input-layout arm across direct
  calls; source selects and function bodies stay intact. Six fresh four-vCPU
  KVM guests complete the full pair. Both arms lose `get_fs_type` codegen
  relative to the previous 222-object extraction; all previous admissions
  remain, and that shared difference is not attributed to the rule. This
  remains synthetic admission with no live takeover or `D_L` gain. See
  [`pointer-select-context.md`](../experiments/m2-busybox-set/pointer-select-context.md).

- S opaque-leaf graph fallback on the matching 993-function trace (image
  `1ace4c65…`), with committed pointer-select, array and caller-context rules:
  **221 compiled in both arms, 73→74 stock admitted (+0/+1)**, adding
  `can_vma_merge_right` with no lost admissions. Failed graph construction
  retries without allocating children for pointer fields with no inferred
  content accesses; their bits stay unknown. Existing fitting graphs, source
  bodies, key and stack allowances stay intact. All six four-vCPU KVM guests
  complete the paired census. This remains synthetic admission with no live
  takeover or `D_L` gain. See
  [`opaque-leaf-fallback.md`](../experiments/m2-busybox-set/opaque-leaf-fallback.md).

- S finite scalar caller layouts on the matching 993-function trace (image
  `1ace4c65…`), combined with committed target inlining `90eb351a`:
  **230 compiled in both arms, 76→77 stock admitted (+0/+1)**, adding
  `place_entity` with no lost admissions or objects within the pair. The
  generic root walk admits nonempty bounded scalar layouts through source
  callees; they use checked maps without pointer-field stack mirrors.
  Source bodies, unknown map scalars and verifier limits stay intact. Six
  four-vCPU KVM guests complete the census. Relative to R's earlier 231-object
  extraction, both arms share two codegen losses and one gain; those changes
  are outside the paired rule effect, and all 76 prior admissions remain.
  This is synthetic admission with no live takeover or `D_L` gain. See
  [`scalar-callee-roots.md`](../experiments/m2-busybox-set/scalar-callee-roots.md).

- S private diagnostic stack mirrors on the matching 993-function trace
  (image `1ace4c65…`): **232 compiled in both arms, 77→78 stock admitted
  (+0/+1)**, adding `set_tracefs_inode_owner` with no losses. A generic
  accessed-word hint selects bounded layouts, followed by full unknown-map
  initialization and ordinary LLVM inlining/scalar replacement. Unknown
  scalars remain unknown when used; unobserved private writes and their
  unused loads can disappear. The verifier checks the actual emitted frame
  with unchanged limits. Six four-vCPU KVM guests complete the census.
  Two codegen gains from fresh shared extraction occur in both arms and are
  outside the paired effect. Three other selected roots remain rejected,
  including the unchanged map-ownership gate. This is synthetic admission,
  not evidence of native ownership updates, live takeover or `D_L` gain.
  See [`sparse-stack-mirrors.md`](../experiments/m2-busybox-set/sparse-stack-mirrors.md).

- S affine loop endpoints on the matching 993-function trace (image
  `1ace4c65…`), with standard entry O2 in both arms: **237 compiled in both,
  87→88 stock admitted (+0/+1)**, adding `rcu_segcblist_accelerate` with no
  losses. A generic SCEV endpoint range discovers bounded pointer-array
  slots without changing source loops or memory operations. Eight-slot,
  map, key, stack and verifier limits stay unchanged. Six four-vCPU KVM
  guests complete the pair. A kernel RCU-stall dump split one case-return
  record; original raw logs show identical objects admitted in both arms,
  and the frozen reader correction removes the false loss. Shared O2 and
  extraction changes are outside the rule's paired effect. This remains
  synthetic admission, with no live takeover or `D_L` gain. See
  [`loop-endpoint-indices.md`](../experiments/m2-busybox-set/loop-endpoint-indices.md).
