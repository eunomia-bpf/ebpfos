# Lessons

One file per trap or learned fact. Read after [the design](design.md) and [the implementation plan](implementation.md). Each file records evidence, inferred causes, design trade-offs and the location of the current rule. Raw results paths identify historical artifacts; their presence today is not assumed.

Add a new finding with its implementation commit; update the existing lesson when the same trap recurs. Rules remain in AGENTS.md, design.md or implementation.md; detailed idiom arguments remain in docs/idioms/. The [first history review](history/2026-10-10-lessons-review.md), [its continuation](history/2026-10-10-lessons-review-continuation.md) and [ordered end-state review](history/2026-10-10-lessons-end-state-review.md) record prior scope and coverage. The [current continuation](history/2026-10-10-lessons-current-continuation.md) extends the full review through source `e9bd3a3d`, with current compiler/runtime findings first and short earlier-workload records afterward. Later lanes’ additions remain in this shared index.

## Compilation and lifting

- [Operator precedence made a register guard reject every normal opcode](lessons/generated-guard-precedence.md) — A generated predicate can look like a list of valid opcode cases while its final condition applies to only the last case.
- [Component boundaries were mistaken for loaded BPF subprogram boundaries](lessons/loaded-subprogram-partition.md) — The stock verifier sees subprograms formed by actual pseudo-call targets after relocation, not the project’s component layout.
- [A loop cut did not establish transport of its live resources](lessons/continuation-live-resource-transport.md) — A continuation boundary must preserve every live reference, mapping, early exit and ordered effect.
- [Freelist storage overwrote a constructed slab payload](lessons/slab-constructor-freelist-storage.md) — Allocator bookkeeping and the object constructor can write the same storage.
- [Rebasing a frozen initializer could overwrite live state](lessons/frozen-initializer-runtime-state.md) — A rebuilt code or data layout invalidates embedded initializer addresses.
- [A timed loop guard could skip Linux work](lessons/timed-loop-truncation.md) — Termination within a time slice does not establish completion of a Linux traversal.
- [An unresolved call placeholder executed as a self-call](lessons/unresolved-call-placeholder.md) — Deferred iterator records had no executing target; constant-return repair was withdrawn.
- [A sentinel-loop countdown overwrote the lookup result](lessons/sentinel-loop-result-clobber.md) — Stale byte layout and a shared result register broke a counted lookup.
- [Changing the loop API did not establish the length bound](lessons/loop-api-without-length-bound.md) — Callback syntax left canonical memset with an unconstrained length.
- [Moving the verifier frontier did not compile Linux](lessons/successor-verifier-frontier.md) — The execve successor accumulated bytecode repairs and verifier changes without passing BusyBox.
- [Product generators reappeared after removal](lessons/product-generators.md) — Python and regex code generation needed replacement by LLVM and BTF compiler passes.
- [Assembly spelling is not an instruction semantics](lessons/exact-text-assembly.md) — Exact-text rules gave tiny gains and failed to cover operand, flag and section behavior.
- [Empty assembly was counted as an unmapped machine instruction](lessons/empty-asm-preflight.md) — Correcting 49 excluded closures repaired the original global census.
- [Whole closures hid local compiler progress](lessons/per-function-compilation.md) — Per-function units expose failures while complete callee closure remains a separate requirement.
- [Separate census and execution pipelines produced incomparable counts](lessons/two-pipelines.md) — One compiler path needed to carry the same source object through measurement.
- [Per-message fixes did not generalize Linux idioms](lessons/idiom-census-before-patches.md) — Generic designs must distinguish candidate patterns from actual failure causes.
- [A select condition was mistaken for the selected value's origin](lessons/value-flow-versus-control-dependence.md) — Census ancestry confused select conditions and GEP indexes with value transfer.
- [Static-call trampolines are mutable bindings](lessons/static-call-bindings.md) — Decoding an initial trampoline target did not close Linux’s runtime target set.
- [One LLVM module did not contain every possible callback](lessons/module-local-callback-closure.md) — A linked two-module counterexample disproved signature-wide dispatch over one module’s candidates.
- [LLVM callx was not stock-verifier input](lessons/indirect-callx.md) — Function-pointer calls require a closed, typed dispatch before BPF code generation.
- [Native call ABIs exceeded BPF registers and return forms](lessons/bpf-call-abi.md) — Wide arguments and aggregate returns needed generic compiler lowering.
- [Bound public aggregate calls still needed ABI lowering](lessons/public-aggregate-call-binding.md) — Public visibility had excluded fixed definitions from faithful result inlining while their standalone export ABI remained unsupported.
- [Unlifted x86 constraints reached LLVM BPF](lessons/assembly-backend-residue.md) — Register and condition-code errors were lifting failures, not verifier rejections.
- [LLVM 18 BPF did not emit a plain fence](lessons/llvm-fence.md) — A memory-ordering operation cannot be discarded to get code generation.
- [Clang 18 BPF v3 could not select acquire/release loads and stores](lessons/llvm18-acquire-release-selection.md) — Retained source ordering still failed backend selection; stronger locked scratch operations were only a diagnostic substitute.
- [Making shared globals private let O2 erase their behavior](lessons/shared-state-extraction.md) — Extraction changed visibility before verification ever saw the source accesses.
- [Extracting a caller left its source global as an extern](lessons/extracted-global-definition.md) — A retained declaration lacked the initializer and storage definition needed by the differential load.
- [Linking entries collided on compiler-private storage names](lessons/compiler-private-storage-identity.md) — Private result maps needed distinct identity while shared source globals stayed shared.
- [Exception-table types had different recovery semantics](lessons/exception-table-types.md) — User-copy, padded-word and MSR fixups could not share one generic recovery rule.
- [LLVM MC silently ignored explicit .reloc](lessons/explicit-relocations.md) — Bare instruction encoding omitted source relocation meaning.
- [Non-text section sequences looked like executable instructions](lessons/nontext-sections.md) — Section data and push/pop directives needed interpretation before MC binding.
- [MC expressions outlived their parser context](lessons/mc-parser-lifetime.md) — Release-mode comparisons missed a real compiler use-after-free.
- [Instruction values alone did not preserve machine effects](lessons/machine-flags-and-atomicity.md) — Flags, widths, addresses, DF and LOCK semantics needed explicit lifting.
- [A replacement wrapper changed the caller observed by source code](lessons/source-caller-observations.md) — RETURNADDR needed the source caller context across nested and resumable calls.
- [Feature selection and the native oracle had to match the guest](lessons/configured-machine-features.md) — Configured alternatives and unsupported AVX instructions limited conclusions.
- [Lifting vector code exposed BPF stack limits](lessons/assembly-stack-and-vectors.md) — Emitted IR was progress, but large private frames still failed stock-scale compilation.
- [Optimization reconstructed an unsupported dynamic copy intrinsic](lessons/memory-loop-idiom-reformation.md) — O2 recreated memcpy or overlapping memmove after the first expansion.
- [A valid high-alignment copy crashed LLVM’s BPF expander](lessons/bpf-memcpy-access-alignment.md) — Supported access alignment preserved full copies while large lengths still needed loops.
- [A helper scratch slot became a dynamic BPF stack allocation](lessons/static-helper-scratch-allocation.md) — DIV remainder storage at conditional callsites failed backend emission.
- [More loop coverage exceeded the BPF stack limit](lessons/iterator-scope-stack-growth.md) — Disjoint source leaves could reuse iterator storage after balanced cleanup.
- [Equivalent loop counts lost verifier index bounds](lessons/loop-scalar-range.md) — Pointer-loop normalization could break a scalar countdown that already carried useful bounds.
- [A valid FIFO occupancy check did not establish the copy index bound](lessons/kfifo-variable-copy-bounds.md) — Specialized local copies passed while persistent variable-length copies still rejected.
- [Re-entering a loop could reload a value the source captured once](lessons/checkpoint-scalar-snapshots.md) — Mutable pre-loop loads and calls needed retained scalar snapshots.
- [An iterator exhaustion edge left loop exit PHIs incomplete](lessons/checkpoint-exit-phi.md) — Added cleanup predecessors needed the source's last-iteration values.
- [Bounded lowering truncated valid Linux I/O](lessons/loop-caps-short-io.md) — Source quantum limits needed faithful continuation rather than shorter results.
- [Correct source types disappeared during LLVM transformations](lessons/debug-type-recovery.md) — Metadata repair needed to preserve compile units, scopes and actual optimized ABIs.
- [Substring parsing changed unsigned BTF enums into signed values](lessons/btf-integer-encoding.md) — The SIGNED test also matched UNSIGNED in 28 historical signatures.
- [Stale purity attributes erased real call effects](lessons/optimizer-attributes-effects.md) — Dead returns and old memory(none) promises did not justify removing work.
- [Debug storage extents did not always match linked ELF](lessons/btf-storage-extent.md) — Discarded variables, duplicate DATASEC entries and pre-LTO sizes broke BTF loads.
- [Globalizing maps did not repair section relocations](lessons/map-section-relocations.md) — Two-map controls caught a relocation still naming the wrong storage object.
- [Kernel IR wrappers need matching LLVM module flags](lessons/px2-wrapper-module-flags.md) — The diagnostic wrapper module declared a different wchar ABI from the canonical kernel IR.
- [Fault recovery does not supply a result value by itself](lessons/unmapped-load-register-retention.md) — The native fixup skipped an instruction and preserved the destination’s earlier value; explicit initialization produced zero.
- [Immutable table bounds lost through quotient arithmetic](lessons/immutable-table-bounds.md) — Packing logical cells removed a table-folding limit without inventing memory authority.
- [Safe MSR recovery preserves both value and error status](lessons/msr-safe-fault-status.md) — The invalid-MSR exception handler returned zero and -EIO, unlike ordinary MOV recovery.
- [Derived addresses lost the callable-storage effect](lessons/callable-storage-derived-pointers.md) — A variable record address was classified as data-only after its source object transported code.
- [A missing producer write looked like a pointer-verifier failure](lessons/dropped-out-parameter-effects.md) — The caller read a zero-initialized field because the transformed callee never wrote it.
- [Spills preserved a register class but lost its caller-frame identity](lessons/caller-frame-origin-through-spills.md) — An effect tracker stopped attributing the callee write after a frame pointer was spilled and reloaded.
- [Widening an unsigned value lost the intended 32-bit sign](lessons/signed-width-after-widening.md) — The retired executor treated signed 32-bit shifts and comparisons as positive 64-bit values.
- [Internal device numbers did not match the userspace map-key ABI](lessons/device-number-abi-encoding.md) — Kernel s_dev and stat st_dev encoded the same device differently.
- [LLVM’s stack diagnostic included the valid 512-byte boundary](lessons/px2-stack-diagnostic-boundary.md) — Three diagnosed frames equalled the stock limit rather than exceeding it.
- [Native extension promises did not bound independent global inputs](lessons/scalar-entry-extension.md) — LLVM relied on zeroext callers while independent stock verification supplied an unconstrained scalar.
- [The same UD2 assembly form represented warnings and terminal BUGs](lessons/warning-versus-terminal-traps.md) — Callsite exception metadata determined whether the trap could resume.
- [Linked MC branches needed virtual instruction addresses](lessons/linked-mc-pcs.md) — Section-relative branch evaluation lost cross-section targets once object relocations were resolved.
- [An inactive exception record made dead recovery code reachable](lessons/inert-exception-records.md) — A configured NOP or internal direct branch no longer had the original fault edge.
- [A resolved branch erased valid register facts](lessons/mc-branch-register-facts.md) — MC’s broad unmodeled-effect flag discarded facts that the known direct CFG edge preserved.
- [Canonicalizing unselected loops broke a later field proof](lessons/unselected-loop-canonicalization.md) — LCSSA introduced pointer PHIs even when the effect pass unrolled nothing.
- [An undefined LLVM integer argument still needed a BPF scalar](lessons/undefined-integer-call-operands.md) — Optimization left a literal undefined operand while the call prototype still required a scalar register.
- [Nested table indices describe one modular address](lessons/nested-table-modular-addresses.md) — Flattening immutable arrays must preserve row-crossing and wrapped addresses, rather than bound each index separately.
- [Source alignment and verifier storage rules are different obligations](lessons/source-alignment-versus-verifier-storage.md) — Unlocked x86 word instructions allow addresses that the stock BPF stack rules can still reject.
- [Kernel module flags misaligned the separate userspace oracle](lessons/native-oracle-module-stack-alignment.md) — The kernel’s eight-byte stack override was incompatible with the wrapper’s libc calls.
- [Weak alignment split a full-width per-CPU read](lessons/source-load-width-and-alignment.md) — Alignment one changed a source eight-byte GS read into byte loads.
- [LLVM inbounds did not bound a native array member](lessons/array-member-bounds-versus-allocation.md) — A variable address could reach an adjacent callback while remaining inside its allocation.
- [The generated global’s unnamed parameter invalidated program BTF](lessons/unnamed-btf-function-parameters.md) — A wrapper’s missing parameter metadata caused libbpf to discard the typed-contract experiment.
- [Loop state consumed preserved registers before all inputs fit](lessons/px2-call-live-value-spills.md) — Call-boundary spills depended on loop state and retained addresses as well as explicit inputs.
- [Seeing a callee did not remove its call-boundary spills](lessons/px2-visible-callee-call-boundary.md) — Stronger inferred effects left caller allocation unchanged when the call was retained.
- [The final GEP did not describe the complete constant-storage address](lessons/constant-storage-address-chains.md) — Separated row/cell addresses and dense record fields escaped the table matcher.


## Verification model

- [A verifier extension called widening with incompatible frame depths](lessons/verifier-extension-frame-invariant.md) — Changing one verifier convergence rule can invalidate invariants assumed by its internal analysis helpers.
- [A read-only-after-init value still lacked a verifier range](lessons/ro-after-init-use-contract.md) — An object’s post-initialization immutability does not tell the verifier its value, and substituting a constant does not automatically make all of its address uses legal.
- [L1/L2/L3 compatibility layers changed the proof goal](lessons/compatibility-layering.md) — Arena-isolated compatibility components preserved an intermediate architecture rather than typed static safety.
- [Runtime fallback did not supply static admission](lessons/native-fallback.md) — Checked entry and native fallback transferred unresolved compiler obligations to execution.
- [A rejected entry returned zero without recording its fault](lessons/entry-rejection-status.md) — An unwind placeholder escaped as success until invocation-local fault propagation was fixed.
- [Per-variable CPU arrays changed Linux addresses](lessons/percpu-instance-arrays.md) — A verifier-friendly representation broke the in-place per-CPU design.
- [BTF did not accept a pointer to a DATASEC](lessons/btf-datasec-pointer.md) — The per-CPU extent loaded, but its proposed producer prototype failed BTF validation.
- [this_cpu_off was a delta, not a typed section base](lessons/percpu-delta.md) — A read-only slot and scalar relocation value could not grant section access.
- [Memory bytes did not retain pointer provenance](lessons/loaded-pointer-is-scalar.md) — Loading an address word through PTR_TO_MEM yielded a scalar.
- [Repeated narrow contracts signaled a memory-model gap](lessons/typed-memory-model.md) — Per-pattern field and pointer rules could not replace one coherent typed-object contract.
- [Arena acceptance did not prove object memory safety](lessons/arena-confinement.md) — Confinement and successful casts left type, lifetime and fault semantics unresolved.
- [An arena free call returned without freeing the intended page](lessons/arena-free-representation.md) — Address-space conversion changed the value consumed by the allocator.
- [A zero-delta atomic read selected a rejected arena instruction](lessons/arena-atomic-read-selection.md) — Constant and runtime operands selected different atomic opcodes and contracts.
- [Pointer-return functions could not be BTF-global](lessons/pointer-return-globals.md) — Static caller-context checks remained necessary for real pointer returns.
- [Admitted faulting reads could return zero](lessons/fault-semantics.md) — JIT exception recovery differed from native Linux fault behavior.
- [A compiled exception path lacked the guest’s unwind support](lessons/bpf-exception-unwinder-support.md) — Noreturn terminal emission and configured bpf_throw support failed independently.
- [Privileged admission tolerated uninitialized stack reads](lessons/privileged-stack-reads.md) — A privilege-dependent load verdict did not establish defined source behavior.
- [A callable prototype did not establish its execution context](lessons/execution-context.md) — Sleeping, IRQ, RCU and per-CPU contracts had to come from real callers.
- [Address arithmetic equality did not create pointer authority](lessons/pointer-roundtrip-origin.md) — Round-trip and tag rules needed a complete original pointer graph.
- [A copied object's address was not the original Linux address](lessons/address-representation-substitution.md) — Map and arena address substitutions changed physical-address calculations and object identity.
- [A numeric counter or free call did not prove lifetime](lessons/allocation-reference-protocols.md) — Owning producers, aliases and cleanup paths had to compile together.
- [Global helpers lost caller-held preemption and RCU state](lessons/global-scope-effects.md) — Independent prototype checks could not transfer scope effects across the call.
- [Source inventories did not establish exclusive ownership](lessons/source-census-authority.md) — Missing pointer members, interior aliases and ambiguous views limited discovery claims.
- [An arena reservation was not a trapping guard page](lessons/reserved-arena-guard.md) — Allocation exclusion did not detect invalid accesses.
- [Hard interrupts can arrive during softirq processing](lessons/hardirq-nests-over-softirq.md) — The recorded failed assumption treated interrupt context bits as mutually exclusive.
- [Machine instruction results need different verifier contracts](lessons/koperation-scalar-and-irq-token.md) — integer machine results, pointer capabilities and saved IRQ-state tokens cannot share one abstract contract.
- [Context conversion remains part of a compiled entry's ABI](lessons/syscall-prototype-context.md) — The verifier rewrote source context accesses to the socket-filter runtime context layout.
- [Per-CPU object lifetime does not imply current-CPU identity](lessons/percpu-pointer-cpu-identity.md) — A valid per-CPU pointer can keep naming the old CPU after its holder migrates.
- [Field permission did not establish stored-value safety](lessons/px2-field-authority-value-type.md) — An experimental destination-field table admitted an invalid integer value into a pointer field.
- [Small loops can exhaust stock verifier proof work](lessons/px2-loop-proof-work.md) — Ten-to-fifteen-instruction fixtures reached the processed-instruction limit despite tiny static code.
- [Kernel privilege did not identify the active GS base](lessons/swapgs-active-base-state.md) — SWAPGS changed the mapped owner without changing CPL, so bounds alone missed the wrong owner.
- [Folding a signed-index bias lost the verifier’s address bounds](lessons/signed-index-bounds-folding.md) — A control for scalar extension also introduced a separate signed table-address failure.
- [Stock call-chain stack limits depended on private-stack eligibility](lessons/px2-private-stack-call-chains.md) — A possible tail call disabled the mode that admitted separate 320-byte frames.
- [A context field address was not an allowed map-key pointer](lessons/context-field-as-helper-key.md) — The policy needed a scalar copy whose stack address the helper contract permitted.
- [A user-copy helper lost the native partial prefix and byte count](lessons/user-copy-partial-prefix.md) — Normalizing errors concealed observable differences in partially completed copies.
- [A valid user mapping still failed a nofault read](lessons/user-memory-residency-and-sleeping.md) — Faulting access populated an untouched page while nofault access returned EFAULT.


## Components and switching

- [Closing descriptors did not reclaim BPF objects immediately](lessons/deferred-bpf-object-destruction.md) — Last-reference release and physical object reclamation can occur at different times.
- [File-byte continuity did not establish complete file semantics](lessons/file-byte-contract-metadata.md) — Preserving append bytes and file identity does not preserve every Linux file effect.
- [Read calls advanced the call sequence without changing file state](lessons/call-sequence-state-frontier.md) — Total call order and mutation progress are different quantities.
- [Reader failure after writer commit could invite a duplicate append](lessons/committed-writer-reader-recovery.md) — When one provider has committed an append, returning an ordinary retryable failure or replaying that writer can duplicate completed work.
- [Separate route updates exposed a mixed provider graph](lessons/graph-publication-atomicity.md) — Local compatibility of two replacements does not preserve a coupled Linux object if a caller can observe one new role and one old role during publication.
- [Matching roles did not identify the publisher owning live FDs](lessons/role-identity-not-publisher-ownership.md) — A role number or equal program bytes identifies what can be called, not who holds the live resources.
- [Enabling interrupts exposed inherited timer state](lessons/inherited-interrupt-handoff.md) — A new root can publish successfully while its interrupt handlers and inherited hardware state are not ready.
- [Cold CPU entry was invoked on CPUs already online](lessons/cold-entry-on-online-cpu.md) — A cold boot routine’s calling arguments and lifecycle assumptions cannot be replaced with zero defaults or replayed onto an already initialized CPU.
- [Moving JIT bytes missed the tail-call dependencies](lessons/jit-tailcall-dependency-closure.md) — Unrecorded program-array and counter addresses caused a placement panic.
- [Donor publication did not establish a zero-C kernel](lessons/zero-c-donor-handoff.md) — Root publication and bounded continuation left hardware and compiler dependencies open.
- [Native imports made compilation appear closure-complete](lessons/native-imports.md) — Registered native callees and D_L accounting measured a transitional route rather than an eBPF kernel.
- [Native entries and argument slots solved the wrong ABI](lessons/native-caller-bridges.md) — Native marshalling machinery did not establish compiled component callers.
- [Tracing and ops-table hooks were not a general replacement runtime](lessons/substitution-hooks.md) — ftrace, fentry, freplace and struct_ops had distinct context and lifetime limits.
- [Redirecting methods did not transfer a live object](lessons/live-object-ownership.md) — Bounded live-file results and hook demos needed honest ownership limits.
- [Per-call staging changed shared-object semantics](lessons/copy-in-staging.md) — Copy-in and delayed writeback obscured aliasing, partial effects and concurrent visibility.
- [Component grouping could not define safety authority](lessons/function-type-safety-units.md) — Functions and types replaced components as the safety and layout units.
- [A finite model was not a compiled switching proof](lessons/switching-proof-scope.md) — Conditional models exposed obligations before any complete subsystem executed.
- [Copying matching fields did not preserve their state meaning](lessons/state-layout-versus-meaning.md) — Equal-layout counter reversal passed copying and loading but failed the FIFO invariant.
- [Rollback from a stale snapshot lost completed work](lessons/switching-rollback-state.md) — Abort must preserve post-drain state and new arrivals.
- [Unregistering callbacks did not retire every code reference](lessons/effect-ledger-retirement.md) — Queued, executing and rearming effects needed separate holders and inverses.
- [Opaque pointers hid incompatible source layouts](lessons/stale-pointee-layouts.md) — Equal entry ABIs and equal record sizes did not make linked callers compatible.
- [Equal storage layouts concealed different pointer tags](lessons/btf-pointer-tag-versions.md) — Dropped user/RCU tags collided in type versions and migration contracts.
- [An exclusive component lease prevented shared arena methods](lessons/arena-map-lease-sharing.md) — Ordinary arena sharing worked while a project lease rejected the second method.
- [Path selection was not implementation ownership](lessons/namei-ownership-boundary.md) — The original VFS hook solved a narrower problem than replaceable OS components.
- [Executing pre-admitted code has fewer dependencies than loading new code](lessons/bootstrap-code-and-loader-dependencies.md) — executing already-admitted self-contained code and loading a new component have different prerequisite closures.
- [BTF layout information does not supply live-object ownership](lessons/px1-btf-migration-quiescence.md) — offsets and widths describe a transform but supply neither stable source memory nor a complete live-object registry.
- [Stop callback producers before draining their consumers](lessons/px1-effect-removal-order.md) — The timer was still a producer after work cancellation, so it could queue a fresh callback.
- [Closing entries excludes new readers but does not drain existing sleepers](lessons/px1-entry-gate-existing-sleepers.md) — Closing admission cannot finish an already admitted sleeping call.
- [Entry replay duplicates effects of a sleeping pipe write](lessons/px1-entry-restart-partial-effects.md) — The sleeping write had already published part of its source effect before interruption.
- [Retaining field values does not retain pointers into relocated objects](lessons/px1-migration-interior-pointers.md) — Scalar field copying left aliases referring to the old allocation.
- [Partial migrations require unpublished storage or undo](lessons/px1-migration-rollback-storage.md) — The in-place negative control made partial writes visible before a failed migration could commit.
- [Object operation rebinding transfers code ownership as well as dispatch](lessons/px1-object-ops-reference.md) — Replacing the operations table transferred the code reference without acquiring its owning module reference.
- [Publishing a binding is not retiring the old version](lessons/px1-rcu-publication-retirement.md) — publishing a new pointer and waiting until no old reader can execute are different events.
- [RCU protection does not make repeated binding loads one version](lessons/px1-callback-entry-snapshot.md) — RCU protected both versions while repeated loads still selected a mixed callback.
- [A timer-dependent release helper delayed an in-flight timer test](lessons/px1-timer-release-progress.md) — A switching test’s release mechanism depended on another timer wakeup.
- [JIT return thunks belong to the emitted dependency closure](lessons/jit-return-thunk-closure.md) — Mitigation-selected return code introduced dependencies absent from the source BPF graph.
- [Queued callbacks retain code and captured state layout](lessons/px1-queued-callback-state.md) — An RCU grace period completed while queued jobs still held old code and old-layout payloads.
- [Placed JIT instructions also needed matching fault fixups](lessons/jit-fault-fixup-placement.md) — Resolving text operands alone omitted the exception metadata required at the final address.
- [An invalidation reply did not establish pathname withdrawal](lessons/fuse-invalidation-visible-state.md) — Targeted FUSE notification errors coexisted with a still-visible stale cached entry.
- [A workqueue flush did not finish a self-rearming chain](lessons/px1-work-flush-generations.md) — A later work generation survived the flush that drained the preceding generation.
- [Rollback preserved state but lost a suppressed work invocation](lessons/px1-rollback-pending-work.md) — Enabling the drained old item did not recreate its rejected tail enqueue.
- [A work enqueue result did not account for source requests](lessons/px1-work-enqueue-not-request.md) — False scheduling returns covered both pending and disabled work while distinct requests still needed retention.
- [Equal BTF layouts did not establish a native call convention](lessons/btf-layout-versus-call-alignment.md) — Over-alignment changed register, hidden-return and stack placement without changing printed BTF layout.
- [Retained requests were stranded by a stale reopening check](lessons/px1-work-reopen-empty-check.md) — Preserving a request FIFO did not resume work whose scheduling decision used an obsolete empty check.
- [Re-adding a wake entry did not wake its already sleeping task](lessons/px1-wait-rebind-wakeup-gap.md) — A readiness condition survived replacement while its absent notification entry lost the wakeup.
- [Inherited execution did not make the child the policy owner](lessons/cgroup-registration-owner-order.md) — Exact-parent registration needed the attached program and registry to share an owner.
- [Re-adding an exclusive wait entry changed the next resource recipient](lessons/px1-exclusive-wait-order.md) — Preserving membership and exclusivity did not preserve the entry’s queue position.
- [Default wait-entry flags changed how many tasks a wake released](lessons/px1-exclusive-wait-flags.md) — An initializer cleared exclusivity, so the first wake did not spend the exclusive budget.
- [A recreated timer timeout did not retain its original expiry](lessons/px1-timer-deadline-state.md) — Restarting the full duration after migration shifted an outstanding one-shot deadline.
- [A passed deadline was still an outstanding notification](lessons/px1-overdue-timer-notification.md) — Skipping the overdue rearm lost the event even though its payload and expiry were retained.
- [One periodic timer notification contained several expiries](lessons/px1-periodic-expiry-count.md) — Restoring phase still lost progress when the reader counted readiness instead of Linux’s expiry count.
- [Restoring a timerfd schedule did not restore its unread count](lessons/px1-timer-disarm-unread-count.md) — Disarming cleared accumulated expiries that the saved deadline and interval did not contain.
- [Reusing a descriptor number did not preserve its epoll watch](lessons/px1-epoll-file-identity.md) — Replacing the watched file removed its registration even while the new timer retained unread readiness.
- [Placed code and fault lookup records outlived their retirement check](lessons/jit-placement-concurrent-lifetime.md) — Three kernel oopses coexisted with a passing concurrent-placement probe.


- [A timer alias kept its old epoll watch alive after replacement](lessons/px1-epoll-alias-watch-lifetime.md).

- [Moving a cold frame did not reduce this verifier's proof work](lessons/px2-cold-outlining-proof-work.md).

- [Inherited protection does not own a local unlock](lessons/inherited-protection-and-local-unlock.md).

- [Rebinding a one-shot watch changed its delivered state](lessons/px1-epoll-oneshot-rearm.md).

- [Exported loop labels changed the native branch encodings](lessons/px2-exported-loop-branch-encoding.md).

## Measurement

- [An oracle required initial values after the protocol had advanced](lessons/protocol-oracle-phase-state.md) — A valid staged or retained protocol state can be mistaken for corruption when a test assumes every auxiliary field is still zero or every local operation starts the global sequence.
- [A scalar lookup in tuple keys produced a false negative](lessons/diagnostic-set-key-shape.md) — A diagnostic can deny that a transformation affected an instruction merely because it compares the wrong key shape.
- [A runtime checksum was not an independent mutation witness](lessons/self-reported-forensic-witness.md) — The mechanism under test cannot establish that its fault provider mutated private state merely by printing its own checksum.
- [A prefix of the final file could still be a stale read](lessons/final-prefix-stale-read.md) — A read can return an old but otherwise valid prefix of the eventual file.
- [Tracer arrival order did not define syscall real-time order](lessons/tracer-arrival-versus-real-time.md) — The order in which a tracer receives stopped-process events is not necessarily the application’s invocation/response order across CPUs.
- [Several writers shared one serialized open file description](lessons/shared-ofd-false-concurrency.md) — Multiple processes or vCPUs do not establish concurrent provider execution when all writers share an open file description whose position lock serializes the path.
- [Regex parsers disagreed about the same LLVM traversal census](lessons/regex-ir-census.md) — Counting an LLVM pattern that spans PHIs and latch loads requires the real control-flow and value graph.
- [Dropping malformed records turned missing calls into a success claim](lessons/malformed-records-erased-obligations.md) — An invalid metadata record must not disappear from the denominator of an execution claim.
- [Instruction numbers belonged to different transformed artifacts](lessons/instruction-coordinate-domains.md) — A verifier log index, packed instruction number and LLVM ordinal need not identify the same instruction.
- [A failed state read was replaced with plausible zeros](lessons/unreadable-state-zero-fill.md) — A failed diagnostic read must remain unknown.
- [Publication success was reported as workload success](lessons/publication-workload-oracle.md) — A root publication, a running virtual machine or a repository test pass does not establish that the requested application executed.
- [A successful callee was mistaken for the named root](lessons/global-verification-attribution.md) — Own-body admission needs the stock verifier’s success for that function.
- [Crossing failure causes with idiom sets hid the largest cluster](lessons/failure-cause-clustering.md) — Candidate labels fragmented one compiler cause into many rows.
- [A resolved name was counted before its targets were followed](lessons/barrier-dependency-closure.md) — Static-call graph correction reduced an apparent 4,998 removals to 53.
- [A -524 test-run return was not execution](lessons/test-run-not-execution.md) — Stock admission and unsupported syscall test-run needed separate results.
- [Synthetic probes were counted as source admission](lessons/source-less-admissions.md) — Specialized or empty entries did not establish the original function body.
- [The verifier checked a different program from the one executed](lessons/verified-executed-program-divergence.md) — Substituted pointer values and missing calls invalidated the successor’s claimed verifier progress.
- [Different cohorts and recipes were compared as one compiler delta](lessons/measurement-identity-drift.md) — Changing inputs, source selection or execution windows invalidated causal gains.
- [Restoring a base archive overwrote newer compiled objects](lessons/archive-overlay-order.md) — Wrong extraction order replaced 66 deltas before the replay was corrected.
- [Two assembly scanners classified the same instruction differently](lessons/assembly-census-class-parity.md) — Correct totals concealed inconsistent subtotals and stale prose.
- [Interrupted or interleaved serial output changed verdict accounting](lessons/guest-output-attribution.md) — Missing records and printk fragments were not compiler rejections.
- [A concurrent probe shared progress and lost observations](lessons/probe-counter-concurrency.md) — Per-CPU progress and atomic test accounting repaired bounded loop fixtures.
- [Stale BTF IDs could bind the wrong KOperation](lessons/descriptor-id-drift.md) — Raw load success with an old numeric descriptor was not semantic admission.
- [An adapter or fixture failure was not an application result](lessons/workload-oracle-boundaries.md) — Earlier workload repairs showed why complete semantic observations matter.
- [Background packets contaminated a deterministic network oracle](lessons/network-background-counters.md) — Device counters included ARP and IPv6 frames outside the submitted trace.
- [Call-shape and noisy timings did not establish product speed](lessons/performance-attribution.md) — Clock selection, baseline compilation and workload windows affected comparisons.
- [Experiment caches had to retain the actual stock evidence](lessons/offline-cache-validity.md) — Unchanged source labels were insufficient for safe verdict reuse.
- [Direct binding and retirement are different performance questions](lessons/px1-direct-binding-retirement-cost.md) — cheap ordinary direct dispatch and expensive patch/drain work are separate performance properties.
- [A direct-call baseline can include different tail-call optimization](lessons/px2-native-tailcall-comparison.md) — The compared compilers used different call/return structures despite similar C dispatch.
- [Function numbers belong to one prepared module](lessons/px2-prepared-inventory.md) — The numeric inventory described an older prepared module, so extraction selected another body.
- [Verbose verifier logs can fail a valid timing load](lessons/px2-verifier-log-capacity.md) — The output buffer filled during verbose verification, independently of the instruction/state budgets.
- [Worker overlap and weak controls matter in an ordering experiment](lessons/litmus-negative-controls-and-start.md) — A clean relaxed control reflected insufficient overlap rather than proof of a barrier.
- [A clean x86 message-passing control did not distinguish ordering variants](lessons/x86-message-publication-controls.md) — Identical native instructions made zero stale reads unable to demonstrate an added barrier’s effect.
- [Optional program-BTF fallback changed the verification experiment](lessons/px2-optional-program-btf.md) — Loading after BTF failure tested caller-context checks instead of the intended global contracts.
- [Syscall-driven re-entry did not establish kernel continuation cost](lessons/bounded-step-context-and-cost.md) — A resumable recurrence matched native values but did not preserve arbitrary kernel contexts.
- [A 32-bit test-run result could not carry a 64-bit sentinel](lessons/test-run-return-width.md) — The oracle compared the narrow syscall result with a full-width memory word.
- [An ext4 mount could still have memory-backed or shared-host storage](lessons/benchmark-storage-backing.md) — The visible filesystem type concealed the actual timed I/O substrate.
- [A page cutoff hid required low-frequency failure causes](lessons/cause-table-mandatory-blockers.md) — A correct full ranking could still publish a misleading truncated cause table.
- [Emitting frequently called bodies did not make their JIT cost measurable](lessons/hot-functions-without-executable-closures.md) — Seven hot-function objects stopped at unresolved real callees before verification or timing.
- [Function-entry frequency did not identify time spent in the kernel](lessons/trace-frequency-versus-cpu-time.md) — A complete entry trace ranks calls for one workload, not their cycle cost.
- [A regular-file mknod reached FUSE create rather than mknod](lessons/regular-file-create-callback.md) — The engagement check expected the userspace syscall name to identify the filesystem callback.
- [A passing unchanged-mapping test missed DMTCP’s restart scan bug](lessons/dmtcp-restart-buffer-scan.md) — A pointer-sized scan bound concealed the changed restart environment from PathTranslator.
- [Readdir policy invocations exceeded the names returned](lessons/readdir-candidate-retries.md) — A buffer-full candidate was observed before the actor rejected it and retried it.
- [The oracle parser required a JUnit attribute pytest did not emit](lessons/optional-junit-file-attribute.md) — Exact expected test outcomes were rejected because their optional file field was absent.
- [Root reads did not test ConfigMap’s permission behavior](lessons/configmap-consumer-credentials.md) — Mapped ownership and retained supplementary groups invalidated the initial permission oracle.
- [A missing preload library did not identify the plugin doing translation](lessons/dmtcp-internal-plugin-activation.md) — DMTCP’s internal PathTranslator worked while an obsolete launcher option tried to preload absent code.
- [An unused post-destroy lookup had disabled the baseline’s normal cache](lessons/sandboxfs-baseline-cache-ttl.md) — Immediate disappearance was outside the Bazel workload but forced sandboxfs metadata caching off.
- [The FUSE baseline cached more than the focal policy objects](lessons/fuse-cache-scope-confound.md) — Alternating boots could not remove a systematic lower-filesystem and page-fault asymmetry.
- [Recording teardown did not establish when it happened](lessons/continuation-teardown-event-order.md) — The descriptor-continuation oracle needed teardown between directory open and the first relative operation.
- [A typed helper result did not prove single-instruction emission](lessons/typed-helper-versus-instruction-emission.md) — The per-CPU control’s JIT still called a native selector despite accepted pointer typing.
- [Zero BPF stack storage still produced a machine frame](lessons/px2-jit-zero-stack-frames.md) — The stock x86 JIT’s prologue and epilogue remained even for tiny stackless BPF callees.
- [Early boot clock differences hid loader work](lessons/early-boot-timing-resolution.md) — Zero durations before the clocksource switch did not show free verification or JIT compilation.
- [Thousands of sequential cases left one argument untested](lessons/multivariate-input-sampling.md) — Mixed-radix seeds stayed on one input axis and missed the decoder’s other return.


## Infrastructure

- [New result fields broke formatting and literal-order consumers](lessons/generated-result-format.md) — A generated report can fail even after the tested operation succeeds if its format arguments or consumers’ literal field sequences are out of sync.
- [Simultaneous source and target maps exhausted the guest](lessons/migration-peak-residency.md) — A replacement’s peak memory includes the live source, privately prepared targets and temporary conversion state.
- [A two-digit writer label violated the workload’s fixed record format](lessons/fixed-width-workload-records.md) — A failing correctness oracle can originate in invalid new fixture data before the new mechanism is exercised.
- [Image-wide roles were checked against a different request’s bound](lessons/resource-bound-scope.md) — A size limit applies to the object it protects.
- [A file mapping did not freeze the ELF bytes being validated](lessons/loader-input-snapshot.md) — MAP_PRIVATE is not an immutable read snapshot of a concurrently changeable file.
- [Delaying affinity verification did not repair malformed QMP requests](lessons/vcpu-affinity-control.md) — A timing delay cannot fix a controller that never completes its protocol.
- [Generated dependency files retained the old workspace path](lessons/dependency-files-old-workspace.md) — A relocatable source checkout can reuse nonrelocatable generated dependency files.
- [An earlier root build left generated files unwritable](lessons/generated-build-file-ownership.md) — Reusing generated products across users can stop an otherwise valid experiment before compilation or guest execution.
- [New test definitions appeared after the test runner started](lessons/tests-after-runner-entry.md) — A source file can contain the intended tests while its normal execution never collects them.
- [Host builds concealed unavailable freestanding library calls](lessons/freestanding-link-dependencies.md) — A loader compiled against host libc can pass while the actual static boot-stage link fails.
- [A libbpf C initializer failed the strict C++ build](lessons/libbpf-options-cxx-initialization.md) — Partial options initialization stopped the host harness before KVM, while explicit zero initialization preserved the API defaults.
- [The first map was not the arena map](lessons/map-role-versus-position.md) — Multi-map requests exposed a positional loader assumption.
- [Recorded arena aliases were absent from the page tables](lessons/arena-aliases-missing-page-tables.md) — The generated successor halted on addresses described but never mapped.
- [Canonical inputs disappeared from /tmp](lessons/canonical-inputs-tmp.md) — Lost exact IR and traces prevented comparable reruns.
- [Concurrent builds changed the artifacts a round was using](lessons/shared-build-output-races.md) — Shared library/image outputs raced and resume overwrote an initial failure log.
- [The persistent vmlinux no longer matched the saved image](lessons/changed-vmlinux.md) — A changed ELF could not redefine the canonical function denominator.
- [One process OOM killed the whole Workspace](lessons/workspace-group-oom.md) — cgroup group-kill policy enlarged the impact of competing compiler jobs.
- [Deleting the devcontainer broke the Workspace bootstrap](lessons/workspace-dev-image.md) — Repository cleanup removed an external Workspace configuration dependency.
- [Shared disk filled with duplicate inputs and raw runs](lessons/disk-pressure.md) — Canonical copies and small-file overhead exhausted the 125 GB volume.
- [Repinning copied a retained library onto itself](lessons/same-library-copy.md) — SameFileError stopped orchestration before the intended measurement.
- [Kernel wording triggered an agent-session risk flag](lessons/agent-session-wording.md) — The recorded tooling interruption required clearer compiler and OS descriptions.
- [Reused output directories retained an obsolete optional report](lessons/stale-output-files.md) — Absent input left old candidate-opcodes.tsv looking current.
- [TSV output corrupted original assembly fields](lessons/report-field-quoting.md) — Tabs, newlines and quotes needed byte-preserving quoting.
- [Archiving runners can break repository lookup](lessons/archive-relocation.md) — Relocation changed the meaning of fixed-depth repository lookup.
- [Reset info buffer lengths before requesting only JIT bytes](lessons/jit-info-buffer-query.md) — The first info query left a translated-length request active without a translated output buffer.
- [Private ioctl numbers must not collide with VFS commands](lessons/prototype-module-toolchain.md) — The literal ioctl command collided with a common VFS ioctl handled before the private module.
- [Native probe modules must use the test kernel compiler](lessons/px1-module-compiler.md) — Kbuild supplied flags from the GCC-built test kernel that Clang did not accept.
- [A BPF section name can collide with a global symbol](lessons/px2-bpf-license-symbol.md) — The assembler saw the section and global variable under the same symbol name.
- [A detached wait entry’s poisoned links were not membership evidence](lessons/detached-wait-membership.md) — list_empty on a deleted entry was an invalid queue-membership check.
- [A halted Linux guest did not exit QEMU](lessons/kvm-halt-marker.md) — Completed serial evidence had to be distinguished from a live emulator process.
- [Guest BTF discovery depended on mounting sysfs](lessons/px2-guest-btf-sysfs.md) — The image contained BTF, but the minimal guest did not expose its sysfs path.
- [An incremental image retained an earlier test-context layout](lessons/px2-context-image-rebuild.md) — The source described 56 bytes while the built guest context still contained 32 bytes.
- [A remembered MSR helper name did not match the configured header](lessons/msr-safe-helper-name.md) — The first native control failed to build because the actual header exposed rdmsrq_safe.
- [Test snapshots omitted fixtures opened at runtime](lessons/test-snapshot-runtime-fixtures.md) — Freezing C++ include dependencies missed LLVM IR read by the test runner.
- [Importing the CLI module duplicated its live orchestration state](lessons/python-main-module-state.md) — A second run-module instance had no active cache, so queued replay was silently skipped.
- [A probe’s unsequenced counter update changed its branch target](lessons/probe-backedge-sequencing.md) — The generated backedge reset the visit counter instead of entering the loop body.
- [An arena probe cast a map immediate instead of its mapped address](lessons/arena-probe-address-origin.md) — The wrong input address made a coherence failure uninterpretable.
- [A store-only BPF probe still needed a defined return register](lessons/probe-defined-return-register.md) — An unwritten R0 rejected the second arena probe after the first defect was fixed.
- [Compiler progress reached a missing state-map setup](lessons/loader-skipped-state-map.md) — A newly emitted jiffies user failed in guest loading because its component .bss map was absent.
- [Clang and llc used different stack-metadata option spellings](lessons/stack-metadata-tool-options.md) — An initial diagnostic failed before measuring frames because it passed the wrong tool option.
- [Callback-field initialization did not initialize wait-entry links](lessons/px1-wait-entry-initialization.md) — The prototype’s wait helper left NULL list links that later detachment dereferenced.
- [Relative artifact paths changed meaning inside workload children](lessons/workload-artifact-path-bases.md) — Bazel, nginx and Spindle setup used artifact paths under a different directory or prefix.
- [Nginx’s default worker owner did not fit the mapped guest filesystem](lessons/nginx-mapped-guest-ownership.md) — Physical validation failed on chown before pathname selection was exercised.
- [Skipping a test suite did not make its unreadable fixtures disposable](lessons/spindle-write-only-fixtures.md) — Spindle’s serial workload still needed regular-file existence to distinguish EINVAL from ENOENT.
- [The collector looked for direct boot observations at nested depth](lessons/readdir-observation-depth.md) — All guest cells completed but a mistaken optional argument blocked publication.
- [BTF did not imply an fexit attachment site existed](lessons/tracing-btf-without-ftrace-site.md) — The retirement probe loaded but could not install a trampoline in the configured kernel.
- [DMTCP private state could not use the host-shared result filesystem](lessons/dmtcp-shared-result-mapping.md) — MAP_SHARED failed before checkpoint when runtime backing files lived beside retained logs.
- [A remaining process-group member did not establish a live Spindle process](lessons/process-group-zombie-completion.md) — The source command finished but a process-group existence check rejected cleanup.
- [A fresh ext4 filesystem was not an empty directory](lessons/ext4-lost-found-cleanup.md) — The cleanup predicate rejected mkfs’s expected lost+found after all workload files were removed.
- [Unmount success was rejected by the wrong mountpoint exit code](lessons/mountpoint-exit-status-contract.md) — The harness expected 1 where util-linux reports 32 for an existing non-mountpoint.
- [A clean Git status produced an empty report file](lessons/clean-status-empty-file.md) — The report required content where file existence was the valid condition.
- [Parsing the guest Makefile eagerly queried source Git](lessons/eager-make-guest-identity.md) — A deferred variable avoided identity lookup until the value was actually needed.
- [A PTY put the VM launcher into a stopped process group](lessons/pty-background-guest-launch.md) — The timeout expired without guest execution because QEMU inherited a controlling terminal.
- [The guest root did not provide a writable mountpoint parent](lessons/guest-mountpoint-parent.md) — The portal preflight failed before either controller when it tried to create a directory under /mnt.
- [A raw BTF fixture did not tell libbpf its pointer width](lessons/raw-btf-pointer-width-inference.md) — A custom integer name left architecture inference unknown despite a 64-bit host.
- [An L1 image from another configuration had different source layouts](lessons/configured-btf-layout-cohort.md) — Reusing a NET-enabled build for NET-disabled canonical IR produced missing field descriptions.
- [Separate globals did not form the assumed userspace structure](lessons/px2-global-map-layout.md) — Equal map size concealed different ELF offsets for the harness’s fields.
- [Program descriptor publication added a filesystem boot dependency](lessons/bootstrap-file-descriptor-publication.md) — The public loader wrapper reached anonymous-inode publication before that service had initialized.
- [The diagnostic’s native triple disabled a BPF-specific pass](lessons/target-triple-before-specific-pass.md) — Matching pass names did not mean the source unit took the intended lowering path.


## Process

- [Project prompts stopped already-authorized implementation](lessons/artificial-authorization-stops.md) — A prompt or skill can impose coordinator-only roles, repeated preflights or blanket dirty-tree stops after the operator has authorized useful work.
- [Supervisor activity and retry timing did not track real work](lessons/automation-activity-and-retry.md) — A supervisor can launch competing work from stale process evidence or postpone an authorized continuation because its retry clock starts at the wrong event.
- [Archiving a document removed a live orchestration input](lessons/cleanup-external-document-consumers.md) — Document cleanup can break a tool that still expects a canonical path.
- [Regenerating a shared index removed concurrent lessons](lessons/shared-document-rewrite-lost-entries.md) — A stale scratch catalog erased another lane’s index entries despite retaining the lesson files.
- [Pilots and documents displaced the whole-image compiler](lessons/whole-image-course-correction.md) — Local closures and extensive design work provided little whole-kernel progress.
- [Adding kernel views before the core was admitted](lessons/scope-before-core.md) — Per-process kernel design widened scope before shared kernel dependencies compiled.
- [Splitting an idiom’s design and implementation delayed correction](lessons/split-idiom-ownership.md) — Per-CPU design and code needed one owner able to change both.
- [Competing whole-image batches caused memory pressure](lessons/duplicate-image-batches.md) — Independent full runs duplicated parsing and guests on the shared host.
- [Testing rules with no expected admission gain](lessons/zero-gain-probes.md) — A plausible idiom fix could not move functions with other unresolved barriers.
- [New rules accumulated while old admissions regressed](lessons/regressions-before-new-rules.md) — Broad pass cleanup and changed contracts could invalidate formerly admitted bodies.
- [Removing an architecture required removing its consumers](lessons/transitional-removal.md) — Retired recipes and adapters could restore deleted transitional mechanisms.
- [Checks without a safety property obstructed delivery](lessons/unnecessary-admission-gates.md) — Signed admission and identity machinery repeated a retired gating pattern.
- [Concurrent Git operations needed explicit-path commits and retries](lessons/shared-checkout-commits.md) — Index locks and remote ref races occurred during this documentation lane.
- [Adding timing overflowed the compact cause-ranked report](lessons/report-timing-page-budget.md) — Appending another section exceeded the existing one-page publication limit.
