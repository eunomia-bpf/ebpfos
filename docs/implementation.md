# Implementation TODO

The one current TODO for the end state in [`design.md`](design.md). Work that
existed only to mix native Linux and eBPF at run time is removed (see
"Not part of the design" there); its record is in
[`history/2026-10-06-implementation-before-end-state.md`](history/2026-10-06-implementation-before-end-state.md).
Raw evidence goes under `results/<run>/` (untracked).

## Goal

The minimal kernel that runs BusyBox, compiled automatically from unmodified
Linux source into verified eBPF components, boots and runs BusyBox with no
native kernel code except KOperations; then larger configurations.

## Headline

Two levels, both from the whole-image batch (lane WK,
`experiments/wk-whole-kernel/STATUS.md`): functions admitted on their own
out of the image's IR functions (the gradient), and closure-complete
functions (every member of the call closure admitted, no external native
dependency); then whether the kernel boots and runs BusyBox as eBPF.

## Current phase: whole-image batch, failures fixed by cluster

Course correction 2026-10-07: a week of closure-by-closure pilots, censuses
and documents (287 of 587 commits were docs) moved closure-complete only from
59 to 98 of 21,462, and nothing compiled and verified the whole image. From
now on:

1. **WK runs the whole image**: every function compiled to a BPF global
   function and verified on its own by the stock verifier against its
   callees' BTF prototypes, limits unchanged; per-function results; failures
   clustered by cause; rerun after every compiler change.
2. **Owners fix the largest cluster in their area** with a generic compiler
   rule. A rule is accepted by the increase in admitted functions in the next
   full run plus one representative differential test (KVM, native Linux run
   separately). No hand-picked small closures, no per-closure fixtures.
3. **Core first**: the core common closure (locking, scheduling, printk,
   allocation, tracepoints; `experiments/m2-busybox-set/CORE.md`) before
   subsystems; the pipe milestone follows the core.
4. **Deferred until the core is admitted**: extending the switching formal
   model beyond its obligation list, per-process kernel views (P10), new
   related-work and catalog documents, new censuses.
5. **Detour check at every review**: is WK running and did the admitted
   count rise; is each lane fixing its largest cluster with a generic rule;
   is the core first; was scope added.
6. **Lane rules** (the reasons are in [`lessons.md`](lessons.md)): WK is the
   only full run, and a quick check covers only the functions a rule touches;
   compute a rule's expected gain from WK's rows before trying it; fix your
   regressions before adding rules; one owner per idiom, design and code; a
   design-level question gets a half-page end-state rule and one stock KVM
   control before code.

Reports are short: a table of rule, functions newly admitted, differential
test. Disk is shared (125 GB): never copy the canonical IR/BTF/images; keep
raw outputs compressed.

## Lanes

| Lane | Model | Work | Oracle |
|---|---|---|---|
| WK | assistant (assistant model) | Whole-image batch: compile and verify every IR function on its own, cluster failures, derive closure-complete | `experiments/wk-whole-kernel/STATUS.md` (one page) and compressed per-function table |
| U | assistant (assistant model) | Effect rules, core first; owns per-CPU and memory model. Corrected store control checks modeled lifetime per approved design; ordinary insertion admits, but actual LRU rejects union-derived PTR_UNTRUSTED. Temporary kernel patch removed; no rollout/narrow exception. Source-derived subobject typing must pass stock global-call checks before landing. | [Matrix/CSVs](../experiments/u-imports/typed-store-modeled-lifetime-20261010.md): 41 load verdicts, one configured-field prerequisite untested; required wrong-value/authority/expired-reference negatives reject. 64/64 insertion topology snapshots and 64/64 read outputs match separate guests; LRU not executed in BPF. Per-CPU struct read/write loads admit, scalar slots/current-task slot unresolved. Zero WK gain. Existing subtraction/SHA repairs in WK compilation; loads pending. |
| V | assistant (assistant model) | Type idioms as generic compiler rules, regressions first; fixed global-array access indices use the actual extent and a nonwrapping scale. Pointer-provenance work remains held after U's typed-pointer control counterexample. | [Array bounds/CSV](../experiments/v-verifier/FIXED-ARRAY-BOUNDS-20261010.md): `open_softirq` and `amd_pmu_addr_offset` compile with bounded indices; 4,096 separate native/eBPF KVM pairs match. WK's admission delta, [varargs callers](../experiments/v-verifier/VARARGS-RESULTS-20261010.md) and the [scalar regression repair](../experiments/v-verifier/SCALAR-REGRESSION-20261010.md) remain pending. |
| P | assistant (assistant model) | Assembly-file functions through the LLVM MC lifter, core and most-reached first | Same; one differential test per instruction family |
| SC | assistant (assistant model) | Close static/indirect target sets; leading APIC read and clock read block 8,915/8,910 compiled closures. [Unavailable source effects](../experiments/sc-static-calls/effect-prerequisites.md) remain prerequisites. [Compiled-import diagnosis](../experiments/sc-static-calls/CODE-ADDRESS-IMPORTS.md): 30 of 34 scoped roots reference callback-bearing globals; function-value representation remains unresolved. | Completed WK `035509`: no SC-owned regression and no named SC barriers removed; 2,639 closure-complete overall, gains unattributed. Scoped audit repair only; no new admission or execution. |
| M2 | assistant (assistant model) | Completed WK `035509` remains joined in CORE and one-page STATUS; switching frozen. Data age audit current through 2026-10-10 09:25 UTC. Published raw retirement first, newly aged runs next; active WK excluded, DA handles the older backlog | Historical [assembly record](history/data/m2-assembly-round-20261007.tar.gz.md) and [inline-owner record](history/data/m2-inline-owners-20261007.tar.gz.md): recovered skipped saved JSON fields and full named-column cohort outcomes, preserved existing observations and report links, and retired raw after the analyses and both extracts were pushed. [Data index](history/data/INDEX.md) preserves the linked extracts and retirement. Remaining aged raw has documented input or extraction holds; no uncovered aged run or fresh build, census or execution. [STATUS](../experiments/m2-busybox-set/STATUS.md) and [CORE](../experiments/m2-busybox-set/CORE.md) retain the completed WK metrics. |
| LS | assistant (assistant model) | Current-era review through source `27bc0e18`: five new individual lessons, seven records completed and five related lessons updated; compiler/runtime work first; manual index edits preserve concurrent entries/removals; review analyses have adjacent CSV extracts | [Publication/source domains/remaining owners review, CSV and checks](history/2026-10-10-lessons-publication-and-owners-followup.md), [preceding review](history/2026-10-10-lessons-store-and-source-values-followup.md) and [October 6–10 problems](history/2026-10-06-to-now-problems.md); 12,120 history files, 32 idioms and 45 design revisions inventoried; 526 reviewed structures and 925 unique index targets checked, historical/live availability separated; source-domain effects, nullability versus publication, native completion/ownership and paired baseline/proof-work measurements keep their actual scope; later findings remain outside the frozen review cut |
| PX1 | assistant (assistant model) | Prototypes: components, switching and the runtime (live replacement, layout migration, effect ledger, waits, rollback, per-process views) | `experiments/proto/<name>/README.md` per prototype; lessons when they teach one |
| PX2 | assistant (assistant model) | Prototypes: verification and code generation (largest core functions, code quality, dispatch cost, typed-pointer model gap, loops, stack) | Same |
| PX3 | assistant (assistant model) | Prototypes: machine operations, entry and bootstrap; forty-eight measured controls published, follow-up questions below | [PX3 measurements](#px3-prototypes) |
| H1 | assistant (assistant model) | Pre-October review complete: 1,203 full commit bodies and 940 whole-document paths; latest September 24 audit rereads all 61 bodies, whole design/frontier documents and full source/fixture repairs; two new lessons and four existing records extended | [314 chronological targets](history/before-2026-10-problems.md): 311 detailed lessons and three unrelated-topic summaries; 99 original mappings retained; committed links, sections, dates, counts, unique index entries and 1,044 parent/21 kernel Git objects checked; era-end producer/join/input gaps explicitly inferred, raw guest claims attributed; no new results or execution claims |
| H2 | assistant (assistant model) | October 1–6 history complete: supplied archives, all 2,031 parent/252 kernel full commit bodies, historical designs, all 2,637 experiment Markdown revisions and all 573 supplemental idiom/implementation/tool-manual revisions; one new full-stream oracle lesson and four existing lessons extended in the final continuation | [368 dated entries linking 294 lesson files](history/2026-10-01-to-06-problems.md), with open compiler/OS obligations marked; [completed whole-document coverage](history/2026-10-01-to-06-reading.md); links, sections, dates, unique index entries, Git evidence and exact source scope checked; small explicit-path commits pushed; no new results or execution claims |
| DA | assistant (assistant model) | Retained-data review published for all 2,726 entries at the final inventory cutoff; each has analysis and CSV records; corrected retained data reread before eligible cleanup | [Data index](history/data/INDEX.md), [coverage and limits](history/data/REVIEW.md); shared inventory records 45.32 GiB freed; 365 retained entries have explicit extraction/outcome limits; 38 earlier-deleted runs have unrecoverable table-cell gaps; active WK and canonical inputs untouched by this pass |
| RW1–RW3, OM1, OM2 | — | Stopped; their documents stay as written | — |
| Q, I, R, S, M3, LK | — | Stopped | — |
| contributor duty | contributor (cluster `ebpfos-supervisor`, local-large with local-small subagents only, no assistant) | Differential tests of compiled closures against native Linux run separately | Mismatches reported as defects with the failing input |

## PX3 prototypes

Forty-eight controls measured and published individually on 2026-10-10. Native code
and entry carriers are confined to the experiments; these are prototype
observations, not WK admission gains or whole-kernel execution claims.
Every README gives its exact scope, image/compiler identity and compressed
raw path. Raw logs are compressed; inputs and images were read in place.

| Prototype | Measured answer |
|---|---|
| [KOperation instructions](../experiments/proto/koperation-instructions/README.md) | IRQ save/restore preserves IF; stock tokens enforce pairing; MSR and per-CPU delta values stay scalars. Emitted-call medians 18.72/127.63/5.38 virtual TSC ticks, including ABI glue. |
| [System-call component](../experiments/proto/syscall-component/README.md) | Five BPF instructions/40 JIT bytes, 4,096 matching inputs. Local invocation adds 9.790 ns in this run; full syscall timing is noisy. The actual verifier context representation is required. |
| [Interrupt component](../experiments/proto/interrupt-component/README.md) | 1,024 matching hard-timer calls, IRQs disabled; four interrupted softirq processing. The accepted non-sleepable type does not establish inherited IRQ state. |
| [Pre-admitted bootstrap](../experiments/proto/bootstrap-precompiled/README.md) | Exact 27-byte JIT function executes before in-guest runtime services. Native test init is 472 bytes plus host loader setup; this control does not run the Linux loader. |
| [Faulting load](../experiments/proto/faulting-load/README.md) | 56 native exception-table cases match, including actual unmapped and page-crossing addresses. Type 3 retains the initialized destination; type 20 reconstructs readable bytes. |
| [Memory ordering](../experiments/proto/memory-ordering/README.md) | Separate four-vCPU native/BPF guests reach 200,000 atomic increments. Weak store buffering occurs 46/22 times; barrier variants show zero in 10,000 trials each. No memory-model proof. |
| [Per-CPU migration](../experiments/proto/percpu-migration/README.md) | 64 migrations: retained pointers remain valid but name the original CPU. |
| [MSR fault status](../experiments/proto/msr-fault-status/README.md) | Eight native comparisons match; invalid MSR returns zero and -EIO on four CPUs, with much higher VM cost than valid reads. |
| [JIT return linking](../experiments/proto/bootstrap-jit-linking/README.md) | Mitigation-enabled constant-return JIT text depends on measured `retbleed_return_thunk`; moving exact text without the binding causes KVM shutdown. |
| [SWAPGS entry state](../experiments/proto/swapgs-entry-state/README.md) | 64 native swaps alternate mapped bases at CPL 0. Privilege does not identify active GS ownership. |
| [Boot loader stages](../experiments/proto/bootstrap-loader-stages/README.md) | Two instructions/27 JIT bytes execute before workqueue initialization and at four initcall stages; bad-pointer controls reject at all five. Early descriptor publication faults on an uninitialized anonymous inode; late publication works. Early timing remains unresolved. |
| [Syscall user memory](../experiments/proto/syscall-user-memory/README.md) | 48 native/BPF cases pass their stated contracts. Both helpers compile to 15 instructions/87 JIT bytes. Seven partial copies retain native prefixes that the BPF helper clears; nofault access fails on a valid nonresident mapping. Scalar dereference and sleeping-helper misuse reject. |
| [Inherited IRQ/RCU state](../experiments/proto/inherited-irq-rcu/README.md) | 36,864 task/hard-timer calls preserve entry IRQ, explicit RCU nesting and preemption state. Hard IRQ protection exists with nesting zero; balanced local scopes admit, four unowned or unfinished scopes reject. |
| [Message publication](../experiments/proto/message-publication/README.md) | Direct acquire-load/release-store fail Clang 18 BPF v3 selection. A stronger 58-instruction/299-byte component and native acquire/release show zero stale reads; deliberately reversed publication exposes 7,164/807 native/compiled stale reads. Compiler-order-only x86 controls are also clean, so they do not distinguish barrier fidelity. |
| [Barrier scratch contention](../experiments/proto/barrier-scratch-contention/README.md) | 21 million native/compiled locked operations preserve values. Four-worker shared versus isolated median costs are 50.612/6.170 ns native and 53.441/13.863 ns compiled; adjacent distinct words also contend. A 19-instruction/98-byte component retains its locked instruction. |
| [Stack barriers and nested entry](../experiments/proto/stack-barrier-entry/README.md) | Six instructions/51 JIT bytes retain a stack barrier; 2,074 actual hard-timer interruptions with the compiled word live preserve values. Shared-word control exposes 2,104 outer errors. OR-by-zero loses the verifier index range; compiled/native `smp_mb` median calls are 32.367/20.110 ns including carrier work. |
| [Private stacks and nested entry](../experiments/proto/private-stack-entry/README.md) | A 99-instruction/433-byte private-stack entry skips 2,159 of 2,176 nested timer attempts via the stock guard. Distinct instances deliver all 2,058 correctly. Intentional guard bypass corrupts the entry-kind spill and misclassifies 2,115 outer calls. |
| [Early BTF and call registration](../experiments/proto/bootstrap-btf-kfunc/README.md) | 28 boot admission observations: BTF parses before workqueues, but RCU calls reject until stock registration. The balanced four-instruction/37-byte component then executes; unowned unlock and unfinished scopes still reject. |
| [Interrupt RCU pointers](../experiments/proto/interrupt-rcu-pointers/README.md) | 12,288 correct compiled calls under native task nesting 1/2/3 and hard-timer nesting 0/1/2. The raw entry adds one RCU level. Local unlock revokes a saved parent's qualifier for task storage; a fresh load admits, and a scalar read through the untrusted pointer also admits. |
| [Untrusted BTF faults](../experiments/proto/untrusted-btf-faults/README.md) | 1,280 compiled calls at ten kernel addresses: typed reads return zero on unmapped and crossing loads; the helper also reports EFAULT, while native recovery retains its sentinel and fault flag. Scalar dereference and typed stores reject. Native NULL faults before exception lookup under SMAP. |
| [Narrow signed faults](../experiments/proto/narrow-signed-faults/README.md) | Sixteen v3/v4 components admit; 6,656 reads include 2,432 actual faults returning zero. Mapped sign extension matches native. Signed v4 saves two instructions at 8/16/32 bits; its probe modes survive the public bytecode dump. |
| [Fault-dependent stores](../experiments/proto/fault-conditional-store/README.md) | 3,840 compiled calls: explicit helper status preserves the native store protocol; four deliberately wrong value guesses miss 384 stores and issue 768 extra stores. A final-value comparison misses 128 valid stores when source and destination values already match. |
| [Hard interrupt faults](../experiments/proto/hard-interrupt-faults/README.md) | 3,072 compiled reads include 1,536 delivered from 768 hard timers; guard/crossing reads recover with no measured IRQ/preemption/RCU boundary changes. Native retains sentinel/flag; typed reads return zero and the helper reports EFAULT. Initial checked-index fixture rejects before execution; the closed four-case selector admits. |
| [Nested page-fault scopes](../experiments/proto/nested-pagefault-scopes/README.md) | 3,072 compiled reads and 1,536 native copies preserve explicit counts 0/1/2 in task/hard timer context. Hard interrupts disable fault handling with count zero; task count increments do not disable preemption. Initial native failure-value assumption fails; status-based copy oracle passes. |
| [Kernel nofault copy prefixes](../experiments/proto/nofault-copy-prefix/README.md) | 4,800 copies per reader and 2,400 hard timers preserve counts 0/2. Both return EFAULT on 3,008 calls, but the helper erases 16,768 completed native prefix bytes on 1,472 failures. Full buffers differ on every failure; writes beyond the requested length remain unchanged. |
| [Kernel nofault store prefixes](../experiments/proto/nofault-store-prefix/README.md) | 9,600 native stores and 9,600 compiled negative controls, including 4,800 hard timers, preserve counts 0/2. Failed bulk stores retain 16,768 completed prefix bytes; final snapshots show no extra mapped changes from faulting MOVs. The user-write helper changes no kernel bytes and typed untrusted stores reject. Initial private-call module link fails before KVM. |
| [Kernel store permissions](../experiments/proto/nofault-store-permissions/README.md) | Same-page RO/RW aliases: 3,072 native RO stores fault unchanged and 3,072 RW stores succeed; 6,144 compiled reads through the RO alias all succeed and observe the writes. 3,072 hard timers and task entries preserve counts 0/2. Presence/readability do not establish store success, and RO mapping does not establish immutable bytes. |
| [Nofault mapping transitions](../experiments/proto/nofault-tlb-transitions/README.md) | One address follows A/RO → absent → B/RW → A/RW on four CPUs: 1,152 native load/store pairs and compiled reads pass with counts 0/2 and 324 counted INVLPGs. Unflushed controls also show zero stale accesses, so invalidation necessity remains unmeasured. First run fails two inferred-hard-IPI assertions: remote callbacks can drain in IRQ-disabled task context. |
| [Immediate warmed translation access](../experiments/proto/tlb-immediate-access/README.md) | 6,144 native load/store pairs: warmed PTE changes plus MFENCE retain old translations on 2,047 loads and 3,071 stores; all 3,072 immediate-INVLPG observations match the new mapping. Counts 0/2 and task/hard IRQ boundaries are preserved. Native-only control; no shootdown or reclamation proof. |
| [Remote invalidation completion](../experiments/proto/remote-tlb-completion/README.md) | Two KVM carriers: final 384 trials / 1,152 native load/store pairs expose 383 old-page writes after PTE publication before dispatch. All post-request accesses see B before acknowledgment; all post-ack accesses also use B. Every async callback sees its CSD lock cleared before INVLPG. No reclamation or IPI-invalidation proof. |
| [NMI during SWAPGS](../experiments/proto/nmi-swapgs-entry/README.md) | 256 actual KVM NMIs with IRQs disabled and saved CPL 0: saved-privilege selection reads the other mapped owner in 64/128 entries; active-base selection reads the kernel owner in all 128. Both restore interrupted GS. Native-only boundaries; no Linux entry, user transition or BPF admission claim. |
| [SYSCALL machine handoff](../experiments/proto/syscall-machine-handoff/README.md) | 64 real CPL-3 round trips / 192 native calls: SYSCALL selects kernel privilege but retains user GS/CR3/RSP; SWAPGS alone reads the other physical page and still places scratch on the user stack. Explicit CR3/RSP selection yields 64 correct calls and zero extra user-stack changes. Native-only, broad fixture mappings; no Linux ABI/isolation or BPF admission claim. |
| [NMI during syscall handoff](../experiments/proto/nmi-syscall-handoff/README.md) | 256 actual NMIs during 64 CPL-3 round trips: GS-only handling makes 64 wrong-page reads and places scratch on user storage in 96 entries. IST plus kernel CR3 yields 128 correct reads and zero changed user bytes. All interrupted GS/CR3/RSP/selectors restore. Native-only shared mappings; no Linux entry, private BPF stack or isolation claim. |
| [Queued NMI and IST reuse](../experiments/proto/nmi-queued-ist/README.md) | 64 pairs / 128 actual KVM NMIs: queued requests remain pending and blocked through the first assembly tail; second frames save the original main RIP/RSP. All bodies reuse the same IST scratch address, with depth one and 128 intact word sets. Native-only nonfaulting returns; exceptions and private BPF stacks remain open. |
| [Exception return inside NMI](../experiments/proto/nmi-exception-return/README.md) | 128 actual NMIs / 64 UD2 faults: exception IRETQ permits depth-two NMI entry while outer locals/frame remain live. Fixed IST overwrites four outer words and 12 saved-frame words in all 32 trials; separate IST storage preserves both in 32 controls. Both halt before outer return; native-only, no complete NMI protocol or BPF admission claim. |
| [Private stack at NMI entry](../experiments/proto/private-stack-nmi/README.md) | 768 actual NMIs with task IRQs disabled: the stock guard skips all 256 same-program NMI calls; distinct instances execute all 256 correctly. Both admit at 215 instructions / 1,093 JIT bytes with 344-byte private frames. Three runs retain the failed APIC self request and unexported-wrapper link failure. |
| [Private caller/callee stacks during NMI](../experiments/proto/private-stack-subprogram-nmi/README.md) | 768 actual NMIs: independent instances complete 256 caller/callee pairs without word or caller-pointer errors; shared entry skips 256. Stock admission uses separate 320/448-byte private frames, 591 instructions / 2,986 JIT bytes. Two earlier observer failures expose image/module member-offset drift. |
| [User stores at actual syscall entry](../experiments/proto/syscall-user-stores/README.md) | 63 native/BPF cases: the 30-instruction/160-byte helper matches native nofault writes; each retains 120 prefix bytes across 15 EFAULT cases. Untouched RW pages fail without residency, while native faulting copies succeed. Direct scalar stores reject. |
| [Saved task registers at syscall entry](../experiments/proto/syscall-task-registers/README.md) | 192 real entries match six arguments and return state. Raw helper typing admits 55 instructions / 799 bytes; trusted BTF entry admits 51 / 260. Casts, scalar task arguments and register writes reject. Separate load-only JIT inspection finds 13 versus zero field-load checks despite normalized public modes. |
| [Bounded user strings at syscall entry](../experiments/proto/syscall-user-strings/README.md) | 153 native/BPF cases: string readers stop before an unmapped page in 15 NUL controls, while fixed-length reads fault. Final-slot NUL and truncation return the same 16; 14 equal-string comparisons have different destination tails. Native failures retain 120 prefix bytes that the helper clears. Both components admit at 38 instructions / 194 JIT bytes. |
| [User stores in interrupt context](../experiments/proto/user-store-interrupt-context/README.md) | 576 calls / 192 hard timers: native and the one 22-instruction / 128-byte helper component agree in IRQ-enabled/disabled task entries. Hard entries keep the user task/mm but the helper refuses all 96 with EPERM; native writes 768 bytes. IRQ state alone does not identify helper permission. Two host setup failures retained. |
| [Verifier bootstrap clock](../experiments/proto/bootstrap-before-scheduler/README.md) | Seven KVM boots: five pre-timekeeping loads fault at the verifier’s initial clock read; after timekeeping, PID 0 with IRQs disabled admits two instructions / 27 JIT bytes and returns 74565. Invalid-pointer controls reject in both working boots. Four host failures retained, including a live-header compiler-input race. |
| [Parent replacement under RCU](../experiments/proto/rcu-parent-reload/README.md) | 256 native trials / 128 hard timers: all 128 replacements retain generation 1 through the saved pointer but return generation 2 through a reload; all stable controls agree. Ending a nested local scope while retaining outer protection does not make a reload equivalent. Zero observed premature retirements or context changes; no BPF admission claim. |
| [Async CPU-call record reuse](../experiments/proto/async-call-record-reuse/README.md) | 128 native pairs / 256 hard IPIs: all 64 early reuses return zero and complete the new callback while the old one remains active and later writes its old page. All 64 joined controls avoid overlap. A reusable queue record and its new acknowledgment do not complete the older captured invocation; no BPF admission claim. |
| [Non-temporal completion publication](../experiments/proto/non-temporal-completion/README.md) | 150,000 native trials / 1,200,000 word observations: MOVNTI plus release or `smp_wmb()` exposes 29,972/29,958 stale trials each out of 30,000; `wmb()` / SFENCE and ordinary-store controls have zero. One interleaved shutdown notice is recovered exactly with gzip checksum validation; original transport failure and raw retained. No BPF admission claim. |
| [Per-CPU context exclusion](../experiments/proto/percpu-context-exclusion/README.md) | 320 native trials: migration-disabled readers sleep while another task changes the same CPU slot; hard timers also change it under migration or preemption disable. Task and IRQ masking controls delay their respective writers. All saved/fresh pointers agree; no BPF admission claim. One archive insertion recovered with original failure retained. |
| [Softirq entry and deferral](../experiments/proto/softirq-entry-deferral/README.md) | 128 native trials / 128 hard timers and tasklets: all 64 bottom-half-disabled readers report the legacy softirq bit while remaining tasks; queued work stays pending through inner release. Actual tasklets have serving-softirq state with IRQs enabled. Preemption disable alone permits them; IRQ disable delays the timer. No BPF admission claim. |
| [INVLPG completion ordering](../experiments/proto/invlpg-completion-order/README.md) | 75,000 native trials: MOVNTI → INVLPG → flag has zero stale trials; INVLPG → MOVNTI → flag has 14,943/15,000 despite later alias probes following the new page. Unfenced publication has 14,941/15,000; SFENCE control has zero. Pages stay allocated; no BPF admission or reclamation proof. |

Next prototype questions: a smaller bootstrap initialization closure than the
measured Linux prefix; prerequisites for registering pointer-taking and sleepable calls earlier
in bootstrap; compiled saved-parent use during concurrent replacement; completion-publication
ordering across multiple remote CPUs;
private-stack behavior under NMI-to-NMI nesting; acquire/release controls on a
weaker memory model. These are still open and should remain small controls, with the raw
limitations stated.
