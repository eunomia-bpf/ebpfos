# Lessons

One file per trap or learned fact. Read after [the design](design.md) and [the implementation plan](implementation.md). Each file records evidence, inferred causes, design trade-offs and the location of the current rule. Raw results paths identify historical artifacts; their presence today is not assumed.

The [dispatch linkage, rollback and instruction-boundary review](history/2026-10-10-lessons-linkage-and-rollback-followup.md) extends fixed source coverage through `673ca9bb`: ten completed records and two related updates. Nine surviving publication omissions are restored by hand; four later owner publications are included only for indexing. Its adjacent CSV and compressed checks retain source and publication boundaries.

The [linked-entry, notifier and instruction-state review](history/2026-10-10-lessons-linked-and-notifier-followup.md) retains fixed source coverage through `c808525f`: two new traps, thirteen completed records and one related update. Seven publication omissions were restored by hand, with four later owner publications included only for indexing. Its adjacent CSV and compressed checks retain source and publication boundaries.

The [allocation-ranges, assembled-bodies and deferred-release review](history/2026-10-10-lessons-ranges-and-release-followup.md) extends source coverage through `1ec7a172`: five new traps, ten completed records and seven related updates, with fourteen surviving index omissions restored by hand and a concurrent duplicate consolidation preserved. Its CSV and compressed checks separate source and publication scope. The [preceding source-site, pointer-progress and packed-cache review](history/2026-10-10-lessons-pointer-and-cache-followup.md) retains its `8d054f2c` scope.

The [publication, source domains and remaining owners review](history/2026-10-10-lessons-publication-and-owners-followup.md) extends the source review through `27bc0e18`, adding five individual lessons, completing seven records and updating five related lessons; its CSV and compressed checks retain source and later publication boundaries. The [preceding stored-values review](history/2026-10-10-lessons-store-and-source-values-followup.md) keeps its `a9022fc1` scope.

Add a new finding with its implementation commit; update the existing lesson when the same trap recurs. Rules remain in AGENTS.md, design.md or implementation.md; detailed idiom arguments remain in docs/idioms/. The [first history review](history/2026-10-10-lessons-review.md), [its continuation](history/2026-10-10-lessons-review-continuation.md), [ordered end-state review](history/2026-10-10-lessons-end-state-review.md) and [current continuation](history/2026-10-10-lessons-current-continuation.md) record prior scope and coverage. History ownership is [H1 through September](history/before-2026-10-problems.md), [H2 October 1–6](history/2026-10-01-to-06-problems.md), and [LS October 6–10](history/2026-10-06-to-now-problems.md), extended through `e9c50b04` by [the current-era follow-up](history/2026-10-10-lessons-current-era-followup.md), through `051ba581` by [the entry, proof and restart review](history/2026-10-10-lessons-entry-and-proof-followup.md), and through source `92a1b225` by [the registration/storage review](history/2026-10-10-lessons-registration-and-storage-followup.md). Current compiler/runtime findings were completed first; pre-October workload/oracle, evaluation-harness and test-patch/trajectory problems now use three topic summaries with their dated [source mapping](history/before-2026-10-consolidation.csv). Later lanes’ additions remain in this shared index. Edit single lines by hand; do not regenerate the index.

The [ownership and reporting review](history/2026-10-10-lessons-ownership-and-reporting-followup.md) extends LS's fixed source review through `aed5879e`, completing current copy-interface, loop, robust-futex and infrastructure records while preserving the earlier reports' scopes.

The [effects and observation review](history/2026-10-10-lessons-effects-and-observation-followup.md) extends the source review through `0da8e37c`: current array/record rules, random-instruction evidence, RCU entries, robust cleanup and completed whole-image losses, with a CSV beside its analysis.

The [fault and control review](history/2026-10-10-lessons-fault-and-control-followup.md) extends the source review through `cd117a69`: immutable scalar fields, loop controls, native cleanup state and fault/reporting boundaries, with its adjacent CSV and retained compressed checks.

The [state and cache review](history/2026-10-10-lessons-state-and-cache-followup.md) extends the source review through `3c5d7dbb`: scoped compilation, fault effects, counter relations, callback lifetimes and cache/report recovery, with its adjacent CSV and retained compressed checks.

The [loop and retirement review](history/2026-10-10-lessons-loop-and-retirement-followup.md) extends the source review through `a95e05cb`: physical result metadata, inline register facts, loop representation, copy effects, timer producers and evidence retention, with its adjacent CSV and retained compressed checks.

The [producer and store review](history/2026-10-10-lessons-producer-and-store-followup.md) extends the source review through `6885107d`: unresolved write-site reporting, grouped-loop costs, store prefixes, outstanding work and data publication, with its adjacent CSV and retained compressed checks.

The [delay and permission review](history/2026-10-10-lessons-delay-and-permission-followup.md) extends the source review through `926ae33a`: optional loops, mapped-store faults, mutable aliases, delayed-work state and retained report inputs, with its adjacent CSV and retained compressed checks.

The [effects and context review](history/2026-10-10-lessons-effects-and-context-followup.md) extends the source review through `83659f1e`: scalar frame pressure, loop effects, mapping and callback contexts, exact failed inputs and diagnostic reuse, with its adjacent CSV and retained compressed checks.

The [bindings and joins review](history/2026-10-10-lessons-bindings-and-joins-followup.md) extends the source review through `09e303f2`: immutable record predicates, port-storage effects, warmed translations, work identity and join scope, outlining costs and extraction traps, with its adjacent CSV and retained compressed checks.

The [entry and transport review](history/2026-10-10-lessons-entry-and-transport-followup.md) extends the source review through `fad15c6a`: unobserved input prototypes, MSR recovery effects, machine entry state, interrupted object operations and host evidence transport, with its adjacent CSV and retained compressed checks.

The [entry-lifetimes review](history/2026-10-10-lessons-entry-lifetimes-followup.md) extends the source review through `0c34d6d6`: arithmetic loop summaries, native caller proof gaps, descriptor lookup and file lifetimes, partial NMI state and scoped preparation costs, with its adjacent CSV and retained compressed checks.

The [return and sharing review](history/2026-10-10-lessons-return-and-sharing-followup.md) extends the source review through `b1302b2c`: NMI exception-return nesting, file owners across exit and exec, helper-placement measurements, count-range reformation and capped evidence extracts, with its adjacent CSV and retained compressed checks.

The [code and queued-owners review](history/2026-10-10-lessons-code-and-queued-owners-followup.md) extends the source review through `b0e8b468`: observed callback-value ABI, recursive graph preparation, stock NMI work suppression, failed exec and queued-file ownership, and scoped helper measurements, with its adjacent CSV and retained compressed checks.

The [private-frames review](history/2026-10-10-lessons-private-frames-followup.md) extends the source review through `594f665b`: unavailable callee effects, scalar assembly binding, private caller/callee storage, installed file owners and equal-width sharing costs, with its adjacent CSV and retained compressed checks.

The [syscall and owners review](history/2026-10-10-lessons-syscall-owners-followup.md) extends the source review through `ce2d5108`: typed entry pointers, partial user writes, socket ownership/readiness, sharing timing and completed whole-image gains and losses, with its adjacent CSV and retained compressed checks.

The [register and cycle review](history/2026-10-10-lessons-register-and-cycle-followup.md) extends the source review through `74626249`: native definition controls, narrowed indices, string byte effects, nested/cyclic owners, warmup history and an absent-raw refresh regression, with its adjacent CSV and retained compressed checks.

The [ports and entered-calls review](history/2026-10-10-lessons-ports-and-entered-calls-followup.md) extends the source review through `fb0a629d`: immediate operands, actual interrupt context, original file users, dispatch controls and fixture preparation, with its adjacent CSV and retained compressed checks.

The [memory and mappings review](history/2026-10-10-lessons-memory-and-mappings-followup.md) extends the source review through `83dbaf1f`: approved typed-store obligations, source-width index flow, inherited mapping methods, discarded probability hints and actual incremental stock-load scope, with its adjacent CSV and retained compressed checks.

## Compilation and lifting

- [An incomplete JIT relocation export looked complete](lessons/incomplete-jit-relocation-export.md) — Missing-record paths made explicit; allocation-failure/overflow execution controls remain **open historically**, and the private placement route is retired.
- [Repeated component analysis rebuilt shared facts](lessons/repeated-component-analysis-scans.md) — Historical indexing and scoped caches; build benefit unmeasured, full-kernel efficiency remains an objective.
- [A combined CR3 reload needed the complete assembly-site contract](lessons/combined-cr3-source-site-contract.md) — One LLVM assembly call contained both instructions; operand and section controls separated scoped admission from retained-image family execution.
- [A repeated store fault retained completed work and register progress](lessons/rep-fault-register-progress.md) — Bounded native REP stores retained their completed prefix, remaining count and next destination after faults.
- [A faulting repeated copy advanced both pointers and identified one access](lessons/rep-copy-fault-side-and-dual-progress.md) — Native REP copy controls retained coupled progress and actual read/write fault observations without establishing BPF lowering.
- [Repeated comparison faults retained the last equal flags in this guest](lessons/repe-cmps-guest-fault-state.md) — Native AMD/KVM partial faults retained comparison flags and a different operand priority from the REP copy control.

- [A nonzero divisor can still raise divide error](lessons/divide-error-is-not-just-zero-divisor.md) — Native DIV/IDIV controls preserve full dividend inputs, quotient-overflow faults and separate quotient/remainder or recovery outputs.

- [Pointer-root records left executable address words unbound](lessons/pointer-root-records-without-bound-operands.md) — Root operands and resource views repaired; offline reverification did not predict real preflight; complete typed boot remains open.
- [Equal physical arguments did not supply a typed source import](lessons/typed-import-needs-logical-source-prototype.md) — The corrected variadic control retained the declaration's actual logical prototype while preserving mismatched-width refusal.
- [A newer MC decoder did not make the compiler compatible with its LLVM](lessons/newer-mc-decoder-does-not-port-compiler-apis.md) — A separate LLVM 20 decoder answered a scoped indexing question after the complete older compiler failed against newer APIs.
- [The standalone MC helper omitted its string utility header](lessons/mc-decoder-missing-string-utility-header.md) — Adding the declaring header repaired the helper build before any decoding result existed.
- [A memory bit index selects the checked address](lessons/bit-index-address-versus-base-operand.md) — Native register and memory controls distinguish modulo bit selection from indexed neighboring-word accesses and faults.
- [A false memory CMOV can fault and change the destination's upper half](lessons/cmov-predicate-versus-source-and-upper-bits.md) — Native controls preserve unconditional source faults and width-specific destination effects even when the condition is false.

- [The idle probe was required to have the state-load ABI](lessons/probe-role-versus-operation-abi.md) — Donor, runner and stage ABI expectations repaired; non-negative values alone do not prove instruction compatibility; compiled boot remains open.
- [Returning from initramfs unpack did not finish file release](lessons/initramfs-writers-outlived-unpack.md) — September 20 removed file-release calls; September 23 restored them in source, with no recorded exec witness.
- [Compiling the script handler did not register it for exec](lessons/compiled-script-handler-was-not-registered.md) — Script registration added in source; actual compiled script launch remains **open**.
- [A descriptor store needed its complete destination span](lessons/descriptor-store-complete-destination-span.md) — Exact ten-byte writes permit data-only attribution while short, crossing and callback-overlaid destinations stay unresolved.
- [LLVM's overflow result is a scoped enum](lessons/llvm-overflow-result-is-a-scoped-enum.md) — Qualified API syntax repaired a failed allocation-range build.
- [Flexible-tail layout does not establish allocation capacity](lessons/allocated-flexible-tail-write-span.md) — Checked allocation and acyclic path facts recover a callback-bearing write span without changing IR or granting admission credit.
- [A retired assembly object need not make its linked body unavailable](lessons/retired-assembly-object-image-recovery.md) — Exact linked-image extents recover missing census objects through the existing MC decoder while retaining ABI and context requirements.
- [A stripped assembly entry needs its exact extent and source ABI](lessons/stripped-entry-tail-prototype.md) — Exact executable entries and unchanged source tail jumps recover calling conventions while keeping ambiguous targets and missing context unresolved.
- [CPUID masking did not emulate legacy bit-count instructions](lessons/cpuid-mask-is-not-bit-count-emulation.md) — Hidden feature bits left modern TZCNT/LZCNT behavior intact on the measured AMD/KVM host.
- [A masked-zero shift preserved flags but changed the full register](lessons/shift-zero-flags-versus-full-register.md) — Effective-zero 32-bit shifts cleared the upper register while preserving arithmetic flags in native controls.
- [Carry-rotate masking and movement count are different facts](lessons/carry-rotate-mask-versus-ring-steps.md) — Native narrow carry rotations separate masked counts, reduced movements, flag definedness and complete-register writeback.
- [A full ordinary rotate retained the value but changed defined carry](lessons/full-turn-rotate-is-not-flag-noop.md) — Narrow full turns selected defined carry bits despite unchanged values, while masked-zero aliases preserved incoming flags.
- [A masked double-shift count can exceed the defined operand domain](lessons/double-shift-width-and-defined-count.md) — The defined word-width transfer differs from modulo-width funnel shifts, while larger undefined counts supply no compiler fact.
- [Carry folded into an operand lost flags while preserving every result](lessons/carry-folding-loses-arithmetic-flags.md) — Native paired controls retained destinations but changed CF, AF and OF after source-plus-carry folding.
- [ADX uses two independent carry bits and preserves the other flags](lessons/adx-carry-bits-have-independent-write-masks.md) — Native controls require separate CF and OF state with instruction-specific flag write masks.
- [BTF union members start at zero](lessons/btf-union-members-start-at-zero.md) — A nested struct retains the callback offset after libbpf rejects a nonzero union member.
- [A negative control used a proven-dead select arm](lessons/negative-control-used-a-proven-dead-arm.md) — An independent input keeps the oversized length feasible; the proven-small path is checked separately.
- [A control used an unavailable ElementType constructor](lessons/llvm-elementtype-attribute-construction.md) — The LLVM 18 typed-attribute API repaired a failed host control without removing its assembly operand contract.
- [LLVM debug arrays need an iterator copy into SmallVector](lessons/llvm-debug-arrays-need-iterator-copy.md) — The retained-node wrapper rejected a direct constructor; copying its iterator range kept existing parameter facts.
- [One auto declaration tried to deduce two LLVM pointer types](lessons/mixed-auto-declarator-types.md) — Separate declarations repaired a host control whose IntegerType and PointerType results could not share auto deduction.
- [STI's following instruction is part of its interrupt effect](lessons/sti-delay-versus-enabled-if.md) — Native pending-timer windows distinguish enabled IF from the instruction boundary that permits entry.
- [Mixed plugins can select an older inline helper](lessons/mixed-plugin-inline-helper-interposition.md) — Inferred weak-helper interposition hid one scoped change and later crashed a mixed build; isolated consumers or an explicitly coherent replay kept the comparisons meaningful.
- [A debug typedef's width comes from its underlying type](lessons/debug-typedef-width-follows-base.md) — Resolve permitted aliases before checking an exact integer field; retain const, annotation and representation exclusions.
- [A struct's DWARF children omitted its referenced container types](lessons/dwarf-child-tree-omitted-referenced-types.md) — The slab reader needed cross-root type references; its byte decoder shared that reader and supplied no independent parser control.
- [CPU state effects were counted as source-storage writes](lessons/cpu-state-effects-versus-source-storage-writes.md) — Decoded operand direction removed two false writer summaries while preserving machine operations and unresolved effects.
- [A materializer method hid the function-body helper](lessons/materializer-method-hid-body-helper.md) — C++ member lookup selected the wrong interface and blocked the reader build before extraction measurements.
- [An entry-name substring replacement changed an integer type](lessons/px2-entry-renaming-changed-integer-type.md) — A fixture rename corrupted uint32_t and failed the host build before any guest execution.
- [An optional inlining budget rejected callees left unchanged](lessons/inlining-budget-rejected-unmodified-callees.md) — Producer retained over-budget bodies while consumers rejected their records; source-derived preparation mismatch, with no executed control.
- [A REP word count did not establish a safe byte footprint](lessons/rep-word-count-versus-byte-footprint.md) — Local nonoverflowing word-to-byte proof preserves machine progress while leaving the real aggregate-return barrier unresolved.
- [A native anonymous record projection lost its containing field](lessons/native-anonymous-record-projection.md) — A unique actual zero-offset storage graph recovers field dependencies without closing unresolved callback targets.
- [A non-temporal store cannot become an ordinary store](lessons/non-temporal-store-lowering-preserves-ordering.md) — MOVNTI needs its actual write operation and source fence; passing family controls left the original Linux load unresolved.
- [An eliminated formal left a hole beside split-record arguments](lessons/unused-formals-in-split-record-prototypes.md) — Exact unused-slot recovery and declaration preservation repaired physical prototypes while logical linking contracts stayed distinct.
- [Native instrumentation flags needed treatment before BPF compilation](lessons/native-instrumentation-flags-versus-bpf-compilation.md) — Explicit Kbuild flag classification repaired a parser boundary; synthetic arguments did not prove preservation of Linux tracing.
- [An opcode-only cluster hid the atomic operation it needed](lessons/opcode-only-clusters-lost-lock-prefix.md) — MC LOCK flags distinguished all selected XOR failures from the passing local candidate, leaving zero expected gain.
- [Aligned copy bases did not align a backward word access](lessons/backward-copy-end-alignment.md) — The reverse cursor also depended on length; false align-8 promises were removed with the old word path.
- [A traversal matcher required the loaded value to reuse its address register](lessons/traversal-matcher-required-one-register.md) — A nonzero next-field load can use distinct address and result registers; matching grants no traversal proof.
- [Repairing reachability invented a scalar in a live pointer register](lessons/cfg-repair-fabricated-pointer-register.md) — Invented zero definitions and unconditional fallthrough changed source values/paths; exits avoided one path defect while still truncating work.
- [Instruction order missed cycles with multiple entries](lessons/instruction-order-missed-irreducible-cycles.md) — A complete CFG describes cycles; graph recognition alone does not prove source termination.
- [A linear instruction scan confused register survival with code order](lessons/linear-scan-confused-register-survival.md) — A disjoint exiting clobber concealed valid value flow; reaching paths and fresh definitions needed CFG analysis.
- [Copy bounds and word width did not establish the whole memory contract](lessons/copy-bounds-versus-memory-contract.md) — LLVM intrinsic restoration retained the source copy relation; a bounded pointer-copy self-check supplied no general lifetime or closure proof.
- [A stack byval argument was bound as a GP register](lessons/asm-stack-byval-register-slots.md) — An aggregate stack argument did not consume a scalar register slot, so unsupported attributes had to remain explicit.

- [A later dereference did not make every machine result a pointer](lessons/koperation-result-width-versus-pointer-use.md) — Void/narrow result ABIs needed producer-based classification; pointer-sized bits still supplied no authority.
- [An overwritten register kept its old pointer alias](lessons/overwritten-register-kept-pointer-alias.md) — Move transfer rules attributed a later dereference to a value that had already been replaced.
- [A shared callee was analyzed as a single-caller tree](lessons/shared-callee-entry-facts.md) — Common facts must include every entry; a maximum shared-table extent did not justify a shorter caller’s lookup.
- [A stored callback value was checked as a sized memory argument](lessons/observed-code-value-argument-abi.md) — Exact scalar transport preserved observed code bits and logical types while leaving invocation and field-write proofs separate.
- [Rewriting a callee hid the caller's original callback uses](lessons/callee-rewrite-invalidated-caller-use-analysis.md) — Computing the closed source-use graph before ABI mutation removed leaf-first module-order dependence.

- [A section call addend selected the preceding function](lessons/section-call-addend-selected-preceding-function.md) — The missing instruction bias and containing-function lookup changed the real callee and misdirected the verifier diagnosis.
- [A loaded numeric offset was mistaken for a pointer value](lessons/loaded-offset-versus-pointer-value.md) — Downstream address use did not distinguish scalar displacement from an independently known pointer base.
- [Narrowed alignment arithmetic was mistaken for pointer reconstruction](lessons/narrowed-alignment-displacement.md) — A narrowed numeric index retained its independent pointer base; the Linux body still reached the stock instruction limit.
- [Iterator exhaustion used the wrong branch direction](lessons/iterator-backedge-branch-polarity.md) — Select the exit condition from the actual true or false backedge.
- [One undecoded native extent blocked a complete incoming-register proof](lessons/incomplete-native-caller-index.md) — An actual LKGS decoder gap retained unknown entry facts instead of treating missing native calls as absent.
- [A linker-map address did not identify executable instructions](lessons/linker-map-data-as-code.md) — ELF symbol and section classification distinguished machine code from allocated data before native caller decoding.

- [LLVM users did not include every native use of a function address](lessons/native-caller-address-escapes.md) — Assembly-installed addresses required conservative escape checks before propagating native caller register facts.

- [A component call was modeled as an exact forwarding wrapper](lessons/caller-callee-contracts-are-distinct.md) — Preserve the caller's computations while checking the actual callee ABI.
- [An i32 return type did not authorize a new errno path](lessons/return-width-is-not-error-contract.md) — A pointer pass invented -EFAULT without the source error and cleanup contract.
- [An unused pointer still imposed a stock global prototype check](lessons/unused-pointer-prototype-checks.md) — Proved unobserved pointer inputs became zero scalar words while source linking types and argument-producing effects remained intact.
- [A register-only opcode did not describe its exception handler's storage effects](lessons/safe-msr-callback-effects.md) — Actual safe MSR recovery metadata narrowed source-storage effects while unchecked logging handlers stayed visible.
- [Inaccessible effects were counted as callback-storage writes](lessons/inaccessible-effects-versus-source-writes.md) — LLVM memory domains and readonly parameter contracts exclude cache-hint writes while retaining writable aliases and global effects.
- [An assembly template's first opcode was not its refused instruction](lessons/mc-refusal-versus-template-entry-opcode.md) — The actual MC refusal and whole-function proof boundary matter separately from the first source site's entry opcode.
- [ELF section names were used as relocation identities](lessons/elf-section-name-versus-index.md) — Preserve actual indexed targets when section names repeat.
- [An encoded Linux error was classified as an unknown pointer](lessons/error-pointer-sentinel-versus-live-object.md) — Encoded Linux errors require preserved value semantics without live-object authority.
- [A scalar select cannot become a branch without preserving poison semantics](lessons/scalar-select-branch-poison.md) — Freezing the selector avoids introducing immediate undefined behavior when integer choices become branches.
- [A reduced-content view changed the file contract](lessons/content-abstraction-versus-file-byte-contract.md) — Serving a shortened or transformed file to reduce application input is a new file-content contract.
- [A runtime generator maintained its own kmalloc size formula](lessons/copied-allocator-size-formula.md) — An independently maintained allocator size formula can drift from the configured Linux source even when its current output happens to match.
- [Removing an absence action left whiteout semantics unexpressed](lessons/positioning-removed-required-absence-action.md) — Reducing an interface to emphasize its distinguishing feature can remove an operation required by the real workload.
- [A configured inline alternative lost the native caller's register facts](lessons/inline-alternative-input-facts.md) — Binding proved physical register facts at the source site made them available independently of assembly-body lifting.

- [BTF still required a result that the compiled function no longer returned](lessons/physical-void-result-btf.md) — Physical void-result metadata restored the actual callable ABI while retaining the logical source prototype.

- [A separately merged adapter bypassed source analysis](lessons/launch-adapter-outside-source-analysis.md) — Adding executable glue after the compiler’s source analysis means the admitted image contains code whose pointers and imports were not analyzed with the rest of the source.
- [A late builtin introduced reads after the address ABI changed](lessons/late-builtin-address-reads.md) — LLVM expanded a retained defined comparison into direct reads after source reads had been outlined.
- [A struct-only storage analysis missed pointer-array slots](lessons/nested-pointer-array-analysis-gap.md) — Exact ABI slots and live selection repaired layout coverage; actual-image materialization stayed zero with dynamic table authority open.
- [Generated load wrappers hid the actual pointer storage slot](lessons/compiler-wrapper-induced-pointer-analysis-opacity.md) — A compiler-generated shared wrapper can make an ordinary source load look like a general opaque call.
- [A predecessor-chain search missed alignment facts across joins](lessons/unique-predecessor-walk-missed-dominating-facts.md) — Constant-offset sibling alignment still needed CFG dominance across joins and loops; passing local branches did not establish pointer authority.
- [Atomic flags and old values needed the source result layout](lessons/atomic-result-aggregate-layout.md) — An atomic lowering must preserve the actual aggregate carrying its flags and old value, including packed or nonstandard alignment.
- [The frozen allocator initialized only CPU zero](lessons/percpu-bootstrap-missing-secondary-cpu-state.md) — Valid CPU-zero metadata does not establish that a per-CPU source operation can run on the other CPUs.
- [The generic BPF target could not emit atomic fetched results](lessons/atomic-return-required-bpf-isa-target.md) — Source atomics that return the old value require an instruction form the selected target can emit.
- [Two LLVM versions encoded the indirect-call operand differently](lessons/callx-operand-version-encoding.md) — Both LLVM operand forms were decoded, but the packager replaced the callback with a time helper; faithful stock dispatch remains open.
- [A newer LLVM reader rejected legacy textual constant expressions](lessons/llvm-text-ir-version-upgrade.md) — LLVM 18 PHI-edge expressions required upstream bitcode upgrading for LLVM 19; parsing and emission supplied no pointer authority.
- [Flat allocator pools placed objects across slab page boundaries](lessons/slab-slot-geometry-versus-flat-pool.md) — Page-local slots and four-CPU partition repaired frozen geometry; shared-reader byte checks supplied no compiled allocator execution.
- [A scoped extraction started every function because stdin was ignored](lessons/scoped-unit-selection.md) — The tool's explicit selection option limited a diagnostic that had accidentally started whole-image extraction.
- [An array element lost its enclosing callback object](lessons/array-container-origin.md) — Native element relationships recovered callback producers without granting flexible-tail capacity or allocation authority.
- [A wrapped record stride selected another field in the same row](lessons/record-stride-wrap.md) — Non-power-of-two strides required a complete no-wrap offset proof before mutable row selection.
- [A read-only address merge made local data look global](lessons/read-only-merge-local-effects.md) — Fixed-offset local observations could be excluded without assigning storage facts to foreign pointer alternatives.
- [An implemented MC rule still lacked its image binding](lessons/mc-rule-without-image-binding.md) — Residual assembly needed an actual image descriptor or pointer contract rather than another opcode implementation.
- [Mutable table reads needed real loads at constant addresses](lessons/mutable-table-loads-stay-live.md) — Finite branching exposed stock-verifiable source addresses while retaining shared mutable storage and updates.
- [Separate function extractions duplicated shared source state](lessons/separate-extractions-duplicate-state.md) — Independently extracted per-CPU functions carried duplicate definitions before the host control could link.
- [An unlocked bit update needed its original carry result](lessons/unlocked-bit-carry-contract.md) — Neither void unlocked operations nor result-bearing locked operations preserved the source contract.
- [A bounded stack index became a prohibited pointer OR](lessons/bpf-stack-index-or-selection.md) — Constant-address selected reads restored one scoped Linux admission while retaining private storage and excluding unsupported access forms.
- [Checked multiplication acquired a wide libcall after IR lowering](lessons/backend-overflow-libcalls.md) — Backend expansion after explicit wide-IR lowering needed faithful handling of a narrow intrinsic's product and overflow result.
- [Matching LLVM version strings did not guarantee readable bitcode](lessons/bitcode-no-cfi-reader-failure.md) — Invalid no_cfi records remained compiler-reader failures with an unestablished cause.
- [Selected constant-table pointers escaped the read lowering](lessons/selected-constant-table-addresses.md) — A pointer-select table form still lost stock-verifier bounds after the arithmetic control was isolated.
- [Operator precedence made a register guard reject every normal opcode](lessons/generated-guard-precedence.md) — Missing parentheses rejected valid R1 loads in a retired host verifier; local guard fixed, separate -21 and complete stock closure remain open.
- [Component boundaries were mistaken for loaded BPF subprogram boundaries](lessons/loaded-subprogram-partition.md) — Historical adapter/fall-through and zero-adapter layout errors repaired; manifest coverage is separate from final relocated pseudo-call boundaries; general stock legal call structure remains open.
- [A loop cut did not establish transport of its live resources](lessons/continuation-live-resource-transport.md) — Origin filtering and mocked range checks did not establish extent, admission or resource lifetime; arena transport was withdrawn.
- [Direct service lookup missed continuation work behind opaque calls](lessons/opaque-calls-continuation-scope.md) — A scan for two direct checkpoint services missed effects behind opaque wrappers; unknown callees retained their scopes.
- [Freelist storage overwrote a constructed slab payload](lessons/slab-constructor-freelist-storage.md) — Offset-zero freelist writes destroyed constructor payload; object bytes, inuse and aligned stride required distinct source-derived layout.
- [A cold-state pattern left three source constructors uninitialized](lessons/cold-state-pattern-missed-source-constructors.md) — Source-derived finite writes repaired initial bytes; host comparisons did not execute the eBPF allocator.
- [Rebasing a frozen initializer could overwrite live state](lessons/frozen-initializer-runtime-state.md) — A rebuilt code or data layout invalidates embedded initializer addresses.
- [A timed loop guard could skip Linux work](lessons/timed-loop-truncation.md) — Counter throughput and a completed finite fixture do not establish completion of every Linux traversal.
- [An unresolved call placeholder executed as a self-call](lessons/unresolved-call-placeholder.md) — Deferred relocation records described missing bindings; a placeholder later executed as a self-call and a constant-return repair was withdrawn.
- [A sentinel-loop countdown overwrote the lookup result](lessons/sentinel-loop-result-clobber.md) — Stale byte layout/result liveness broke a counted lookup; actual reads and saved request identity narrow the repair claim.
- [Changing the loop API did not establish the length bound](lessons/loop-api-without-length-bound.md) — Callback syntax left canonical memset with an unconstrained length.
- [Moving the verifier frontier did not compile Linux](lessons/successor-verifier-frontier.md) — The execve successor accumulated bytecode repairs and verifier changes without passing BusyBox.
- [Product generators reappeared after removal](lessons/product-generators.md) — Python and regex code generation needed replacement by LLVM and BTF compiler passes.
- [Assembly spelling is not an instruction semantics](lessons/exact-text-assembly.md) — Exact-text rules gave tiny gains and failed to cover operand, flag and section behavior.
- [An opcode list omitted actual fixed-register forms](lessons/fixed-register-operand-coverage.md) — Removing unmapped shift fixtures narrowed the differential without implementing their source forms.
- [An immediate port instruction does not read DX](lessons/immediate-port-unused-register-input.md) — Decoded byte ports reuse the instruction operation while preserving unrelated source RDX, accumulator bits and flags.
- [A narrow asm input did not define the whole physical register](lessons/narrow-asm-input-upper-register-bits.md) — Native STOSQ rejected guessed widening; decoded caller definitions now bind proved upper bits across configured CALL replacements.
- [A later MOV32 masked a register-fact control](lessons/intervening-native-mov-masked-register-test.md) — An intervening native definition let both compiler versions lift the first fixture, so a corrected control was needed to isolate the rule.
- [LLVM MC named full-width memory immediates differently](lessons/mc-full-width-memory-immediates.md) — An invented mi32 name missed actual ADD32mi/SUB32mi/OR32mi encodings.
- [Empty assembly was counted as an unmapped machine instruction](lessons/empty-asm-preflight.md) — Correcting 49 excluded closures repaired the original global census.
- [An empty compiler barrier was implemented as a runtime operation](lessons/compiler-barrier-runtime-call.md) — Preserve compile-time ordering without inventing a machine call.
- [A source-unit cut omitted methods implemented in other source units](lessons/planner-local-cut-omitted-external-entries.md) — Operations-table methods required their actual external definitions and remaining dependencies.
- [Whole closures hid local compiler progress](lessons/per-function-compilation.md) — Per-function units expose failures while complete callee closure remains a separate requirement.
- [An agent translation loop changed the compilation problem](lessons/agent-rewriting-versus-unmodified-compilation.md) — A brief design proposal used per-component source rewriting and oracle coverage; the operator required generic compilation of unchanged Linux.
- [Synthetic entry memory](lessons/synthetic-entry-memory.md) — NULL and bounded map inputs test a fixture contract, not the actual Linux object closure.
- [Separate census and execution pipelines produced incomparable counts](lessons/two-pipelines.md) — One compiler path needed to carry the same source object through measurement.
- [Passing source pilots did not prove the whole idiom family](lessons/scoped-pilots-versus-family-coverage.md) — A shared candidate label did not extend tested operation, entry or callee contracts to other functions.
- [Per-message fixes did not generalize Linux idioms](lessons/idiom-census-before-patches.md) — Generic designs must distinguish candidate patterns from actual failure causes.
- [A volatile-load fixture expected a stronger memory summary than LLVM supplied](lessons/volatile-load-effect-summary.md) — Conservative mayWriteToMemory labels can exceed source load direction; they grant no write authority.
- [Inlining erased API names from callee-effect classification](lessons/inlined-api-effect-census.md) — Retained inlined scopes expose source effects but supply neither paired-state proofs nor native-call authority.
- [A short API list omitted Linux reference protocols](lessons/reference-api-family-census.md) — API presence describes a protocol candidate, not successful acquisition or verifier ownership.
- [Assembly outputs and scalar globals disappeared from the write census](lessons/assembly-write-destination-census.md) — Parse operand roles and actual destinations; a memory clobber alone does not name a written field.
- [Invalid assembly constraints stopped a census fixture](lessons/invalid-inline-assembly-fixture.md) — Validate the synthetic constraint grammar before treating a host failure as a compiler or verifier result.
- [A standalone MC probe omitted the word-atomic debug context](lessons/mc-word-atomic-probe-needs-debug-contract.md) — Adding its compile unit completed classification while real source effects and stock admission remained separate.
- [Stored pointer encodings had no ptrtoint ancestor](lessons/stored-integer-tag-census.md) — Integer-loaded tags need actual address-flow analysis; missing ptrtoint does not establish absence.
- [A containing record was mistaken for an accessed Linux idiom](lessons/layout-presence-versus-access-path.md) — A nested type must be on the actual access path before it supplies an idiom label.
- [A select condition was mistaken for the selected value's origin](lessons/value-flow-versus-control-dependence.md) — Census ancestry confused select conditions and GEP indexes with value transfer.
- [Static-call trampolines are mutable bindings](lessons/static-call-bindings.md) — Decoding an initial trampoline target did not close Linux’s runtime target set.
- [Callback catalogs grew with unrelated metadata](lessons/callback-catalog-scope.md) — Extraction needed complete per-site reachable graphs rather than every adapter catalog.
- [LTO suffixes did not preserve source function identity](lessons/local-function-address-identity.md) — Origin matching resolved instrumentation renaming without guessing a callback address.
- [One LLVM module did not contain every possible callback](lessons/module-local-callback-closure.md) — A linked two-module counterexample disproved signature-wide dispatch over one module’s candidates.
- [LLVM callx was not stock-verifier input](lessons/indirect-callx.md) — Function-pointer calls require a closed, typed dispatch before BPF code generation.
- [Native call ABIs exceeded BPF registers and return forms](lessons/bpf-call-abi.md) — Wide arguments and aggregate returns needed generic compiler lowering.
- [Argument packing changed the parameters named by alloc_size](lessons/allocator-size-attribute-after-packing.md) — Physical parameter remapping preserved valid size hints while factors moved into storage required removing the hint.
- [A source integer record was already one machine argument](lessons/scalarized-integer-record-arguments.md) — Exact scalar transport needed both the existing record bits and the logical source layout retained through extraction and linking.
- [A single-member record shortcut lost the annotation exclusions](lessons/record-shortcut-lost-annotation-exclusions.md) — Wrapper and recursive classifiers needed matching source-contract exclusions while preserving physical bits and logical linking types.
- [A call’s argument registers were declared read-only](lessons/call-argument-register-clobbers.md) — LLVM kept a live R2 value across a call that overwrote R1–R5.
- [An odd direct-entry address selected the wrong x86 ftrace form](lessons/ftrace-direct-address-encoding.md) — The reserved address bit carried an entry convention beyond the C prototype.
- [Address lowering erased a complete record-copy interface](lessons/copy-reader-abi-precedence.md) — Competing copy readers lost the original extent and loaded a pointer from representation bytes.
- [NULL contracts across argument packing](lessons/nullable-contract-argument-packing.md) — Map source parameters through aggregate and hidden-result lowering.
- [Bound public aggregate calls still needed ABI lowering](lessons/public-aggregate-call-binding.md) — Public visibility had excluded fixed definitions from faithful result inlining while their standalone export ABI remained unsupported.
- [Unlifted x86 constraints reached LLVM BPF](lessons/assembly-backend-residue.md) — Register and condition-code errors were lifting failures, not verifier rejections.
- [Forceattrs retained a native entry string attribute](lessons/native-string-attribute-removal.md) — Direct codegen still carried FEntry instrumentation; the normal C++ diagnostic prefix removed it.
- [Native entry instrumentation survived BPF retargeting](lessons/native-instrumentation-on-bpf-target.md) — A native fentry backend attribute caused MCInst 26 without source assembly.
- [A generated native bridge used SIMD before FPU setup](lessons/native-bridge-target-attributes.md) — New functions needed the source target constraints without stale purity promises.
- [Separate architecture source layouts](lessons/arch-port-source-layout.md) — Avoid changing the configured Linux type/effect environment to bypass assembly.
- [A native diagnostic image linked an unavailable substrate symbol](lessons/optional-substrate-link-dependencies.md) — August BPF destruction referenced a disabled service; later tiny-image failures retained their separate dependency and diagnostic-only scope.
- [LLVM 18 BPF did not emit a plain fence](lessons/llvm-fence.md) — A memory-ordering operation cannot be discarded to get code generation.
- [Clang 18 BPF v3 could not select acquire/release loads and stores](lessons/llvm18-acquire-release-selection.md) — Retained source ordering still failed backend selection; stronger locked scratch operations were only a diagnostic substitute.
- [Making shared globals private let O2 erase their behavior](lessons/shared-state-extraction.md) — Extraction changed visibility before verification ever saw the source accesses.
- [Global binding erased per-CPU storage classification](lessons/global-binding-erased-storage-class.md) — Source-section facts had to survive import rewriting for later machine lowering.
- [Extracting a caller left its source global as an extern](lessons/extracted-global-definition.md) — A retained declaration lacked the initializer and storage definition needed by the differential load.
- [Linking entries collided on compiler-private storage names](lessons/compiler-private-storage-identity.md) — Private result maps needed distinct identity while shared source globals stayed shared.
- [Exception-table types had different recovery semantics](lessons/exception-table-types.md) — User-copy, padded-word and MSR fixups could not share one generic recovery rule.
- [LLVM MC silently ignored explicit .reloc](lessons/explicit-relocations.md) — Bare instruction encoding omitted source relocation meaning.
- [MC callbacks silently discarded source bytes before instruction binding](lessons/mc-streamer-discarded-data-directives.md) — Unsupported emitted data must not disappear from an exact instruction comparison.
- [A relocation outside a function changed its opcode](lessons/relocation-overlap-instruction.md) — Relocation write intervals could cross a decoded function boundary.
- [Non-text section sequences looked like executable instructions](lessons/nontext-sections.md) — Section data and push/pop directives needed interpretation before MC binding.
- [A rodata section name did not establish immutable contents](lessons/elf-rodata-name-is-not-immutability.md) — Actual writable ELF flags withheld a linked constant-table candidate despite its section name.
- [NOBITS storage supplied no file-backed literal contents](lessons/elf-nobits-is-not-file-backed-literal.md) — An allocation extent did not authorize copying nonexistent file bytes into an immutable compiler object.
- [A store cannot target a materialized immutable literal](lessons/mc-literal-store-needs-writable-binding.md) — A recovered read address supplied no source writable binding or field authority.
- [A literal address in bounds did not cover the complete read](lessons/mc-literal-needs-complete-access-span.md) — The MC access width had to fit the remaining section contents while zero-byte one-past address formation stayed valid.
- [MC expressions outlived their parser context](lessons/mc-parser-lifetime.md) — Release-mode comparisons missed a real compiler use-after-free.
- [Instruction values alone did not preserve machine effects](lessons/machine-flags-and-atomicity.md) — Flags, widths, addresses, DF and LOCK semantics needed explicit lifting; unmodeled port effects still preserve the incoming DF fact.
- [An integer union appeared as an initialized byte array](lessons/initialized-array-atomic-span.md) — The locked-byte matcher needed exact initialized array spans rather than only explicit word cells.
- [A replacement wrapper changed the caller observed by source code](lessons/source-caller-observations.md) — RETURNADDR needed the source caller context across nested and resumable calls.
- [Feature selection and the native oracle had to match the guest](lessons/configured-machine-features.md) — Configured alternatives and unsupported AVX instructions limited conclusions.
- [Lifting vector code exposed BPF stack limits](lessons/assembly-stack-and-vectors.md) — Emitted IR was progress, but large private frames still failed stock-scale compilation.
- [Optimization reconstructed an unsupported dynamic copy intrinsic](lessons/memory-loop-idiom-reformation.md) — O2 recreated memcpy or overlapping memmove after the first expansion.
- [Bit-count IR returned to an unsupported backend operation](lessons/bit-count-backend-reformation.md) — BSR/TZCNT needed source zero semantics and final target-codegen checks.
- [A valid high-alignment copy crashed LLVM’s BPF expander](lessons/bpf-memcpy-access-alignment.md) — Supported access alignment preserved full copies while large lengths still needed loops.
- [A helper scratch slot became a dynamic BPF stack allocation](lessons/static-helper-scratch-allocation.md) — DIV remainder storage at conditional callsites failed backend emission.
- [An ABI prologue made an originally static stack allocation dynamic](lessons/static-alloca-prologue-placement.md) — Preserve original fixed-entry storage when cloning an ABI prologue.
- [Redundant stack saves emitted an invalid BPF register](lessons/fixed-frame-stacksave-r11.md) — Fixed entry frames retained stacksave/restore that selected R11 moves.
- [Compiler helpers lacked callable ELF symbols](lessons/compiler-subprogram-symbols.md) — Late lowering needed private FUNC symbols and actual lowered-ABI BTF.
- [Generated calls lacked emitted BTF declarations](lessons/generated-call-btf-declarations.md) — Correct LLVM names and types did not supply loader-visible external-call metadata.
- [A generated entry section lacked a recognized program type](lessons/libbpf-program-section-recognition.md) — Libbpf refused the entry before stock verification; a supported diagnostic section admitted two unexecuted adapters.
- [Matching starts did not establish a valid BTF function layout](lessons/btf-function-info-subprogram-layout.md) — Alignment removal still failed before instruction analysis; the exact layout defect remains undiagnosed.
- [Sequential scalar call packets exhausted the BPF stack](lessons/scalar-argument-packet-lifetimes.md) — Missing call-scoped lifetimes retained 33 compiler-owned packets after exact-trip unrolling.
- [Sequential ABI temporaries accumulated past the BPF stack limit](lessons/abi-temporary-call-lifetimes.md) — Compiler-owned argument and result slots needed exact nonescaping call lifetimes.
- [More loop coverage exceeded the BPF stack limit](lessons/iterator-scope-stack-growth.md) — Disjoint source leaves could reuse iterator storage after balanced cleanup.
- [A map progress counter did not establish loop termination](lessons/loop-progress-in-external-storage.md) — A bounded local ordinal admitted the fixture while arbitrary live drains remained outside compiled code.
- [Equivalent loop counts lost verifier index bounds](lessons/loop-scalar-range.md) — Pointer-loop normalization could break a scalar countdown that already carried useful bounds.
- [A declared array did not prove the callee's returned offset](lessons/callee-return-bounds-before-masking.md) — The v49 return span came from the callee and caller guard; array extent alone could not justify an identity mask.
- [Clang split the checked array index before the memory access](lessons/checked-sum-address-reassociation.md) — A check of a sum must still describe the value used to form the memory address.
- [A valid FIFO occupancy check did not establish the copy index bound](lessons/kfifo-variable-copy-bounds.md) — Specialized local copies passed while persistent variable-length copies still rejected.
- [Re-entering a loop could reload a value the source captured once](lessons/checkpoint-scalar-snapshots.md) — Mutable pre-loop loads and calls needed retained scalar snapshots.
- [Rebuilding PHIs invalidated the compiler’s saved use list](lessons/llvm-rewrite-erased-saved-users.md) — Destructive PHI repair needed to follow live-user replacement; copied instruction pointers did not survive erasure.
- [An iterator exhaustion edge left loop exit PHIs incomplete](lessons/checkpoint-exit-phi.md) — Added cleanup predecessors needed the source's last-iteration values.
- [Bounded lowering truncated valid Linux I/O](lessons/loop-caps-short-io.md) — August reference-release caps and later I/O caps bounded compiler work while skipping source completion; faithful continuation remains required.
- [Correct source types disappeared during LLVM transformations](lessons/debug-type-recovery.md) — Metadata repair needed to preserve compile units, scopes and actual optimized ABIs.
- [Excluding every parameter lost an inlined callee's enclosing-object view](lessons/inlined-parameter-source-views.md) — An inlined callee parameter is a local source view only with its actual scope evidence.
- [Recursive native types were imported before their nodes were complete](lessons/recursive-debug-graph-construction.md) — Empty record merging and callback cycles lost distinct native graphs.
- [Recursive type comparison revisited the same graph pairs](lessons/btf-graph-comparison-complexity.md) — Shared visited pairs repaired an abandoned exponential traversal.
- [LLVM and BTF described the same flexible array differently](lessons/btf-flexible-array-representation.md) — Normalize equivalent zero-storage encodings without inferring tail bounds.
- [A recovered function prototype disagreed with its parameter nodes](lessons/recovered-parameter-node-consistency.md) — Signature repair also needed retained argument variables and debug uses updated.
- [Packing only the return value discarded unchanged parameter descriptions](lessons/return-abi-versus-parameter-type-facts.md) — A changed result ABI need not erase unchanged, independently checked arguments.
- [Cloned retained debug variables still belonged to the original function](lessons/cloned-retained-debug-scopes.md) — Clone retained metadata ownership together with the instructions.
- [Recovering a declaration type used the wrong LLVM metadata storage](lessons/declaration-debug-node-storage.md) — Declaration reconstruction must respect uniqued versus distinct metadata.
- [An annotation iterator assumed the wrong LLVM metadata operand kind](lessons/llvm-debug-annotation-operand-shape.md) — Traverse actual annotation operands rather than assuming a typed node array.
- [Cloned debug nodes stopped a structurally matching call rewrite](lessons/cloned-debug-prototype-identity.md) — Equivalent recreated type nodes failed an in-memory pointer comparison.
- [Loop-carried pointer type recovery](lessons/pointer-type-recovery-cycles.md) — Validate every backedge under a known anchor before publishing a descriptive fact.
- [Substring parsing changed unsigned BTF enums into signed values](lessons/btf-integer-encoding.md) — The SIGNED test also matched UNSIGNED in 28 historical signatures.
- [Type versions omitted layout and field-contract facts](lessons/btf-layout-version-omitted-representation.md) — Full versions need inline layouts, integer ranges, enum values and callback contracts; pointees remain separately checked.
- [Wrapped offsets were parsed in the wrong integer domain](lessons/unsigned-layout-offset-parsing.md) — Unsigned bit representations needed explicit extent classification.
- [Stale purity attributes erased real call effects](lessons/optimizer-attributes-effects.md) — Dead returns, a local write scan and old memory(none) promises did not establish an effect-free source call.
- [Debug storage extents did not always match linked ELF](lessons/btf-storage-extent.md) — Discarded variables, duplicate DATASEC entries and pre-LTO sizes broke BTF loads.
- [Globalizing maps did not repair section relocations](lessons/map-section-relocations.md) — Two-map controls caught a relocation still naming the wrong storage object.
- [ENUM64 encoding for map_extra failed before verifier admission](lessons/libbpf-enum64-map-definition.md) — Verify the consumer's actual map encoding before attributing a failure to stock instruction checks.
- [A socket-filter feature probe failed on a networking-disabled guest](lessons/feature-probe-configuration-mismatch.md) — An available syscall probe exposed the real source rejection without an admission gain.
- [Requesting four vCPUs did not configure Linux to discover them](lessons/requested-vcpus-versus-online-cpus.md) — The minimal guest requested four CPUs but needed ACPI discovery; launcher flags are not an online-CPU observation.
- [A newer component flag invalidated every load on the older image](lessons/unsupported-component-load-flag.md) — Load modes must match the actual image and the stated experiment.
- [Dead-code elimination deleted the program license](lessons/license-load-metadata.md) — Compiler-owned load metadata needed retention through unit merging and GlobalDCE.
- [Kernel IR wrappers need matching LLVM module flags](lessons/px2-wrapper-module-flags.md) — The diagnostic wrapper module declared a different wchar ABI from the canonical kernel IR.
- [Fault recovery does not supply a result value by itself](lessons/unmapped-load-register-retention.md) — The native fixup skipped an instruction and preserved the destination’s earlier value; explicit initialization produced zero.
- [Immutable table bounds lost through quotient arithmetic](lessons/immutable-table-bounds.md) — Packing logical cells removed a table-folding limit without inventing memory authority.
- [Safe MSR recovery preserves both value and error status](lessons/msr-safe-fault-status.md) — The invalid-MSR exception handler returned zero and -EIO, unlike ordinary MOV recovery.
- [Derived addresses lost the callable-storage effect](lessons/callable-storage-derived-pointers.md) — A variable record address was classified as data-only after its source object transported code.
- [Integer address operations erased a callback-storage refusal](lessons/numeric-code-storage-origin.md) — Numeric representation changes dropped an unresolved source effect without establishing pointer identity.
- [A missing producer write looked like a pointer-verifier failure](lessons/dropped-out-parameter-effects.md) — Lost producer effects came from call cuts; unused results and direct-store scans do not prove purity; restoration metadata does not close faithful execution.
- [Spills preserved a register class but lost its caller-frame identity](lessons/caller-frame-origin-through-spills.md) — Lost slot/frame facts and a genuine pointer-or-NULL join needed distinct explanations; more bindings did not close the named blocker.
- [A discarded frame conflict could return on a later loop edge](lessons/forgotten-frame-conflict-at-loop-join.md) — Remember disagreement across repeated joins; contextual coverage remains inferred and open.
- [Widening an unsigned value lost the intended 32-bit sign](lessons/signed-width-after-widening.md) — Historical signed-width repair has two bounded host assertions; later KVM launch stalled with no BusyBox oracle; all signed forms and faithful compiled execution remain open.
- [Internal device numbers did not match the userspace map-key ABI](lessons/device-number-abi-encoding.md) — Internal/stat device encodings differed; later KVM actions engaged after repair, full performance preflight stayed invalid.
- [LLVM’s stack diagnostic included the valid 512-byte boundary](lessons/px2-stack-diagnostic-boundary.md) — Three diagnosed frames equalled the stock limit rather than exceeding it.
- [Native extension promises did not bound independent global inputs](lessons/scalar-entry-extension.md) — LLVM relied on zeroext callers while independent stock verification supplied an unconstrained scalar.
- [The same UD2 assembly form represented warnings and terminal BUGs](lessons/warning-versus-terminal-traps.md) — Callsite exception metadata determined whether the trap could resume.
- [A BUG-table lowering had no records in the configured image](lessons/bug-table-rule-without-configured-records.md) — The image disabled BUG records, so a passing candidate reader applied to none of the selected trap failures.
- [Adding a return after a valid no-return call created unreachable instructions](lessons/noreturn-call-terminal-repair.md) — Inspect actual terminal registration before changing source control flow.
- [Linked MC branches needed virtual instruction addresses](lessons/linked-mc-pcs.md) — Section-relative branch evaluation lost cross-section targets once object relocations were resolved.
- [An inactive exception record made dead recovery code reachable](lessons/inert-exception-records.md) — A configured NOP or internal direct branch no longer had the original fault edge.
- [A resolved branch erased valid register facts](lessons/mc-branch-register-facts.md) — MC’s broad unmodeled-effect flag discarded facts that the known direct CFG edge preserved.
- [A register intrinsic’s metadata spelling crashed the backend](lessons/register-intrinsic-metadata.md) — A bare register-name string lacked the node expected by LLVM instruction selection.
- [Narrow and wide register intrinsics were labeled as a 64-bit move](lessons/register-intrinsic-width-binding.md) — Bind the actual LLVM value width, not only a register name.
- [Canonicalizing unselected loops broke a later field proof](lessons/unselected-loop-canonicalization.md) — LCSSA introduced pointer PHIs even when the effect pass unrolled nothing.
- [An undefined LLVM integer argument still needed a BPF scalar](lessons/undefined-integer-call-operands.md) — Optimization left a literal undefined operand while the call prototype still required a scalar register.
- [Nested table indices describe one modular address](lessons/nested-table-modular-addresses.md) — Preserve row-crossing and wrapped addresses; a 24-byte record stride can wrap onto another field.
- [Known bits do not retain the exact remainder interval](lessons/known-bits-remainder-interval.md) — A modulo-ten result needed divisor recognition to keep the bounds pass stable on repeated runs.
- [A fixed-array index refinement needs the actual access domain](lessons/fixed-array-access-domain-before-refinement.md) — Full-cell access and nonwrapping arithmetic justify the narrow refinement; a declared extent alone does not.
- [Source alignment and verifier storage rules are different obligations](lessons/source-alignment-versus-verifier-storage.md) — Unlocked x86 word instructions allow addresses that the stock BPF stack rules can still reject.
- [Kernel module flags misaligned the separate userspace oracle](lessons/native-oracle-module-stack-alignment.md) — The kernel’s eight-byte stack override was incompatible with the wrapper’s libc calls.
- [Weak alignment split a full-width per-CPU read](lessons/source-load-width-and-alignment.md) — Alignment one changed a source eight-byte GS read into byte loads.
- [Array views and masks did not establish allocation bounds](lessons/array-member-bounds-versus-allocation.md) — September 24’s broad inbounds mask was narrowed 26 minutes later; views, masks and unchanged build counts still do not establish actual allocation bounds.
- [A NULL store did not identify the callback span it could overwrite](lessons/null-store-does-not-resolve-callback-span.md) — Allocation facts later recovered one callback-bearing span while two sentinel spans and target closure remained open.
- [The generated global’s unnamed parameter invalidated program BTF](lessons/unnamed-btf-function-parameters.md) — A wrapper’s missing parameter metadata caused libbpf to discard the typed-contract experiment.
- [Loop state consumed preserved registers before all inputs fit](lessons/px2-call-live-value-spills.md) — Call-boundary spills depended on loop state and retained addresses as well as explicit inputs.
- [Seeing a callee did not remove its call-boundary spills](lessons/px2-visible-callee-call-boundary.md) — Stronger inferred effects left caller allocation unchanged when the call was retained.
- [The final GEP did not describe the complete constant-storage address](lessons/constant-storage-address-chains.md) — Separated row/cell addresses and dense record fields escaped the table matcher.
- [Mixed records did not require flattening every field](lessons/immutable-record-field-selection.md) — Exact immutable scalar-field selection preserved supported reads without flattening pointer neighbors or padding.
- [A real record sentinel and a read-only predicate needed separate proof structure](lessons/immutable-record-sentinel-predicates.md) — An actual immutable terminator and ordinary predicate outlining restored one independent body while its complete load still rejected.
- [Scalar port I/O was mistaken for access to callback storage](lessons/scalar-port-callback-effects.md) — Decoded scalar I/O narrowed storage effects without erasing register changes, string I/O or unresolved writers.
- [Constant scalar muxes can exhaust an otherwise compiling frame](lessons/constant-scalar-mux-live-values.md) — Ordinary CFG choices restored emission for select and bit-mask trees at greater code size, without an original SHA admission claim.


## Verification model

- [Component metadata checks rejected ordinary KOperation loads](lessons/component-metadata-check-broke-unsealed-koperations.md) — Nonzero component-authority metadata was imposed on unsealed descriptors; the requirement was restricted to the component mode that needed it.
- [A descriptor family did not describe each KOperation payload](lessons/koperation-descriptor-versus-call-payload.md) — Descriptor-table aggregation missed per-call requirements and repeated instances; exact payload requirements were retained before proof expansion.
- [JIT failure could expose restored KOperation calls to the interpreter](lessons/koperation-jit-failure-fallback.md) — KOperation descriptors required JIT execution after proof expansion; the printed fallback label did not inject a failed JIT.
- [A KOperation proof lacked a closed control-flow region](lessons/koperation-proof-control-flow.md) — Escaping branches and entry after the payload instruction broke proof/emission correspondence; boundary validation added before expansion.
- [Excluding an access changed an expected open binding](lessons/source-domain-exclusion-closed-open-binding.md) — A deferred source-effect candidate reduced unknown writes but failed an existing overrun control; its source-domain conflict and zero credited admissions remain explicit.
- [A verifier map binder was treated as an observable runtime dependency](lessons/verifier-map-binder-versus-live-runtime-dependency.md) — Historical placement recognizes a map value overwritten before use; three synthetic controls supply no native execution or general liveness proof; current faithful compilation remains open.
- [Explicit command-pointer progress survived Linux's overflow flag](lessons/px2-explicit-pointer-keeps-kernel-overflow-flags.md) — Explicit progress saved two BPF slots and modest processed work while retaining the kernel option, frame and spills.
- [Paired loops reached the processed-work limit at bound 36](lessons/px2-paired-loops-hit-work-limit-at-36.md) — Both bounded pointer and ordinal forms exhausted the unchanged work budget despite small static code and retained finite ranges.
- [Three-visit grouping lost the verifier's count relations](lessons/px2-three-visit-countdown-lost-count-relations.md) — Fewer source iterations reached a map-bound rejection after quotient and count ranges separated.
- [Four-visit groups retained bounds but exhausted verifier work](lessons/px2-four-visit-groups-retain-bounds-but-exhaust-work.md) — Useful logged scalar ranges coexisted with larger dispatch code and stock work-limit rejections.
- [Four-visit remainder last admitted with more stack accesses](lessons/px2-four-remainder-last-admits-with-more-stack.md) — Moving remainder visits after full groups admitted the bounded fixture despite larger frames and more static spills.
- [Four-visit work counters stayed equal through bound 39](lessons/px2-four-visit-work-counters-stay-equal-through-39.md) — Additional remainder cases executed while measured work stayed equal within the same full-group range.
- [Remainder-last four-visit grouping hits the work limit at bound 40](lessons/px2-four-last-hits-work-limit-at-40.md) — A tenth possible full group exhausted unchanged stock work limits despite identical static code and a smaller peak-state count.
- [Global record dispatch admits with more caller stack](lessons/px2-global-record-dispatch-admits-with-more-stack.md) — A real global dispatch function admitted the bounded walk with more calls and a larger caller frame, without a performance claim.
- [Static record dispatch admits with much more work than global dispatch](lessons/px2-static-record-dispatch-admits-with-more-work.md) — Matching compiler code with different BTF linkage separated caller-context checking from independent global verification work.
- [Static outlined dispatch reaches the work limit at the eleventh group](lessons/px2-static-dispatch-hits-work-limit-at-eleventh-group.md) — The static fixture admits at bound 43 but rejects at 44 while the matching global form admits both under unchanged stock limits.
- [Global record pointers exhausted caller checking before the callee](lessons/px2-global-record-pointer-caller-exhausts-work.md) — Moving record addressing into the caller lost the scalar-global work benefit before independent callee pointer validation began.

- [Linux's overflow flag reversed signed ordinal pointer promotion](lessons/px2-kernel-overflow-flag-reverses-ordinal-promotion.md) — The measured kernel option restored narrow scalar address formation and increased verifier work without changing stock budgets.
- [Wide ordinal pointer progress survived the kernel overflow flag](lessons/px2-wide-ordinal-keeps-kernel-overflow-flags.md) — A bounded signed 64-bit ordinal recovered advancing-pointer code while retaining Linux's overflow option and the same spills.

- [Signed ordinal promotion depends on arithmetic compilation rules](lessons/px2-signed-ordinal-restores-pointer-progress.md) — A bounded default-overflow fixture changed pointer progress and verifier work without establishing behavior under Linux's overflow flags.

- [Integer-field address observations needed value transport](lessons/integer-field-address-bits-versus-pointer-authority.md) — Exact declared integer fields permit scalar address-bit arguments while retaining destination memory and logical prototype contracts.
- [A descriptor operand did not bound later CPU table reads](lessons/descriptor-operand-versus-later-cpu-reads.md) — Descriptor loads retain opaque reads through their published table address despite a bounded immediate operand.
- [An interrupted SMAP access window does not become the callback's state](lessons/smap-access-window-versus-interrupt-frame.md) — Native interrupt entry cleared live AC while retaining and restoring the caller's saved access flag.
- [CMPXCHG16B faults differ from failed comparisons](lessons/cmpxchg16b-alignment-versus-comparison.md) — A mapped word-aligned operand can fault on stronger instruction alignment and preserve different expected-register outputs.
- [A compare/exchange mismatch still needs write permission](lessons/compare-mismatch-still-needs-write-permission.md) — Read-only mismatches fault and retain different register results despite unchanged final memory bytes.
- [Two visits per iteration admitted a branch walk at greater code and stack cost](lessons/px2-paired-branch-visits-trade-proof-work-for-text.md) — Grouping preserved the bounded fixture's visits and admitted its next bound while increasing code, frames and some verifier work.
- [A nullable reload did not establish a valid write destination](lessons/nullable-reload-is-not-a-valid-write-destination.md) — A load-only NULL-store/reload chain admitted a destination write despite correct value typing and field authority, stopping rollout.
- [A typed store must preserve the verifier's read-side nonnull facts](lessons/typed-store-read-facts.md) — Source-derived views admit real LRU execution, but a nullable field reload still admits an invalid write destination; rollout stops.
- [Union pointers and expired RCU pointers share a trust modifier](lessons/union-pointers-and-expired-rcu-share-trust.md) — Initial union walks and expired RCU stores shared PTR_UNTRUSTED; source-derived subobject arguments pass stock global checking without a trust waiver.
- [An absent configured field was not a verifier rejection](lessons/missing-fixture-prerequisite-not-verdict.md) — A missing source or BTF prerequisite supplied no verifier verdict and required an explicit untested row.

- [An inserted offset ceiling lacked its source range argument](lessons/constant-ceiling-without-source-range.md) — A slab offset guard moved the reported verifier frontier without establishing the source bound that made its new condition redundant.
- [Depending on a loop counter did not prove progress](lessons/ssa-dependence-versus-loop-progress.md) — Machine-operation identity and SSA dependence did not establish an increasing recurrence or a source trip bound.
- [An inner countdown did not bound its enclosing cycle](lessons/inner-countdown-versus-enclosing-cycle.md) — Shared synthetic retry counters and later reset countdowns needed whole-cycle source bounds; instruction order and graph reachability supplied none.
- [A bounded string length does not describe the whole destination](lessons/user-string-termination-and-tail.md) — Equal successful string lengths concealed truncation ambiguity and different tail bytes at page boundaries.
- [A typed syscall register frame differs from its raw address](lessons/syscall-task-register-pointer-types.md) — Actual entry/helper pointer types permitted readable fields without granting register writes or authority to raw frame bits.
- [EFAULT at syscall entry can leave user bytes written](lessons/syscall-user-store-failure-effects.md) — Matching nofault helper effects did not establish direct pointer authority, faulting-copy equivalence or completed-byte counts.
- [Unavailable callee effects kept otherwise known callback bindings open](lessons/unavailable-callee-effects-keep-bindings-open.md) — Missing writing bodies remained explicit effects even when other callback stores and pass ordering were known.
- [A native tail prototype did not cover every caller storage domain](lessons/native-tail-effects-source-domains.md) — Complete instruction writes could not close effects while the native tail selected only one of the actual caller's source identities.
- [An operand footprint was not a complete call effect](lessons/operand-footprint-not-call-effects.md) — A faulting operation's memory annotation omitted its separate status destination; the complete-effect candidate was withheld without an established WK gain.

- [Private subprogram frames survive bounded task-to-NMI overlap](lessons/private-stack-subprogram-nmi.md) — Distinct private frames preserved caller and callee words in the scoped control while same-program entry still suppressed nested work.

- [The stock private-stack guard skipped every same-program NMI call](lessons/private-stack-nmi-work-suppression.md) — Intact outer storage accompanied omitted nested work in the shared-program control, so preservation alone did not establish faithful entry.

- [An exception return admitted another NMI onto a live IST stack](lessons/nmi-exception-return-live-stack.md) — Exception return allowed nesting before outer NMI completion, corrupting a reused IST stack in the fixed-top control.

- [An exact source progress count lost its useful range in the final recipe](lessons/population-count-range-reformation.md) — Optimization reformed count and scan operations, leaving a faithful scoped candidate rejected under unchanged proof budgets.

- [Normalizing GS in an NMI did not normalize the page tables or stack](lessons/nmi-partial-entry-stack-and-root.md) — A partial entry needed separate GS, root and stack ownership before hardware frames and compiled locals could be safe.
- [A queued NMI reused IST after the active handler returned](lessons/nmi-queued-ist-reuse.md) — Accepted NMI requests remained pending until return, so the measured IST reuse did not overlap live handler words.

- [A pure repeated-subtraction loop needed its arithmetic summary](lessons/guarded-subtraction-loops.md) — A guarded effect-free recurrence became quotient/remainder arithmetic while unsupported effects and intermediate values stayed intact.

- [A call-free component was required to advertise kfunc calls](lessons/optional-kfunc-relocations.md) — Optional call counts and relocations must describe the selected closure.
- [Masked pointer words retained a pointer kind before narrow spills](lessons/masked-pointer-narrow-stack-spill.md) — Source numeric bits and stack width did not remove the verifier pointer kind.
- [A memory fence left a warmed translation active after the PTE changed](lessons/pte-fence-versus-tlb-invalidation.md) — Native warmed accesses retained old permissions and physical destinations until explicit invalidation, despite an intervening fence.
- [A remote invalidation request and its queue lock do not establish completion](lessons/remote-tlb-request-completion.md) — A cleared dispatch lock and fresh access preceded the remote invalidation acknowledgment in native controls.
- [A reused async-call record still has an older invocation in flight](lessons/async-csd-reuse-overlaps-callbacks.md) — A new invocation completed while the older callback still held its captured function and argument and had a pending store.
- [An x86 release flag did not complete preceding non-temporal stores](lessons/non-temporal-stores-before-completion.md) — Release and compiler-only ordering left MOVNTI stores outstanding in native controls while the source hardware fence changed the observed result.
- [Moving INVLPG before stores lost the tested completion ordering](lessons/invalidation-position-versus-store-completion.md) — Native controls observed stale streaming-store data after moving invalidation earlier despite later probes following the new mapping.
- [Collecting completion flags did not order remote streaming stores](lessons/collecting-completion-versus-remote-store-order.md) — Native multi-CPU controls retained stale data after flag collection and a collector fence while writer-side completion paths differed.
- [A returned MMIO command did not complete its DMA transfer](lessons/device-command-versus-dma-completion.md) — A native asynchronous-device control retained old destination bytes after a command, CPU fence or readback until the device-completion wait finished.
- [Reprogramming did not redirect the original DMA transfer](lessons/device-reprogramming-kept-original-dma.md) — Early parameter and RUN-clear writes left the native device transfer using its original destination until actual completion.
- [DMA interrupt status did not identify the current transfer](lessons/device-irq-status-versus-transfer-identity.md) — An old pending cause arrived while the successor remained active, and repeated completions could share one sticky cause.
- [IRQ synchronization did not finish the device's DMA](lessons/irq-synchronization-versus-dma-ownership.md) — Interrupt synchronization returned while the device still owned and later wrote its live destination.
- [PCI bus-master permission did not describe DMA command completion](lessons/busmaster-permission-versus-dma-command.md) — Permission changes and command completion differed from actual data delivery in the native device control.
- [Disabled device decoding returned false idle bits while DMA continued](lessons/disabled-bar-zero-versus-dma-completion.md) — Zero command reads from a disabled register window preceded the accepted transfer's later writes.
- [An accepted DMA command did not snapshot its live source](lessons/dma-source-mutation-before-completion.md) — Changing live source bytes before completion changed delivered data despite a CPU fence and command readback.
- [An MMIO acknowledgment was an action rather than a stored bitfield](lessons/mmio-acknowledgment-is-not-stored-bitfield.md) — Read-modify-write expressions cleared unrelated causes or retained their own cause on a write-one-to-clear register.
- [Hard-interrupt SIMD permission depended on the interrupted FPU scope](lessons/hardirq-simd-inherits-fpu-ownership.md) — Identical IRQ-disabled hard entries either preserved or corrupted live caller registers according to source FPU ownership.
- [Task SIMD permission did not transfer to its masked hard interrupt](lessons/task-fpu-permission-versus-masked-hardirq.md) — A fresh interrupt check refused SIMD until the final bottom-half mask was released despite true task-side observations.
- [Interrupt C entry used a different direction flag from its saved frame](lessons/interrupt-direction-flag-versus-saved-frame.md) — C copied forward with DF clear while return restored the interrupted caller's set direction flag.
- [NMI entry can inherit the other mapped GS owner at kernel privilege](lessons/nmi-interrupted-gs-owner.md) — Saved privilege and disabled IRQs did not identify the mapped GS owner inherited by a real NMI.
- [Kernel privilege at SYSCALL entry did not establish GS, page tables or stack](lessons/syscall-entry-mixed-machine-state.md) — Native calls before the complete machine handoff reached another physical owner and wrote user-stack memory.
- [Catch-up reported success without replaying work](lessons/catchup-success-without-progress.md) — A successful catch-up call can mean either completed work or an empty queue.
- [An untrusted task supplied its own authorization label](lessons/self-assigned-label-versus-trusted-authorization.md) — A policy cannot obtain a trusted authorization fact merely by accepting a label supplied by the task it is supposed to constrain.
- [A complexity concern became an untested verifier impossibility claim](lessons/unexecuted-verifier-impossibility-claim.md) — Knowing that the stock BPF verifier has limits does not establish that a whole class of OS operations is impossible.
- [A shared-kernel pathname view was considered a tenant boundary](lessons/shared-kernel-view-versus-tenant-isolation.md) — Giving a task a different pathname view does not isolate its kernel or mediate every way it can obtain an existing object.
- [Shared thread defaults were mistaken for an impossible mount view](lessons/thread-mount-view-impossibility.md) — A default shared mount namespace does not establish that two threads can never obtain different mount views.
- [A failed bulk store retains its completed writes](lessons/nofault-store-prefix-effects.md) — EFAULT left completed source writes intact while final snapshots established only the measured fixed-image effects.
- [A readable mapped page can still fault on a kernel store](lessons/read-only-alias-nofault-stores.md) — A read-only virtual alias rejected stores despite successful reads and an allocated shared physical page.
- [A read-only mapping did not make its shared bytes immutable](lessons/read-only-alias-not-immutable.md) — Writes through another mapping changed bytes observed through the read-only alias.
- [A retained address followed changing mappings; stale translations stayed unobserved](lessons/nofault-mapping-transitions.md) — Mapping changes were observed, while zero stale unflushed accesses left invalidation necessity unmeasured.
- [An admitted user-write helper could not perform a kernel store](lessons/user-write-helper-kernel-destination.md) — Task and interrupt calls refused kernel destinations despite helper program admission.
- [Disabled task IRQs did not reproduce hard-interrupt user stores](lessons/interrupt-context-versus-disabled-irqs-user-copy.md) — A resident user destination and the same admitted component still had different copy effects in task and actual interrupt contexts.

- [More grouping had diminishing proof-work returns and more total states](lessons/px2-loop-octets.md) — Eight-step grouping saved processed work while enlarging remainder code and increasing some state counts.
- [A smaller grouped loop can require more stock verifier work](lessons/px2-loop-sixteen.md) — Sixteen-step grouping reversed the proof-work benefit for one static caller ordering.
- [Disabling unrolling did not retain an optional one-iteration loop](lessons/px2-loop-thirtytwo.md) — Optimized IR and BPF contained no loop, so lower proof work did not establish improved loop handling.
- [An extra count bit restored iteration and increased proof work](lessons/px2-loop-thirtytwo-wide.md) — Widening the defined count restored a backward jump and increased proof work while changing the tested range.
- [Retaining both loops did not give larger groups a uniform proof benefit](lessons/px2-loop-wide-grouping.md) — At a common bound the measured grouping benefit still depended on linkage and caller order.
- [Intermediate volatile writes changed the cost of grouping steps](lessons/px2-loop-volatile-grouping.md) — Retained stores prevented arithmetic folding and increased proof work despite fewer states.
- [Shared volatile steps saved text but changed proof costs](lessons/px2-loop-volatile-outlining.md) — Shared steps shrank JIT text while increasing static proof work and adding unmeasured runtime calls.
- [A larger shared effectful body reduced proof work while growing text](lessons/px2-loop-volatile-group-outlining.md) — Sharing whole groups reduced verification work but grew text relative to sharing each step.

- [Explicit page-fault disabling is a count, not an interrupt-context flag](lessons/pagefault-disable-inheritance.md) — Native and compiled read controls preserved inherited nesting while distinguishing atomic context and fault-handler state.
- [A failed native nofault copy did not retain its initialized destination](lessons/nofault-copy-error-destination.md) — The actual error path invalidated an oracle borrowed from a hand-written MOV.
- [A matching nofault status can hide erased destination writes](lessons/kernel-nofault-copy-prefix.md) — A bulk probe helper cleared completed native copy prefixes despite matching EFAULT results.

- [Narrowing an equality loop's source bound did not narrow its comparison](lessons/px2-paired-byte-bound.md) — A representable source-bound cast left optimized widths, emitted bytes and proof work unchanged.
- [Less total proof work did not mean fewer states per instruction](lessons/px2-loop-quartets.md) — Quartet grouping reduced processed work while adding remainder code and changing local state counts differently across callers.

- [An admitted byte-source loop actually used a widened 64-bit counter](lessons/px2-paired-byte-up-counter.md) — Optimized progress width prevented an admitted source-byte loop from answering the retained-byte admission question.
- [A masked byte equality loop admitted but amplified caller-context work](lessons/px2-paired-byte-equality.md) — Successful loads retained a 40.6-fold static proof-work difference for reversed caller masks.

- [A generic safety comparison lacked a stated property](lessons/safety-label-without-property-scope.md) — Calling one OS mechanism safer does not say whether the claim concerns memory access, policy-output validation, permissions, lifetime or complete filesystem correctness.
- [A loaded value could not replace the source fault status](lessons/fault-status-store-effects.md) — Valid zero and sentinel values defeated guessed success predicates while explicit status preserved the bounded store protocol.
- [A 32-bit check bounded a different index copy](lessons/truncated-index-check-copy.md) — Source-width buffer loads repaired the real index flow while the earlier fixture mask remained limited to its closed producer.
- [Recoverable kernel loads returned through hard-interrupt entry state](lessons/hard-interrupt-load-fixup.md) — Real hard-timer faults restored measured entry boundaries while retaining different native, typed-read and helper fault contracts.
- [An 8-bit countdown lost admission despite a 0–31 source range](lessons/px2-paired-byte-counter.md) — Byte narrowing added a masked exit-test copy and reached the stock pending-path limit.
- [Narrowing a paired-loop counter saved six JIT bytes with unchanged proof work](lessons/px2-paired-counter-width.md) — A 32-bit internal counter reduced native code size while retaining the measured verifier work and scalar arguments.
- [The negative load oracle expected the wrong verifier errno](lessons/negative-verifier-test-wrong-errno.md) — A rejected program does not necessarily return EPERM.
- [SMAP can reject an access before exception-table lookup](lessons/smap-before-exception-fixup.md) — A native NULL access oopsed before fixup lookup, so address class and entry flags belong to the access contract.
- [A zero branch weight did not make the continuation unreachable](lessons/zero-weight-not-unreachable.md) — Valid countdown inputs traversed a continuation with zero predicted weight, so frequency metadata cannot remove source paths.
- [Paired recurrence steps reduced proof work but enlarged code](lessons/px2-loop-pairing.md) — Pairing a pure bounded recurrence reduced measured stock proof work while increasing BPF and JIT size.
- [Moving the odd recurrence step changed proof work without changing code size](lessons/px2-paired-odd-placement.md) — Equal-size placements helped one static caller arrangement and hurt another.
- [A raw-tracepoint wrapper adds its own RCU scope](lessons/raw-tracepoint-rcu-entry-depth.md) — Native caller nesting differed from compiled entry nesting because the actual stock wrapper added protection.
- [Ending a local RCU scope revokes a saved pointer's qualifier](lessons/rcu-pointer-qualifier-after-unlock.md) — A saved parent remained readable but failed task-storage's stronger contract, while reloading could change source observations.
- [RCU protection does not freeze a parent field](lessons/rcu-protection-does-not-freeze-parent.md) — Concurrent replacement left a saved old parent live while a new field load selected a different object inside the same protected read.
- [Selected-target traversal skipped completed symlink cleanup](lessons/selected-target-skipped-symlink-stack-cleanup.md) — Selected-target completion must release prior symlink state; read/unmount tests do not directly count link-stack cleanup.
- [Invalid target errors depended on pathname walk mode](lessons/zero-target-error-walk-mode.md) — Validation placed after a pathname fast-path branch can give one malformed request different errors depending on cache and RCU state.
- [A fixed denylist did not establish a declared-input sandbox](lessons/denylist-versus-declared-input-sandbox.md) — Hiding one known private file does not establish that a build action can access only its declared inputs.
- [A registry counter error could bypass required dispatch](lessons/negative-filter-counter-fail-open.md) — Saturation, conservative hash entries and ordered publication preserve dispatch; exceptional arithmetic controls remain open.
- [Sequence publication needed a non-sleeping writer on PREEMPT_RT](lessons/rcu-sequence-writer-preemption.md) — Short non-sleeping publication covers counters and pointers; allocation and RCU waits stay outside, with RT stress unestablished.
- [Redirect treated a positive VFS hash return as failure](lessons/vfs-hash-negative-error-convention.md) — A filesystem callback’s nonzero return is not necessarily an error.
- [Moving a loop mask across the call did not remove caller-context work](lessons/px2-loop-mask-call-placement.md) — Equivalent arithmetic placement changed arguments and instruction widths while leaving the static proof-work gap.
- [Narrow loop counters reduced JIT size without reducing proof work](lessons/px2-loop-counter-width.md) — Proven local 32-bit arithmetic saved four native bytes while BPF slots and measured verifier work stayed unchanged.
- [Countdown proof cost depends on verification context](lessons/px2-loop-counter-direction.md) — Counting down reduced measured static work while increasing independent-global work with unchanged code size.
- [Hiding backing names in readdir did not deny direct access](lessons/directory-hiding-versus-access-control.md) — A directory listing can omit a file while direct lookup still opens it.
- [The suffix rule redirected its own backing name](lessons/redirect-rule-also-selected-backing.md) — A broad pathname transformation can apply to its own target names.
- [Parsed BTF does not make a kernel call available](lessons/bootstrap-btf-call-registration.md) — Resolved RCU call IDs still rejected before stock registration, which remained separate from scope ownership checks.
- [Branch-selected loop bounds added work at one shared static call](lessons/px2-shared-call-loop-bounds.md) — One emitted call site and equal body sizes still had different proof work when caller ranges varied by branch.
- [LLVM merged branch-local calls before the verifier could distinguish them](lessons/px2-branch-call-merging.md) — Optimized fixtures contained one call site, so the intended comparison of source call placements was not established.
- [Clang combined byte writes into a wider context store](lessons/coalesced-context-stores.md) — Source assignments written one byte at a time do not require the compiler to emit byte stores.
- [The generic cgroup runner treated policy PASS as denial](lessons/cgroup-runner-return-contract.md) — Reusing a subsystem runner also reuses its return-value convention.
- [Private BPF stacks depended on the real entry's recursion guard](lessons/private-stack-entry-guard.md) — Per-program per-CPU storage needed the measured entry's guard to avoid nested aliasing.
- [Caller bounds did not constrain an independently verified global loop](lessons/px2-global-loop-caller-bounds.md) — Masked caller inputs did not bound the stock global callee's independently checked scalar.
- [A value-preserving stack atomic lost its verifier range](lessons/stack-atomic-range-loss.md) — Atomic OR-by-zero kept executed values but erased bounds needed by a later indexed access.
- [The launch closure exceeded the stock BPF call depth](lessons/stock-call-depth-versus-generated-depth.md) — Portal frames and finite boundary plans must be distinguished from the actual complete closure under the stock frame limit.
- [A stack-local initializer stored a caller-frame pointer across a subprogram boundary](lessons/stack-self-reference-across-subprograms.md) — Caller-object links need faithful frame/effect handling; later private-mode controls cover one fully cleared slot and load only, with general lifetime admission open.
- [A basename or broad parent rule selected the wrong sibling](lessons/path-selection-key-scope.md) — A component name alone does not identify a path within multiple directories.
- [Inherited protection does not own a local unlock](lessons/inherited-protection-and-local-unlock.md) — Entry protection did not authorize an unmatched local RCU release or IRQ restore.
- [Inlined typed reads did not resolve a canonical global's BTF type](lessons/canonical-global-btf-ambiguity.md) — Single-GS production and inlined execution succeeded while the canonical callee’s typed argument remained ambiguous.
- [The chosen attach API enabled undefined policy composition](lessons/attach-api-implicit-policy-composition.md) — A convenient attachment API can introduce ordering and hierarchy semantics that the component or policy contract never defined.
- [Loop convergence was moved into a project-specific verifier arm](lessons/loop-widening-versus-termination.md) — Clearing precision and widening an arriving loop state changed the checker, with termination still separate.
- [A verifier extension called widening with incompatible frame depths](lessons/verifier-extension-frame-invariant.md) — Changing one verifier convergence rule can invalidate invariants assumed by its internal analysis helpers.
- [A read-only-after-init value still lacked a verifier range](lessons/ro-after-init-use-contract.md) — Post-init immutability supplied neither a consumed range nor initialization proof; retired zero-offset projections changed the subject; faithful lowering remains open.
- [L1/L2/L3 compatibility layers changed the proof goal](lessons/compatibility-layering.md) — Arena-isolated compatibility components preserved an intermediate architecture rather than typed static safety.
- [Runtime fallback did not supply static admission](lessons/native-fallback.md) — Checked entry and native fallback transferred unresolved compiler obligations to execution.
- [A rejected entry returned zero without recording its fault](lessons/entry-rejection-status.md) — An unwind placeholder escaped as success until invocation-local fault propagation was fixed.
- [A negative source seek result escaped as a successful position](lessons/source-error-result-channel.md) — The adapter needed the source operation’s error convention before updating live state.
- [Per-variable CPU arrays changed Linux addresses](lessons/percpu-instance-arrays.md) — A verifier-friendly representation broke the in-place per-CPU design.
- [BTF did not accept a pointer to a DATASEC](lessons/btf-datasec-pointer.md) — The per-CPU extent loaded, but its proposed producer prototype failed BTF validation.
- [this_cpu_off was a delta, not a typed section base](lessons/percpu-delta.md) — A read-only slot and scalar relocation value could not grant section access.
- [Memory bytes did not retain pointer provenance](lessons/loaded-pointer-is-scalar.md) — A valid containing-object pointer did not type its stored address word; September ARRAY relocation and cast controls locate the lost authority.
- [Union embedding type walk](lessons/union-embedding-type-walk.md) — Follow exact source and BTF storage relationships without treating overlapping alternatives as interchangeable.
- [Repeated narrow contracts signaled a memory-model gap](lessons/typed-memory-model.md) — The approved typed-store rule must check values, modeled lifetime and writer authority, with its decisive matrix still required.
- [A const scalar pointer did not describe a native function's buffer extent](lessons/native-buffer-argument-extent.md) — Readonly is a permission, not a buffer-length proof.
- [Arena acceptance did not prove object memory safety](lessons/arena-confinement.md) — Cast and subtraction-byte controls do not prove object extent, authority or faults; the incomplete authority audit was corrected.
- [An arena free call returned without freeing the intended page](lessons/arena-free-representation.md) — Address-space conversion changed the value consumed by the allocator.
- [A zero-delta atomic read selected a rejected arena instruction](lessons/arena-atomic-read-selection.md) — Constant and runtime operands selected different atomic opcodes and contracts.
- [Pointer-return functions could not be BTF-global](lessons/pointer-return-globals.md) — Static caller-context checks remained necessary for real pointer returns.
- [The variadic state pointer exceeded the call-register limit](lessons/variadic-state-register-pressure.md) — Fixed integer words share the existing frame when four pointer inputs leave no register for a separate scalar packet.
- [Argument lowering rejected an unchanged pointer result](lessons/variadic-argument-lowering-pointer-results.md) — Preserving the original pointer result and logical prototype unblocked argument lowering without establishing pointer dereference authority.
- [BTF-global linkage lost the scalar bound supplied by a caller](lessons/btf-global-caller-range-loss.md) — The unchanged two-member diagnostic admitted through synthetic entries but rejected independent global checking of an unconstrained CPU argument.
- [Admitted faulting reads could return zero](lessons/fault-semantics.md) — JIT exception recovery differed from native Linux fault behavior.
- [A successful nofault read still issued its fallback read](lessons/nofault-reader-effect-order.md) — Unconditional helper calls changed the tested read-effect sequence.
- [A read-only cast could erase a source null check](lessons/readonly-cast-source-nullness.md) — August return casts and the later field-load trial rewrote null observations; non-null verifier descriptions must stay separate from source values.
- [A compiled exception path lacked the guest’s unwind support](lessons/bpf-exception-unwinder-support.md) — Noreturn terminal emission and configured bpf_throw support failed independently.
- [Privileged admission tolerated uninitialized stack reads](lessons/privileged-stack-reads.md) — A privilege-dependent load verdict did not establish defined source behavior.
- [A callable prototype did not establish its execution context](lessons/execution-context.md) — Sleeping, IRQ, RCU and per-CPU contracts had to come from real callers.
- [A fixed wait slot did not identify every Linux wait queue](lessons/fixed-wait-slot-versus-queue-identity.md) — A wait marker's fixed slot left actual queue identity, variants and condition/wake protocols unresolved.
- [A legacy replacement fixture failed in both control and candidate](lessons/legacy-replacement-fixture-shared-failure.md) — A same-image control failed too; unavailable debug exit explains the later timeout, not replacement EIO.
- [Reference guards and context state](lessons/reference-guard-versus-context-state.md) — Release balance, entry lifetime and preemption state require separate evidence.
- [Hashing an object’s address needed its original numeric value](lessons/pointer-address-hash-versus-storage-pointer.md) — A relocated storage capability did not preserve Linux wait-bucket identity or authorize integer arithmetic.
- [Address arithmetic equality did not create pointer authority](lessons/pointer-roundtrip-origin.md) — Round-trip and tag rules needed a complete original pointer graph.
- [A copied object's address was not the original Linux address](lessons/address-representation-substitution.md) — Kernel/map/arena addresses differ; alias repairs and September subtraction casts need a full-width source-value argument; faithful compiled behavior remains open.
- [A numeric counter or free call did not prove lifetime](lessons/allocation-reference-protocols.md) — Owning producers, aliases and cleanup paths had to compile together.
- [Global helpers lost caller-held preemption and RCU state](lessons/global-scope-effects.md) — Independent prototype checks could not transfer scope effects across the call.
- [A provider load mode rejected the calls its source required](lessons/provider-call-mode-contract.md) — A mode/image contract must permit the actual calls; a stock label alone does not identify it.
- [The runtime BTF retained a function signature but lost its effect tags](lessons/effect-tags-lost-at-btf-emission.md) — Final signatures do not establish that source effect annotations survived emission.
- [Source inventories did not establish exclusive ownership](lessons/source-census-authority.md) — Missing pointer members, interior aliases and ambiguous views limited discovery claims.
- [Field-write authority was available only after verification](lessons/field-write-authority-after-verification.md) — A post-load descriptor and access callback without the loading program could not constrain that program’s writes.
- [Offsets outside every matching object were counted as ownership evidence](lessons/out-of-object-offset-ownership.md) — Retain mismatched offsets as diagnostics; exact arithmetic does not establish an in-object source write.
- [Compiler retention references were counted as runtime registration](lessons/compiler-retention-versus-runtime-registration.md) — llvm.used references retained definitions but supplied no runtime ops binding or object owner.
- [Writer overlap overrode a conflicting typed registration target](lessons/writer-overlap-overrode-typed-target.md) — A callback/writer-overlap winner cannot contradict an observed typed object destination.
- [Different field names were assigned owners for overlapping storage](lessons/overlapping-btf-member-ownership.md) — A single writer source per field name did not establish disjoint bytes; overlapping BTF members remained ambiguous.
- [LLVM and BTF member numbers did not identify the same field](lessons/llvm-btf-member-index-mismatch.md) — Match a unique layout, byte offset and table-pointer type; LLVM and BTF field indices can differ.
- [An ops table's folded LLVM type name selected the wrong BTF layout](lessons/folded-ir-ops-type-versus-btf-layout.md) — Corroborate a table's source layout from actual callback and binding contracts after LLVM type folding.
- [Pointer canonicalization erased an explicit first-field path](lessons/zero-offset-member-path.md) — Equal byte addresses can retain different source member paths.
- [A bitfield access was labeled with the storage word's first member](lessons/bitfield-storage-word-versus-member-identity.md) — Recover the actual member and bit span before converting a word-level observation into a typed field import.
- [An arena reservation was not a trapping guard page](lessons/reserved-arena-guard.md) — Allocation exclusion did not detect invalid accesses.
- [Literal null was confused with pointer and joined scalar facts](lessons/literal-null-versus-joined-scalar.md) — ZERO repaired direct cast placement; zero/nonzero joins and native fault equivalence remained unestablished.
- [A valid arena offset zero collided with the missing-root sentinel](lessons/zero-arena-offset-versus-missing-root.md) — The first allocation was live at offset zero, which the handle table also used for absence.
- [Hard interrupts can arrive during softirq processing](lessons/hardirq-nests-over-softirq.md) — The recorded failed assumption treated interrupt context bits as mutually exclusive.
- [Machine instruction results need different verifier contracts](lessons/koperation-scalar-and-irq-token.md) — integer machine results, pointer capabilities and saved IRQ-state tokens cannot share one abstract contract.
- [Context conversion remains part of a compiled entry's ABI](lessons/syscall-prototype-context.md) — The verifier rewrote source context accesses to the socket-filter runtime context layout.
- [Per-CPU object lifetime does not imply current-CPU identity](lessons/percpu-pointer-cpu-identity.md) — A valid per-CPU pointer can keep naming the old CPU after its holder migrates.
- [CPU pinning does not exclude another task or a hard interrupt](lessons/percpu-pinning-versus-exclusion.md) — Keeping a per-CPU pointer on its selected CPU did not prevent same-CPU tasks or hard timers from changing its contents.
- [Bottom-half disable does not mean that a softirq callback is running](lessons/bottom-half-disable-versus-softirq-entry.md) — The legacy predicate included masked tasks as well as serving callbacks, while nested deferral left queued work pending.
- [Field permission did not establish stored-value safety](lessons/px2-field-authority-value-type.md) — An experimental destination-field table admitted an invalid integer value into a pointer field.
- [Small loops can exhaust stock verifier proof work](lessons/px2-loop-proof-work.md) — Ten-to-fifteen-instruction fixtures reached the processed-instruction limit despite tiny static code.
- [Kernel privilege did not identify the active GS base](lessons/swapgs-active-base-state.md) — SWAPGS changed the mapped owner without changing CPL, so bounds alone missed the wrong owner.
- [Folding a signed-index bias lost the verifier’s address bounds](lessons/signed-index-bounds-folding.md) — A control for scalar extension also introduced a separate signed table-address failure.
- [Stock call-chain stack limits depended on private-stack eligibility](lessons/px2-private-stack-call-chains.md) — A possible tail call disabled the mode that admitted separate 320-byte frames.
- [A context field address was not an allowed map-key pointer](lessons/context-field-as-helper-key.md) — The policy needed a scalar copy whose stack address the helper contract permitted.
- [A user-copy helper lost the native partial prefix and byte count](lessons/user-copy-partial-prefix.md) — Normalizing errors concealed observable differences in partially completed copies.
- [The copy adapter consumed bytes without advancing the iterator count](lessons/iterator-copy-progress.md) — Byte delivery and iterator progress must describe the same source operation.
- [A valid user mapping still failed a nofault read](lessons/user-memory-residency-and-sleeping.md) — Faulting access populated an untouched page while nofault access returned EFAULT.


## Components and switching

- [Primary page permissions did not cover direct-map aliases](lessons/primary-page-permissions-versus-direct-map-aliases.md) — Alternate views need the same backing and permissions; August checks cover selected aliases, not every possible mapping.
- [Component identity was mistaken for entry-method identity](lessons/component-identity-collapsed-entry-methods.md) — Historical set/edge reader permits distinct methods in one component; duplicate methods still refuse; compiled typed-entry linking remains open.
- [Checking a call table once depended on unchanged bindings](lessons/cached-call-target-checks-versus-immutable-bindings.md) — Reverted private-executor cache tested renewed admission, while unchanged-epoch binding lifetime and the withdrawal diagnostic were unestablished.
- [Losing the last external descriptor need not schedule cycle collection](lessons/px1-scm-rights-cycle-collection.md) — Unreachable socket cycles retained queued readers until collection was requested and actual file releases completed.
- [A queued socket can retain files inside its own receive queue](lessons/px1-scm-rights-nested-receiver.md) — Queued socket ownership retained an inner queue and its original files after every direct descriptor closed.
- [A retained non-socket file does not root its owning socket cycle](lessons/px1-scm-rights-cycle-retained-reader.md) — Collection removed queued owners while a separate reader reference preserved its original methods until final close.
- [Collecting queued owners leaves an entered sleeping call alive](lessons/px1-scm-rights-cycle-sleeping-reader.md) — A sleeping read retained its file and wait after collection dropped queued owners and every reader descriptor closed.
- [One reader file can retain several entered calls after collection](lessons/px1-scm-rights-cycle-two-readers.md) — Joining one read left its sibling's original file and wait alive after descriptors and queued owners disappeared.
- [A mapping retains future methods after file descriptors disappear](lessons/px1-scm-rights-cycle-mapped-reader.md) — A retained VMA invoked original fault methods after descriptor and queued owners disappeared in a native control.
- [Parent prefault and unmap do not retire an inherited mapping's methods](lessons/px1-scm-rights-cycle-inherited-mapping.md) — Fork retained file and operation ownership while a child's later access still required an original fault after parent unmap.
- [Early exec errors retain an inherited mapping's future methods](lessons/px1-scm-rights-cycle-mapping-exec.md) — Successful exec removed the last VMA while tested early failures retained original callbacks until actual unmap.
- [Reversing a permission change need not undo a mapping split](lessons/px1-mapping-split-owners.md) — Split VMAs retained distinct file owners and original callbacks after permission restoration until each surviving part unmapped.
- [Unmapping a remembered source address can leave moved methods alive](lessons/px1-mapping-move-owners.md) — Moving a VMA retained original file methods while a successful unmap of its vacated source address removed no owner.
- [Moving translations can leave two owners of original file methods](lessons/px1-mapping-dontunmap-owners.md) — Retaining the source VMA allowed original refaults while source and destination independently kept the file methods alive.
- [Removing a middle range can increase surviving mapping owners](lessons/px1-mapping-dontunmap-partial.md) — Unmapping the source middle split its surviving fragments while the moved destination retained another original-method owner.
- [Source rollback did not restore the previous fixed destination](lessons/px1-mapping-move-rollback.md) — A failed driver callback restored source translations but left the previous destination mapping and its reader removed.
- [Failed callback cleanup did not reverse its workqueue effect](lessons/px1-mapping-failed-work.md) — Pending original work survived remap failure and final reader release unless its separate inverse canceled it.
- [Synchronous cancellation joined a later write without undoing it](lessons/px1-mapping-running-work.md) — Cancellation joined an already executing callback's later write while its return value separately reported pending-item removal.
- [Sleeping under mmap's read lock delays original VMA teardown](lessons/px1-mapping-sleeping-fault.md) — An ordinary sleeping fault retained the original lock and VMA until completion, extending the measured unmap wait.
- [Final VMA close did not finish a pinned-file retry callback](lessons/px1-mapping-retry-fault.md) — A lock-dropping callback outlived VMA close through its separate file pin and returned retry after original teardown.
- [A pinned file did not bind the address used by native retry](lessons/px1-mapping-retry-rebind.md) — The entered callback retained its original file while the caller's retry re-found a replacement VMA at the same address.
- [Native user copy can mix mapping objects and overwrite an earlier prefix](lessons/px1-mapping-retry-copy.md) — A successful native copy combined old and replacement bytes and overwrote an observed prefix after the sleeping fault resumed.
- [Destination alignment changes bytes retained after native copy retry](lessons/px1-mapping-copy-alignment.md) — The bounded native control's alignment changed both the retained original prefix and the replacement pages faulted during resumption.
- [Short-copy progress can differ from bytes already stored](lessons/px1-mapping-copy-short.md) — Native retry retained stores beyond reported progress for one API while the other zeroed its reported remainder.
- [Native copy recovery can finish a retained source prefix after a retry](lessons/px1-mapping-copy-surviving-prefix.md) — Retaining the earlier page lets native retry recovery finish its prefix while surviving mappings keep the original file alive.
- [Native retry can overwrite earlier stores with changed source-prefix bytes](lessons/px1-mapping-copy-prefix-mutation.md) — Recovery reread a changed source prefix and overwrote earlier stores while returning the same remaining count.
- [A resident but unreadable source prefix still owns its original methods](lessons/px1-mapping-copy-prefix-protection.md) — PROT_NONE changed native recovery without removing the mapped page's original file and method owners.
- [Copy recovery could enter the original fault method again](lessons/px1-mapping-copy-prefix-refault.md) — Discarding a surviving translation added later original-method entries despite unchanged final copy bytes and counts.
- [One copy could enter two separately sleeping callbacks](lessons/px1-mapping-copy-double-fault.md) — A second original fault retained its own file pin after its VMA vanished, while the copy still lost source access and preserved earlier effects.
- [TRIED permits another wait and another mapping owner](lessons/px1-mapping-copy-third-fault.md) — A replacement fault legally slept with TRIED set while a later retry followed the current mapping owner.
- [Putting the final file pin did not finish its release method](lessons/final-fput-release-pending.md) — User-task fput left an original owner's release pending after its explicit pins and fault callbacks had ended.
- [Final release can create work that outlives that release](lessons/px1-deferred-release-work.md) — Release-created work retained a reference after the release finished and its callback address survived draining.
- [A producer's queue flush does not join work it creates elsewhere](lessons/px1-release-work-descendant.md) — Joining a parent work item or its queue left a separately queued child pending or sleeping.
- [Removing a notifier link is not callback quiescence](lessons/px1-notifier-sleeping-unregister.md) — An unlinked SRCU callback could still update state until unregister joined it.
- [Robust notifier compensation does not imply complete rollback](lessons/px1-notifier-robust-rollback.md) — The failing callback and failed compensators retained state even while the outer API reported the original forward error.
- [Successful undo callbacks can leave dependent state altered](lessons/px1-notifier-dependent-inverses.md) — Forward-order compensation left a residual for dependent native effects despite successful exact inverses, while reverse-order fixture controls restored state.
- [Owner rollback does not revoke an escaped owning reference](lessons/px1-rollback-published-reference.md) — A reader retained and wrote the abandoned replacement after owner restoration, an RCU grace period and staging-reference release.
- [Copyback can lose updates, and a repaired count can retain old observations](lessons/px1-rollback-counter-copyback.md) — Atomic delta merging restored a final counter total in the fixture while returned observations still differed from a single-object replay.
- [A successful completion wait consumes its token](lessons/px1-completion-token-second-wait.md) — A second wait timed out after an earlier successful wait had consumed the caller's one-shot completion.
- [A second fault retry can use a new mapping while its callback keeps the old owner](lessons/px1-mapping-copy-second-rebind.md) — Native retry completed a mixed-owner prefix after two sleeps while each entered callback retained its original file.
- [Native retry keeps a byte address rather than a conceptual field](lessons/retry-byte-address-versus-field-migration.md) — Different-layout replacement mappings changed the bytes read at the saved address without adjusting it to the old field's new offset.
- [Receive shutdown reports readability without a queued datagram](lessons/receive-shutdown-readiness-with-empty-queue.md) — Shutdown readiness survived queue consumption while actual nonblocking receive returned EAGAIN.
- [A truncated MSG_PEEK does not discard the queued file suffix](lessons/px1-scm-rights-partial-peek.md) — Partial peek installation destroyed only the copied list, leaving both original queued owners for a later receive.
- [Read shutdown does not release queued file owners](lessons/px1-scm-rights-read-shutdown.md) — Receive shutdown retained existing datagrams and their file references until consumption or final socket release.
- [Closing a socket descriptor does not destroy an aliased receive queue](lessons/px1-scm-rights-socket-alias.md) — Another descriptor kept the same socket file and its queued reader owners alive after the first close.
- [SCM_RIGHTS descriptor exhaustion retains the installed prefix](lessons/px1-scm-rights-partial-install.md) — Ancillary truncation released uninstalled queued references without undoing descriptors already published.
- [Peeking at a queued file can create owners without consuming the message](lessons/px1-scm-rights-peek-owners.md) — Non-consuming receives installed independent file owners that outlived later queue removal.

- [A socket queue can retain a file with no installed descriptor or active call](lessons/px1-scm-rights-queued-file.md) — Queued ancillary references preserved an open file description after its last installed descriptor closed.

- [Exec ends a sibling call without replacing a surviving file's operations](lessons/px1-pipe-reader-exec.md) — Successful exec removed an entered sibling while unflagged files retained their original layout and methods.
- [A failed exec attempt is not a call or file lifetime boundary](lessons/px1-pipe-reader-exec-failure.md) — A failed exec attempt did not establish the successful-exec cleanup or descriptor-release boundary.

- [A numeric descriptor can name a different object after syscall restart](lessons/px1-pipe-restart-fd-rebind.md) — A signal handler's fd replacement changed the fresh lookup made by automatic syscall restart.
- [Process death does not release a file retained by another process](lessons/px1-pipe-reader-exit.md) — A dying task cleaned its wait while another process's file alias delayed release and object retirement.

- [The CPU handoff replaced its real failure status with -1](lessons/cpu-failure-status-collapsed.md) — The assembly bridge must retain the executor's signed returned status.
- [Rollback did not retain which package admission stage failed](lessons/rollback-lost-admission-stage.md) — Candidate cleanup and errno preservation did not identify the failed check.
- [Replacing a descriptor does not redirect the operation already using its file](lessons/px1-pipe-inflight-fd-rebind.md) — An entered sleeping read retains its old file while descriptor replacement affects later lookups.

- [A launch that lacked executable code was already marked started](lessons/failed-launch-marked-started.md) — A rejecting availability check followed launch-state and diagnostic mutations.
- [The pathname worker was mistaken for the submitting task](lessons/async-worker-versus-submitting-task.md) — A pathname operation executed by an asynchronous worker need not run in the task that submitted the application work.
- [A task lifetime was treated as an application request boundary](lessons/task-epoch-versus-request-boundary.md) — Pinning a pathname generation to a Linux task does not identify where an application request starts and ends.
- [Timer shutdown does not drain its workqueue](lessons/px1-timer-shutdown-leaves-work.md) — Closing future timer arms left queued or sleeping old work to be joined separately.
- [A pending delayed item was absent from the queue flush](lessons/px1-delayed-work-timer-stage.md) — The timer stage retained callback and queue references before workqueue submission.
- [A false disable still acquired a hold](lessons/px1-delayed-work-disable-depth.md) — Pending-state Booleans did not replace balanced nested disable holds or separate producer retirement.
- [A false delay modification could schedule or suppress work](lessons/px1-mod-delayed-work-return-contract.md) — Prior-pending return values differed from actual enqueue effects on idle and disabled items.
- [A sleeping work body could also have a pending successor](lessons/px1-running-work-pending-successor.md) — Active execution and coalesced future work retained separate old-code holders under Linux's conditional non-reentrance contract.

- [Disarming a timer left its running callback able to rearm](lessons/px1-timer-rearm-after-disarm.md) — Draining or serializing the active producer closed a rearm interval that a stop flag alone left open.
- [Kernel timer deletion drained a callback but left rearm valid](lessons/px1-kernel-timer-drain-and-shutdown.md) — Current callback draining and future arm suppression required distinct Linux API semantics.

- [Deleting a POSIX timer did not drain its running callback](lessons/px1-posix-timer-running-callback.md) — A stopped one-shot registration left its entered callback using captured old state while a replacement completed.
- [One timer registration left three active callbacks](lessons/px1-periodic-callback-multiplicity.md) — Periodic overlap required observing every entered invocation rather than one registration or the first completion.
- [The publication model excluded new operations after rollback](lessons/model-excluded-post-rollback-acquisition.md) — A model cannot establish post-rollback service if its transition guards prohibit acquiring a new operation after rollback.
- [One action vocabulary did not guarantee lookup/readdir agreement](lessons/shared-actions-without-lookup-readdir-coherence.md) — A kernel can offer the same policy actions at lookup and directory iteration while a policy applies inconsistent rules at those two sites.
- [A bounded owner-death walk made list order observable](lessons/px1-robust-futex-bounded-order.md) — Swapping boundary nodes preserved words and membership but changed cleanup and wake identities at Linux's traversal limit.
- [Timer removal left readiness until obsolete notification dequeue](lessons/px1-posix-timer-pending-invalidation.md) — Deletion invalidated old timer events while pending readiness persisted until dequeue, with unrelated notifications retained.
- [A cached FUSE open could finish after withdrawal acknowledgement](lessons/cached-open-revocation-linearization.md) — Mutex ordering covered reply submission before withdrawal publication; actual syscall completion and old descriptors have separate scope.
- [Deleting a selection rule exposed the ordinary lower file](lessons/removed-selection-rule-exposed-lower-file.md) — Missing and zero-valued rules had different namespace effects; lookup withdrawal passed, readdir and old-object revocation have separate scope.
- [A list-wide robust offset could not describe two lock layouts](lessons/px1-robust-futex-mixed-offsets.md) — One head offset stranded a mixed-layout lock or changed an unrelated owner-matching field.
- [A bad earlier robust node suppressed later cleanup](lessons/px1-robust-futex-traversal-fault.md) — Inaccessible or unwritable preceding nodes prevented cleanup of an accessible later lock and its pending root.
- [Selecting a generation root pinned old directory descriptors](lessons/generation-root-selection-pinned-directory-descriptor.md) — Replacing a logical root with an entire generation directory changes what later openat calls through an old directory descriptor see.
- [Moving a futex wait did not move its owner-death registration](lessons/px1-robust-futex-exit-registration.md) — Copied words and requeued waiters left the robust owner's exit cleanup tied to the original address.
- [A pending robust operation was another root into old storage](lessons/px1-robust-futex-pending-state.md) — Linked-node rebinding left a separate pending-operation pointer naming old storage and cleanup state.
- [Reversing a futex requeue count did not restore waiter identities](lessons/px1-futex-requeue-not-inverse.md) — A reverse queue operation could move an unrelated resident while restoring the original queue counts.
- [A recursion guard protected storage by skipping nested work](lessons/recursion-guard-skipped-work.md) — Zero value errors coexisted with 2,159 skipped nested timer calls, leaving required OS work unestablished.
- [Selected children worked while their directory root failed](lessons/selected-directory-final-operation-gap.md) — Implementing intermediate path selection leaves final-component operations as a separate VFS obligation.
- [Automatic futex restart re-read an unmapped or reused word](lessons/px1-futex-restart-mapping-state.md) — A retained queued key did not preserve restart behavior after its original mapping changed.
- [Unmapping a private futex word did not remove its queued waiter](lessons/px1-futex-unmap-registration.md) — An old address-keyed registration survived unmap and consumed a replacement object's first wake.
- [Stack barrier storage survived actual hard-interrupt re-entry](lessons/stack-barrier-nested-entry.md) — Per-call storage preserved tested nested state while an aliased shared-word control exposed corruption.
- [Reusing an address let an old waker reach a new object's waiter](lessons/px1-futex-address-reuse.md) — An empty retired wait queue did not drain an actor holding the same private futex address.
- [Futex restart retained the deadline but returned to the old address](lessons/px1-futex-restart-address-deadline.md) — Kernel restart used saved original arguments after the queued registration had moved.
- [Retrying a full futex timeout extended the original wait](lessons/futex-relative-timeout-replay.md) — A fresh relative duration discarded time already spent in the outstanding wait.
- [SA_RESTART did not restart this handled futex interruption](lessons/futex-handled-signal-restart.md) — Transparent retry would change a measured EINTR outcome even with the right address and deadline.
- [Copying a futex word left its waiter on the old key](lessons/futex-word-copy-registration.md) — Equal replacement values did not move a sleeping task’s private address-keyed wait registration.
- [Closing descriptors did not reclaim BPF objects immediately](lessons/deferred-bpf-object-destruction.md) — ID polling followed release of known references; its attempt budget bounded neither call drain nor general reclamation time.
- [File-byte continuity did not establish complete file semantics](lessons/file-byte-contract-metadata.md) — Preserving append bytes and file identity does not preserve every Linux file effect.
- [Read calls advanced the call sequence without changing file state](lessons/call-sequence-state-frontier.md) — Total call order and state mutation differ; August conversion preflight repeated the wrong-frontier comparison.
- [Reader failure after writer commit could invite a duplicate append](lessons/committed-writer-reader-recovery.md) — Acknowledged writer effects survived reader failure; corrupt repair changed hidden reader bytes while the route remained closed.
- [Separate route updates exposed a mixed provider graph](lessons/graph-publication-atomicity.md) — Complete candidates need coherent publication; real FDs with a test-process epoch did not prove kernel switching or draining.
- [Failed quiesce left a partially acquired gate closed](lessons/failed-quiesce-partial-gates.md) — Cleanup had to account for acquisitions made before a callback failed.
- [Stateless replacement required dummy state-migration hooks](lessons/stateless-replacement-migration-hooks.md) — Code-only publication can omit migration state while preserving call, effect and retirement obligations.
- [Cleaning a partially admitted package did not make its program grant reusable](lessons/partial-admission-one-shot-retry.md) — Partial cleanup and one-shot program reuse are separate lifetime questions.
- [Resume failed after publication had committed](lessons/publication-success-resume-failure.md) — Report the reopening error while preserving the actual new epoch and live resources.
- [Matching roles did not identify the publisher owning live FDs](lessons/role-identity-not-publisher-ownership.md) — A role number or equal program bytes identifies what can be called, not who holds the live resources.
- [Enabling interrupts exposed inherited timer state](lessons/inherited-interrupt-handoff.md) — Historical CPU0 first-launch/IRQ ordering repaired and source-checked; actual pending IRQ closure and Linux handoff remain open.
- [Cold CPU entry was invoked on CPUs already online](lessons/cold-entry-on-online-cpu.md) — Probe arguments/counts repaired; online-CPU cold replay removed, but publication progress did not run BusyBox; source-faithful compiled bootstrap remains open.
- [Moving JIT bytes missed the tail-call dependencies](lessons/jit-tailcall-dependency-closure.md) — Undescribed direct/dynamic tail-call emissions were refused; retained PASS also contained cleanup warnings, and zero-exit SKIP was a separate branch.
- [Donor publication did not establish a zero-C kernel](lessons/zero-c-donor-handoff.md) — Custom nolibc continuation and earlier rollback were separate runs; publication did not establish BusyBox or a complete compiled kernel.
- [Native imports made compilation appear closure-complete](lessons/native-imports.md) — Registered native callees and D_L accounting measured a transitional route rather than an eBPF kernel.
- [Linker addresses were mistaken for allocated storage](lessons/linker-address-versus-storage.md) — Scalar address binding cleared resolution without granting memory authority.
- [Resolved component call contracts](lessons/component-call-contract-loss.md) — Preserve target identity and checked boundaries through later dispatch, binding and linkage repair.
- [Private membership was mistaken for an exported implementation](lessons/component-export-ownership.md) — A private body copy created a false competing callable provider.
- [A callback declaration was counted as a local provider body](lessons/declaration-only-callback-provider.md) — A declaration in an ops slot is an import; only a real definition supplies a local member body.
- [Component extraction lost required private source bodies](lessons/retained-local-closure.md) — Existing-call walks and explicit root lists omitted discarded-call dependencies and retained helper callees.
- [A dead declaration still created a native data BTF relocation](lessons/unused-native-extern-metadata.md) — A metadata-only dependency must be distinguished from a reachable source access.
- [A closed provider slice replaced a full source translation unit](lessons/provider-slice-versus-full-unit.md) — One helper’s slice hid six sibling callbacks needed by another component.
- [Retained helpers collided across entry caches](lessons/retained-body-coalescing.md) — Equivalent source bodies needed destination-space comparison while changed callback metadata still refused.
- [Export checks missed a stale compiled caller’s import ABI](lessons/actual-import-contracts.md) — Actual caller BTF disagreed with the matching manifest and exporter.
- [Generated accessors exhausted the stock kfunc registration table](lessons/generated-kfunc-registration-capacity.md) — Exact type/slot sharing reduced a retired native interface’s registrations without weakening the checker.
- [The manifest graph was mistaken for the compiled collection’s calls](lessons/compiled-import-graph.md) — Absent imports and local definitions invented dependencies while a real refused import escaped standalone checks.
- [An indirect target was absent from the import decision table](lessons/indirect-import-authority-omission.md) — Record an indirect declaration’s actual import decision even when no source fallback body is available.
- [Native entries and argument slots solved the wrong ABI](lessons/native-caller-bridges.md) — Native marshalling machinery did not establish compiled component callers.
- [Publication selected the root instead of the implementation](lessons/program-root-versus-typed-export.md) — Successful load and interface checks did not prove the runtime called its typed export.
- [Tracing and ops-table hooks were not a general replacement runtime](lessons/substitution-hooks.md) — ftrace, fentry, freplace and struct_ops had distinct context and lifetime limits.
- [jit_subprogs did not link separately verified programs into one kernel image](lessons/jit-subprograms-versus-whole-image-linking.md) — Within-load JIT relocation is not a generic cross-load component linker.
- [One shared ELF helper became one copy per loaded entry](lessons/elf-helper-versus-loaded-entry-copies.md) — One ELF definition did not prevent per-entry loaded copies; the measured export alternative added stubs, a program and binding costs.
- [Redirecting methods did not transfer a live object](lessons/live-object-ownership.md) — Bounded live-file results and hook demos needed honest ownership limits.
- [A byte-count route omitted the regular file’s position and append state](lessons/file-route-missing-position-state.md) — A matching operation prototype cannot replace the source position, append and inode-state protocol.
- [Absent file-operation bindings changed poll readiness and skipped release](lessons/missing-binding-lifecycle.md) — Read/write coverage cannot substitute for poll and final release.
- [Per-call staging changed shared-object semantics](lessons/copy-in-staging.md) — Copy-in and delayed writeback obscured aliasing, partial effects and concurrent visibility.
- [Component grouping could not define safety authority](lessons/function-type-safety-units.md) — Functions and types replaced components as the safety and layout units.
- [A finite model was not a compiled switching proof](lessons/switching-proof-scope.md) — Abstract validators/tokens and reachability witnesses did not establish actual parsing, caller completion, drain liveness or restart service.
- [Copying matching fields did not preserve their state meaning](lessons/state-layout-versus-meaning.md) — Equal-layout counter reversal passed copying and loading but failed the FIFO invariant.
- [A source update did not establish live layout migration](lessons/source-revision-versus-layout-migration.md) — A proposed union update did not establish moved offsets or supported migration; the queue-split candidate needed live waiter reconstruction.
- [A migration probe read only the field written after migration](lessons/migration-probe-omitted-copied-state.md) — A newly written candidate field and native abort retention did not observe retained state in the migrated candidate.
- [A migration parser silently omitted the object's pointer member](lessons/migration-parser-omitted-members.md) — Recognizing some fields cannot establish a complete migration layout; unsupported members must remain visible.
- [Rollback from a stale snapshot lost completed work](lessons/switching-rollback-state.md) — Abort must preserve post-drain state and new arrivals.
- [Clearing drain state suppressed the final reader’s wakeup](lessons/gate-abort-final-wakeup.md) — An aborted drain retained a sleeping waiter after its admission flag cleared.
- [Unregistering callbacks did not retire every code reference](lessons/effect-ledger-retirement.md) — Unused predecessor bindings still pinned program/map resources; acquisition counts, effect ownership and actual retirement are distinct.
- [Opaque pointers hid incompatible source layouts](lessons/stale-pointee-layouts.md) — Equal entry ABIs and equal record sizes did not make linked callers compatible.
- [Separate LLVM identities falsely rejected equivalent unit types](lessons/llvm-unit-type-identity.md) — Structural ABI and constant mapping distinguished equivalence from compiler object identity.
- [A signature was judged by unrelated same-tag BTF records](lessons/signature-btf-records.md) — Follow actual signature type IDs instead of aggregating every record with its tag.
- [Equal storage layouts concealed different pointer tags](lessons/btf-pointer-tag-versions.md) — Dropped user/RCU tags collided in type versions and migration contracts.
- [A misplaced pointer-tag attribute made the recovery fixture test no tag](lessons/btf-type-tag-fixture-placement.md) — Verify that the native fixture actually emitted the tag being tested.
- [A registration marker was mistaken for a pointer contract](lessons/registration-tags-versus-pointer-contracts.md) — BTF completion needed precise annotation handling after dispatch reconstruction.
- [A typed export lost its native pointer kind at the original global body](lessons/source-global-pointer-contract-loss.md) — Retain the actual pointer contract at each independently checked original global, not only its wrapper.
- [BTF type zero was classified as an unsupported return before checking effects](lessons/btf-void-return-classification.md) — A valid void result still requires actual argument and effect analysis.
- [An exclusive component lease prevented shared arena methods](lessons/arena-map-lease-sharing.md) — Ordinary arena sharing worked while a project lease rejected the second method.
- [Path selection was not implementation ownership](lessons/namei-ownership-boundary.md) — The original VFS hook solved a narrower problem than replaceable OS components.
- [Registered paths needed explicit reachability and revocation semantics](lessons/registered-path-reachability-and-revocation.md) — Physical-parent denial and unlink did not revoke a registry-held object; inode permission and explicit clear remained separate.
- [Failed batch registration retained its successful prefix](lessons/batch-registration-retained-successful-prefix.md) — A failed later write left earlier objects registered; dedicated-registry cleanup and reuse were observed separately.
- [Executing pre-admitted code has fewer dependencies than loading new code](lessons/bootstrap-code-and-loader-dependencies.md) — executing already-admitted self-contained code and loading a new component have different prerequisite closures.
- [Verifier timing creates an early-bootstrap clock dependency](lessons/bootstrap-verifier-clock-dependency.md) — The loader faulted before analysis until timekeeping initialized, independently of the tiny program's helper-free body.
- [BTF layout information does not supply live-object ownership](lessons/px1-btf-migration-quiescence.md) — offsets and widths describe a transform but supply neither stable source memory nor a complete live-object registry.
- [Stop callback producers before draining their consumers](lessons/px1-effect-removal-order.md) — The timer was still a producer after work cancellation, so it could queue a fresh callback.
- [Closing entries excludes new readers but does not drain existing sleepers](lessons/px1-entry-gate-existing-sleepers.md) — Closing admission cannot finish an already admitted sleeping call.
- [Entry replay duplicates effects of a sleeping pipe write](lessons/px1-entry-restart-partial-effects.md) — The sleeping write had already published part of its source effect before interruption.
- [Retaining field values does not retain pointers into relocated objects](lessons/px1-migration-interior-pointers.md) — Scalar field copying left aliases referring to the old allocation.
- [Partial migrations require unpublished storage or undo](lessons/px1-migration-rollback-storage.md) — The in-place negative control made partial writes visible before a failed migration could commit.
- [Object operation rebinding transfers code ownership as well as dispatch](lessons/px1-object-ops-reference.md) — Replacing the operations table transferred the code reference without acquiring its owning module reference.
- [Publishing a binding is not retiring the old version](lessons/px1-rcu-publication-retirement.md) — publishing a new pointer and waiting until no old reader can execute are different events.
- [RCU protection does not make repeated binding loads one version](lessons/px1-callback-entry-snapshot.md) — RCU protected both versions while repeated loads still selected a mixed callback.
- [Callback rebinding changed which execution cancellation could find](lessons/px1-work-callback-identity.md) — Changing the callback while an old body ran permitted overlap and made item cancellation miss that execution.
- [An unchanged work callback can overlap after its queue changes](lessons/px1-workqueue-identity.md) — Moving work between distinct pools hid old execution even with a stable callback identity.
- [A synchronous item join can leave an older queue's execution alive](lessons/px1-workqueue-join-scope.md) — Item cancellation joined a held destination execution while the older source-pool body remained alive.
- [A sleeping inherited reader retains its object, operations and writer lifetime](lessons/px1-sleeping-pipe-views.md) — Changing a creation selector left inherited readers bound to old object layouts and wait queues until endpoint lifetimes ended.
- [Signal restart re-enters a method; it does not preserve the abandoned wait frame](lessons/px1-pipe-signal-restart.md) — Native interrupted waits unwound before retry while inherited descriptors retained their original object operations.
- [A timer-dependent release helper delayed an in-flight timer test](lessons/px1-timer-release-progress.md) — A switching test’s release mechanism depended on another timer wakeup.
- [JIT return thunks belong to the emitted dependency closure](lessons/jit-return-thunk-closure.md) — Mitigation-selected return code introduced dependencies absent from the source BPF graph.
- [Queued callbacks retain code and captured state layout](lessons/px1-queued-callback-state.md) — An RCU grace period completed while queued jobs still held old code and old-layout payloads.
- [Placed JIT instructions also needed matching fault fixups](lessons/jit-fault-fixup-placement.md) — Resolved map immediates, moved exception entries and the successor’s consulted recovery state were separate obligations; cross-load byte equivalence remained structural.
- [An invalidation reply did not establish pathname withdrawal](lessons/fuse-invalidation-visible-state.md) — Targeted FUSE notification errors coexisted with a still-visible stale cached entry.
- [A workqueue flush did not finish a self-rearming chain](lessons/px1-work-flush-generations.md) — A later work generation survived the flush that drained the preceding generation.
- [Rollback preserved state but lost a suppressed work invocation](lessons/px1-rollback-pending-work.md) — Enabling the drained old item did not recreate its rejected tail enqueue.
- [A work enqueue result did not account for source requests](lessons/px1-work-enqueue-not-request.md) — False scheduling returns covered both pending and disabled work while distinct requests still needed retention.
- [Equal BTF layouts did not establish a native call convention](lessons/btf-layout-versus-call-alignment.md) — Over-alignment changed register, hidden-return and stack placement without changing printed BTF layout.
- [Discarded bitfield widths made a valid aggregate appear overlapping](lessons/btf-bitfield-spans-versus-storage-width.md) — Member occupancy and integer storage are different ABI facts.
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
- [Rebinding a one-shot watch changed its delivered state](lessons/px1-epoll-oneshot-rearm.md) — Original registration arguments rearmed unread progress that an untouched delivered watch kept quiet.
- [Copying a disabled epoll mask added active hangup interest](lessons/epoll-implicit-error-interest.md) — ADD and MOD inserted error/hangup bits absent from the inspected disabled registration.
- [Placed code and fault lookup records outlived their retirement check](lessons/jit-placement-concurrent-lifetime.md) — Separate copy symbols and two reader-class waits repaired three oopses hidden by a passing sleepable probe; worker results were not checked.
- [Refused JIT placement freed an unfinalized allocation incorrectly](lessons/jit-placement-unfinalized-cleanup.md) — Expected errno/PASS concealed two bad-free warnings; partial allocation cleanup did not follow the JIT header/ownership contract.


- [A timer alias kept its old epoll watch alive after replacement](lessons/px1-epoll-alias-watch-lifetime.md) — Retained aliases kept an old registration active after its descriptor number named a replacement file.




- [Moving a futex queue did not move the sleeping call's pointer](lessons/px1-futex-key-saved-pointer.md) — Requeue fixed the waking key while resumed code still read its original predicate address.

- [A futex registration carries its own wake mask](lessons/px1-futex-wake-bitset-state.md) — Recreating waits with a default mask changed selective wakes even while words and absolute deadlines were retained.




## Measurement

- [Unmapped user pages were counted as physically reclaimed](lessons/unmapped-user-pages-versus-physical-reclamation.md) — August retirement counted poisoning and failed old-address probes; it did not measure final physical-page release.
- [Shared range checking changed the provider oracle’s diagnostic](lessons/shared-verifier-check-renamed-provider-diagnostic.md) — The provider negative fixture checked both errno and rejection text; the shared range check emitted the other program mode’s label.
- [Counting GEP instructions missed inbounds constant expressions](lessons/px2-inbounds-count-omitted-constant-expressions.md) — A correct assigned-instruction count was wrongly extended to absence of constant operands and debug uses.

- [A saved-load audit queried an admission field the report did not contain](lessons/wk-audit-used-nonexistent-admission-field.md) — Correct readback compared actual named-body verdict fields without repeating or redefining the saved KVM load.

- [Native JIT bytes depended on their final addresses](lessons/jit-image-bytes-depend-on-final-address.md) — Final-address displacements explain cross-boot native hashes; no failed equality gate is invented; complete compiled loading remains open.
- [Advancing command pointers saved text and verification work but kept spills](lessons/px2-paired-command-pointer-keeps-spills.md) — Explicit progress reduced processed work and BPF text while frames, spills and larger native text remained.
- [An unmasked wide ordinal became an advancing pointer with a different bias](lessons/px2-unmasked-ordinal-becomes-biased-pointer.md) — Indexed source became biased pointer progress with distinct initialization, text and stock-verifier work.
- [Narrowing an unmasked ordinal retained command-address construction](lessons/px2-narrow-unmasked-ordinal-keeps-address-construction.md) — Narrow scalar progress increased BPF text and processed work while reducing native text and state counts.
- [The init oracle ran a script instead of the declared init program](lessons/init-oracle-ran-a-different-command.md) — Direct script execution repaired the host fixture; PID-1 boot and console dependencies remain separate.
- [UART output did not establish the workload's exit result](lessons/uart-output-versus-process-exit.md) — Task-state decode controls were host diagnostics; signal termination could still look like status zero (source inference).
- [A derived command ordinal became advancing pointer progress](lessons/px2-derived-ordinal-restores-pointer-progress.md) — Different source arithmetic converged to the same generated address progress and measured stock work.
- [The model's write-return state differed from the guest](lessons/model-write-return-versus-guest-acknowledgement.md) — Replica synchronization and syscall acknowledgement differed; the abstract append/read history omitted return events.
- [End-of-test summaries were mistaken for execution order](lessons/end-of-test-summary-versus-event-timeline.md) — Final printed order and a reused successful reply did not describe earlier conversion events.
- [A return value did not identify the relocated callee](lessons/return-value-versus-relocated-call-target.md) — Identical old and moved bodies could produce the same scalar; the target-selection oracle limit is inferred.
- [A provider name lookup missed a packed function alias](lessons/provider-symbol-versus-packed-alias.md) — A representative symbol search falsely denied reachability; alias ownership and source-relation availability were separate.
- [Printed verifier visits were treated as total proof work](lessons/verifier-trace-count-versus-total-work.md) — Trace visits, static body sizes, processed work and loop trips were distinct measurements; neither static coverage nor corrected coordinates proved the stronger claims.
- [Repeating a shuffled trace during warmup changed measured costs](lessons/px2-shuffled-caller-warmup.md) — Identical timed records had different placement costs after replayed versus other warmup permutations.
- [A native dispatch option changed both code shape and warmup sensitivity](lessons/px2-native-dispatch-shape-warmup.md) — Common callee bodies retained different measured history effects when native entries used jump tables or branch trees.
- [Uniform target counts did not price a skewed native dispatch workload](lessons/px2-native-dispatch-target-skew.md) — Changed target frequencies altered relative dispatch costs with the same native entries, callees and work counts.
- [Different branch directions did not establish a relative dispatch penalty](lessons/px2-native-dispatch-hot-position.md) — A matched dominant-target swap changed compiled branch paths without establishing a consistent relative timing change.
- [A numeric-switch probability hint disappeared before native code generation](lessons/px2-native-dispatch-probability-loss.md) — Identical unlinked code and discarded profile metadata prevent timing-site differences from establishing a hint benefit.
- [Boolean probability metadata survived and shortened one native target path](lessons/px2-native-boolean-dispatch-hint.md) — Retained weights changed native paths and text while workload-dependent timings still supplied no universal shortcut benefit.
- [Boolean dispatch weights changed stock proof work at equal instruction count](lessons/px2-bpf-boolean-dispatch-proof-work.md) — A retained hint changed verifier exploration and JIT branch encoding without establishing a runtime or whole-image admission gain.
- [Smaller BPF dispatch favored the hinted target only in a short warmed control](lessons/px2-bpf-dispatch-hint-target-mismatch.md) — Warmed timing changed with the dominant target despite smaller proof and JIT counts, leaving a general dispatch policy unestablished.
- [Absolute warmup cost did not establish a relative dispatch-hint change](lessons/px2-dispatch-warmup-absolute-versus-relative.md) — Fixed-code warmup costs changed while paired hint-cost changes crossed zero, so absolute costs could not establish relative dispatch benefit.
- [A runtime bound reversed a dispatch hint's verifier-work saving](lessons/px2-runtime-bound-reversed-dispatch-proof-work.md) — A bounded runtime length changed stock exploration enough to reverse the hint's prior saving despite equal JIT widths.
- [An extra loop bound reduced processed work while increasing state counts](lessons/px2-loop-exit-proof-work-versus-states.md) — An explicit early exit enlarged code and retained states while reducing unhinted processed work in the bounded fixture.
- [Odd first visits saved stack while increasing verification work](lessons/px2-odd-first-visit-saves-stack-increases-work.md) — Moving the odd visit reduced text and spills while increasing processed instructions in all three bounded comparisons.
- [Widening the paired-loop command ordinal kept its frame and state totals](lessons/px2-wide-paired-ordinal-keeps-frame-and-states.md) — Wider arithmetic saved six processed instructions but kept spills and increased JIT and native text.
- [The exit predicate changed LLVM's loop simplification](lessons/px2-loop-equality-removes-constant-bound.md) — Equality removed the fixture's extra constant-bound comparison without implying a generic Linux rewrite or runtime gain.
- [An empty length preserved the compact equality loop and its entry check](lessons/px2-empty-loop-exit-code-shapes.md) — Both fixture forms guarded the empty case while source, ELF, loaded-bytecode and JIT shapes remained distinct measurements.
- [An explicit zero precheck shrank only the inequality loop](lessons/px2-explicit-zero-loop-precheck.md) — The fixture precheck narrowed the code and proof-work gap while equality and inequality retained different induction variables.
- [A captured loop bound compiled to the prechecked inequality exit](lessons/px2-captured-bound-matches-inequality.md) — Different optimized IR converged to identical unlinked bytes for two fixture forms while equality retained its countdown shape.
- [A positive runtime stride admitted without selecting constant-stride loops](lessons/px2-runtime-stride-versus-specialized-loops.md) — Specializing a bounded positive stride duplicated dispatch and increased retained states despite reducing processed work.
- [A visit counter admitted zero-stride traversal; index forms changed proof work](lessons/px2-zero-stride-counted-traversal.md) — A source visit count preserved termination independently of cursor progress while smaller JIT text and fewer spills cost more proof work.
- [Counted backward movement admitted; fewer processed instructions meant more states](lessons/px2-bidirectional-counted-cursor.md) — Independent visit counts admitted backward traversal while ordinal indexing changed proof costs and equal sums hid ordered observations.
- [A counted circular walk exhausted verification work with a per-visit branch](lessons/px2-changing-direction-hits-verifier-budget.md) — A count bounded to 255 still exhausted stock proof work in the branch fixture while source-equivalent arithmetic admitted.
- [A single count-mask byte changed stock verification work by orders of magnitude](lessons/px2-branch-walk-count-range-budget.md) — Identical static instruction layout admitted smaller source ranges and exhausted stock work for wider ranges.
- [A guard narrowed a temporary while the loop retained a broad count](lessons/px2-guarded-count-range-lost-before-loop.md) — The emitted guard checked a different value from the loop count, so all six bounded-source fixtures exhausted stock work.
- [A wide count preserved the guard relation but left a stock work limit](lessons/px2-wide-count-keeps-guard-correspondence.md) — Two source-equivalent branching walks admitted after the capture-width change, while the next bound still exhausted verification work.
- [Equivalent wide guard forms compiled identically](lessons/px2-wide-guard-source-forms-merge.md) — Optimization produced identical instruction and relocation bytes, leaving every paired stock-work counter unchanged.
- [Countdown saved verification work without changing admission](lessons/px2-countdown-walk-verification-work.md) — Two completed walks used less stock work at equal code size, but both forms still exhausted the next bound.
- [Dividing by different batch lengths retained a common baseline](lessons/per-record-baseline-length-comparisons.md) — Absolute adjusted per-record length comparisons retained a baseline term that canceled in the separately paired hint-cost question.
- [Equal caller counts did not determine the cost of sharing](lessons/px2-caller-order-sharing.md) — Complete-record order changed observed timing on the same loaded code without establishing a consistent change in sharing cost.
- [Smaller eight-caller text left mixed-input timing inconclusive](lessons/px2-eight-caller-sharing-cycles.md) — Shared helpers saved loaded text while mixed-input paired cycle distributions supplied no consistent execution gain.
- [Holding group width equal changed the apparent sharing threshold](lessons/px2-eight-step-sharing-break-even.md) — A matched-width comparison separated helper-sharing cost from the text savings of narrower groups.
- [Group width changed repeated caller text and verifier state counts](lessons/px2-group-width-reuse.md) — Shorter shared bodies and caller tails reduced text without determining explored states or runtime speed.

- [Smaller shared loop groups saved text without a consistent BPF timing gain](lessons/px2-loop-shared-group-width.md) — Eight-step groups reduced measured JIT text while mixed-input BPF timing spanned zero and native timings worsened.

- [Multiple distinct callers amortized a shared effectful body's text](lessons/px2-loop-shared-body-reuse.md) — Whole-program helper costs lost text for one tested caller and saved it for multiple distinct callers without timing or kernel-wide credit.
- [One common ELF helper did not share JIT text across loaded entries](lessons/px2-entry-helper-text-sharing.md) — A helper shared in the object was still compiled into each separately loaded entry's JIT closure.

- [Repeated early diagnostics left later small archive members unreported](lessons/extract-cap-hides-later-members.md) — A capped extract omitted later summaries until retained-member rereading recovered them without hiding earlier failures.

- [Sharing effectful groups helped cycles only where groups executed](lessons/px2-loop-volatile-cycles.md) — Whole-group timing improved while remainder calls retained overhead and source call counts did not explain every timing difference.
- [Inline remainders improved BPF timing and text versus separate helpers](lessons/px2-loop-volatile-inline-remainders.md) — Inlining remainder steps reduced measured BPF call costs but still used more text than fully inline code and showed no consistent native mixed-input gain.

- [A result parser read the failed attempt after the successful load](lessons/postprocessing-wrong-saved-attempt.md) — Selecting an earlier saturated-log archive misreported completed observations until postprocessing used the actual saved attempt.
- [A failure-only audit could not describe a successful stock load](lessons/success-row-failure-only-audit.md) — Successful rows needed their own audit path instead of absent failure fields and rejection-cause normalization.

- [Sharing remainders saved measured cycles while adding text](lessons/px2-loop-volatile-remainder-cycles.md) — Smaller shared remainder bodies reduced measured call costs while growing text and slowing the no-remainder control.

- [Compressed tables inside archives missed the complete table reader](lessons/nested-compressed-table-extraction.md) — Streaming nested gzip tables through the full parser retained row and outcome accounting without on-disk expansion.
- [Public BPF call dumps used a different operand layout](lessons/px2-public-call-dump.md) — Reading a dump's subprogram ID as a relative call offset invented targets after successful KVM execution.
- [Repeated compiler diagnostics made a key-data extract larger than the raw](lessons/repeated-diagnostic-extract-growth.md) — Per-member exact-text counts retained repeated failure evidence without hundreds of megabytes of duplicate CSV rows.
- [Result metadata preceded completion of its payloads](lessons/result-manifest-before-payload-completion.md) — A parallel host readback started while derived-unit compression was still running.
- [An empty extract missed a completed host-test summary](lessons/host-test-summary-extraction.md) — Rereading retained raw recovered unittest and bounded-model summaries while preserving their host-only scope.
- [Target-named preparation logs were skipped as binary artifacts](lessons/target-named-build-log-selection.md) — Gzip payloads named for build targets contain saved commands and a real host compiler failure.
- [The public translated dump represents map loads with map IDs](lessons/px2-map-load-dump.md) — Full byte inequality at real map relocations remained explicit while nonrelocated bytes matched.
- [Historical workload reproduction and oracle limits](lessons/historical-workload-oracles.md) — External workload setup, adapters, subsets and expected-state observations summarized with their original evidence.
- [Historical evaluation harnesses and measurement limits](lessons/historical-evaluation-harnesses.md) — Old timing, accounting and reporting faults, including scalar/batch registry-state confounds, remain one summary topic.
- [Global hook enablement affected cgroups without a policy](lessons/global-hook-enable-versus-cgroup-scope.md) — A globally enabled pathname hook can impose work on tasks with no effective policy when it changes lookup mode before checking the task’s cgroup.
- [A flush Boolean did not say whether the work completed](lessons/flush-return-versus-work-completion.md) — A source-based oracle correction separated the API's waited flag from actual joined completion.

- [A call-binding report counted unknown writes but omitted their source sites](lessons/field-binding-write-site-publication.md) — Publishing existing store rows and unknown reasons made unresolved binding counts attributable without changing target decisions.

- [Inlining broke a shape assertion while preserving its safety discriminator](lessons/optimization-shape-versus-semantic-negative-control.md) — September 20 replaced the transient call regex with a forbidden-identity payload check; broader admission remains separate.
- [Register assignments were mistaken for result fields](lessons/verifier-register-traces-versus-key-data.md) — Guest key-data parsing excluded verifier register-state tokens that had been mistaken for published measurements.

- [An unroll request left an admitted bounded inspection loop](lessons/unroll-request-retained-loop.md) — Final bytecode and stock logs established the retained loop despite source unroll hints and compiler warnings.

- [A fixed update quota ignored grace-period and sanitizer cost](lessons/operation-quota-ignored-grace-period-cost.md) — A large operation quota can make a correctness experiment impractical when each update waits for an RCU grace period and the sanitizer slows execution.
- [The mechanism defined its own successful workload class](lessons/mechanism-defined-success-domain.md) — A design cannot demonstrate useful coverage by defining eligible workloads as exactly those its mechanism can express.
- [BPF-lowered IR was not a native differential oracle](lessons/bpf-specific-ir-native-retarget.md) — A failed x86 retargeting attempt left the independent oracle to the original control bitcode in a separate native guest.

- [Cached preparation omitted the source target-set reports](lessons/cached-source-binding-reports.md) — Caching the same preparation's reports and normalized settings restored current target attribution without new admission claims.
- [Raw compilation rows stopped reporting after the guest loads finished](lessons/report-enrichment-after-load.md) — Missing candidate annotations broke host publication, which was recovered from saved stock records without rerunning KVM.
- [A focused copy fixture bypassed the full pass’s earlier lowering](lessons/fixture-bypassed-production-pass-order.md) — A test of one production helper does not cover the complete compiler pass when an earlier transformation consumes the same source operation first.
- [Equal final memory values hid a missing source store](lessons/store-event-versus-final-value.md) — A valid equal-value input exposed 128 omitted volatile stores that final-word comparison alone would miss.
- [RCU entry was mistaken for an entirely RCU-mode open](lessons/rcu-entry-versus-completed-pathwalk.md) — A path operation can enter from RCU-walk, legitimize its borrowed path in place and finish without a full restart.
- [Individually valid reads admitted an impossible combined history](lessons/locally-valid-reads-without-global-history.md) — Checking each concurrent read against some overlapping publication is weaker than checking that all reads and updates fit one legal sequential history.
- [A terminal register-initialization failure became an empty diagnostic](lessons/unreadable-register-diagnostic.md) — WK recovered an omitted stock unreadable-register message without changing the rejection or source ABI.
- [Head and tail previews omitted the middle of diagnostic logs](lessons/bounded-log-previews.md) — Bounded full-log extraction preserves middle diagnostics and distinguishes source coordinates from preview coordinates.
- [Filesystem initialization could continue inside a timed condition](lessons/filesystem-lazy-initialization-in-timing.md) — Formatting a filesystem can leave inode-table or journal initialization for later execution.
- [A read/write counter omitted native seek, sync and release entries](lessons/native-entry-counter-method-coverage.md) — Instrumented zero is limited to the observed operation set; teardown and other methods remain dependencies.
- [Signed probe-load modes survived exported bytecode](lessons/signed-probe-dump-modes.md) — Signed fault-protected modes survived export while unsigned modes normalized, and actual faults still lost native status.
- [Retained likelihood weights did not change this BPF loop](lessons/px2-loop-branch-likelihood.md) — Likelihood metadata survived in IR while emitted loop bytes and measured verifier work stayed identical across hints.
- [A probe setup error could satisfy the expected syscall errno](lessons/probe-setup-error-masqueraded-as-operation-errno.md) — Child setup and operation errno were separated; later fresh KVM probes passed without proving every setup-failure path.
- [A live KCSAN gauge was counted as cumulative activity](lessons/live-gauge-versus-cumulative-engagement.md) — A resource gauge can start and end at zero despite substantial intervening activity.
- [The staged-object inventory omitted twenty TLS libraries](lessons/staged-object-inventory-omitted-loader-dependencies.md) — A loader test can pass while some of its dependency objects come from the original source tree.
- [The first-after-update sample followed an earlier state probe](lessons/first-after-acknowledgement-was-already-probed.md) — A sample labeled first after grant or revoke is not the first operation when an earlier correctness probe already accessed the updated view.
- [Exported bytecode normalizes fault-protected load modes](lessons/translated-bytecode-load-modes.md) — The public instruction dump rewrote internal probe modes, so ordinary exported loads did not settle native fault behavior.
- [The FUSE daemon was assigned slower host cores](lessons/heterogeneous-core-baseline-placement.md) — Equal CPU counts do not give equal processing capacity on a host with different core classes.
- [One read did not establish complete payload contents](lessons/single-read-versus-complete-payload.md) — A successful read may return only part of a regular or FUSE file.
- [Independent hardware-random calls need relationship checks](lessons/random-instruction-differential.md) — Separate native and compiled random words cannot serve as equal replay inputs, so the control checks defined flags and value relationships.
- [A passing random sample never exercised failure](lessons/random-failure-unobserved.md) — Zero observed failures leave the carry-clear return branch untested despite passing conditional assertions.
- [The FUSE baseline imposed an extra write-denial policy](lessons/baseline-added-write-denial.md) — A read-only test command does not make read-only and writable views feature-equivalent.
- [Repeated Bazel samples could reuse a cached action](lessons/cached-build-versus-repeated-action-execution.md) — A repeated build command need not execute its action again.
- [Read probes changed access time in a preservation oracle](lessons/read-access-time-versus-object-preservation.md) — Requiring every timestamp to remain unchanged after reading files or enumerating directories can mistake normal Linux access-time updates for mutation by the mechanism under test.
- [Publisher-private files were included in the common payload oracle](lessons/private-publication-files-versus-payload-namespace.md) — A filesystem publisher’s private generation directories and control symlinks need not appear in another mechanism’s user-visible payload view.
- [Rolling back payload bytes did not restore the original inode](lessons/rollback-payload-versus-object-identity.md) — Two mechanisms can restore identical payload bytes, modes and membership while allocating different objects.
- [A virtual PID did not identify a fresh checkpoint restart](lessons/virtual-pid-versus-restart-instance.md) — Checkpoint software can preserve the application-visible process ID across restart.
- [A directory error was mistaken for an absent entry](lessons/directory-open-error-versus-hidden-entry.md) — A failed directory read cannot establish that a policy hid a particular entry.
- [Terminal summaries reported planned counts after early failure](lessons/planned-counts-reported-as-completed-work.md) — A constant planned event count can appear in a failed terminal summary even when the runner stopped before those events.
- [A selected current directory did not retain the lookup spelling](lessons/selected-cwd-object-versus-logical-spelling.md) — A pathname lookup may select a lower directory object whose reconstructed current-directory path differs from the original logical spelling.
- [Unacknowledged signals did not establish the measurement phase](lessons/unacknowledged-measurement-phase.md) — Sending a phase-change signal is not evidence that the receiver has changed its counters before timing begins.
- [FxMark counted end-of-directory calls as completed entries](lessons/readdir-eof-counted-as-work.md) — A successful directory-read call can return no entry at EOF.
- [Most lookup cost remained before the BPF decision](lessons/negative-dispatch-cost-before-bpf.md) — Reducing program invocations does not remove the dispatch work done to decide whether a program should run.
- [Disabled hook state still enlarged ordinary lookup code](lessons/inactive-hook-inlined-stack-footprint.md) — A false static-key branch does not by itself remove the compiler’s surrounding stack allocation and control flow.
- [Per-component BPF counters changed the measured policy](lessons/bpf-measurement-counters-perturbed-policy.md) — Adding map lookups and atomic counters to prove policy engagement can materially change the fast path being measured.
- [An unattached row did not establish a never-attached control](lessons/unattached-row-versus-never-attached-control.md) — A baseline row with no program currently attached does not prove that the surrounding process or system never activated the hook.
- [A PASS policy measured the complete hook path](lessons/pass-policy-versus-static-branch-cost.md) — A policy returning PASS still pays every operation required to reach and invoke it.
- [A later assembly failure displaced the first reported blocker](lessons/first-emitted-failure-attribution.md) — Category-first parsing relabelled 349 functions and sent 238 to a different owner without rerunning compilation.
- [The summary omitted newly executed policy tests](lessons/summary-omits-executed-tests.md) — Adding tests to an execution target does not automatically update its report.
- [Candidate trace hits were named as redirected-operation coverage](lessons/candidate-trace-hits-versus-policy-engagement.md) — Counting substring matches for hand-selected names in a host trace does not measure how often an attached policy redirected the workload.
- [An old failure row predicted a gain the current baseline already had](lessons/current-baseline-before-candidate.md) — A table-view candidate targeted a function already admitted by the existing scalar-extension repair.
- [Candidate preparation made the old compiler appear repaired](lessons/candidate-preparation-changed-baseline.md) — Sharing candidate-generated argument descriptions hid the baseline's actual stack-argument failure.
- [Exported loop labels changed the native branch encodings](lessons/px2-exported-loop-branch-encoding.md) — Relocatable reporting labels retained wide native branches until local targets separated encoding from address reporting.
- [More recovery calls did not remove native timing history monotonically](lessons/px2-history-recovery-nonmonotonic.md) — Longer warmup changed short-batch paired signs rather than establishing history independence.
- [Native history effects depended on the complete batch call structure](lessons/px2-direct-history-batch-context.md) — Making the measured call direct left surrounding control flow and addresses as timing variables.
- [A corrupted entry-kind spill hid which invocation failed](lessons/entry-kind-spill-accounting.md) — Nested private-frame aliasing moved outer calls into the timer bucket and made a zero task-error counter misleading.
- [One emitted static callee still incurred proof work at each call site](lessons/px2-repeated-loop-proof-work.md) — Equal static and global code sizes concealed sharply different repeated loop-analysis work.
- [A passing matrix could omit planned cases](lessons/passing-matrix-with-missing-cases.md) — Passing emitted rows omitted required operations, including the exact September BusyBox echo milestone; host fixture repair supplies no guest success.
- [Module-wide packet counts did not describe one function's stack](lessons/module-packet-count-versus-frame.md) — Fifteen sites across nine functions did not predict reusable storage or compilation of the selected root.
- [Value-preserving barrier scratch can still cause cache-line contention](lessons/locked-barrier-scratch-false-sharing.md) — Shared and adjacent locked scratch words had much larger concurrent costs than separated words despite unchanged values.
- [Short native batches retained effects of prior target history](lessons/px2-native-call-history.md) — Fixed code and storage still had short-batch timing differences after other call targets.
- [Fixed instructions still had different scratch-access costs](lessons/px2-native-scratch-access-boundaries.md) — Unaligned boundary-crossing accesses changed native loop costs without changing code or its addresses.
- [The analyzer required states the workload never forced readers to see](lessons/scheduled-state-coverage.md) — A finite history can be complete and correct yet miss the state classes needed by its experiment.
- [A clean workload oracle coexisted with unresolved sanitizer races](lessons/sanitizer-window-versus-report-attribution.md) — Per-cell sampling and fuller reports clarified scope; unresolved strict-KCSAN races still blocked the complete matrix.
- [Concurrent lookup did not demonstrate survival of an old borrowed path](lessons/borrowed-target-overlap-oracle.md) — New lookups during clear were not old-borrow survival; held-reader ordering and fresh-object checks have bounded, instrumented scope.
- [Moving a cold frame did not reduce this verifier's proof work](lessons/px2-cold-outlining-proof-work.md) — Outlining shrank the worker frame while retaining proof states and increasing total JIT text.
- [Several policy objects did not establish a need for programmable selection](lessons/policy-count-without-algorithmic-necessity.md) — Different program files and successful branch tests do not demonstrate that a programmable mechanism is necessary when a simpler table satisfies the same workload and budget.
- [Dirty status did not preserve an experimental implementation](lessons/unrecorded-experiment-patch.md) — Dirty status and a schema commit did not retain measured consumers; September source was recovered, while its later safety claim was withdrawn.
- [A PASS fast path made real redirects slower](lessons/rcu-pass-fastpath-redirect-regression.md) — Optimizing the no-change policy path can add duplicate work to the path that actually redirects.
- [An oracle required initial values after the protocol had advanced](lessons/protocol-oracle-phase-state.md) — A valid staged or retained protocol state can be mistaken for corruption when a test assumes every auxiliary field is still zero or every local operation starts the global sequence.
- [The last fault record did not identify the first retry callback](lessons/last-fault-field-is-not-first-retry.md) — A bulk-copy fixture reused a scalar retry assertion against a last-event field that later page faults could overwrite.
- [A scalar lookup in tuple keys produced a false negative](lessons/diagnostic-set-key-shape.md) — A diagnostic can deny that a transformation affected an instruction merely because it compares the wrong key shape.
- [A runtime checksum was not an independent mutation witness](lessons/self-reported-forensic-witness.md) — Reported checksums and expected errors needed actual map-byte observations, including partially completed imports and late copyout failure.
- [A prefix of the final file could still be a stale read](lessons/final-prefix-stale-read.md) — A read can return an old but otherwise valid prefix of the eventual file.
- [Tracer arrival order did not define syscall real-time order](lessons/tracer-arrival-versus-real-time.md) — The order in which a tracer receives stopped-process events is not necessarily the application’s invocation/response order across CPUs.
- [Several writers shared one serialized open file description](lessons/shared-ofd-false-concurrency.md) — Multiple processes or vCPUs do not establish concurrent provider execution when all writers share an open file description whose position lock serializes the path.
- [Regex parsers disagreed about the same LLVM traversal census](lessons/regex-ir-census.md) — Counting an LLVM pattern that spans PHIs and latch loads requires the real control-flow and value graph.
- [Dropping malformed records turned missing calls into a success claim](lessons/malformed-records-erased-obligations.md) — Classifier repaired; era-end producer still filtered invalid coordinates before that check, an inferred remaining gap.
- [Instruction numbers belonged to different transformed artifacts](lessons/instruction-coordinate-domains.md) — Operation positions, call landings and main BTF zero require distinct final-layout mappings; scan phase repairs do not establish source equivalence.
- [A failed state read was replaced with plausible zeros](lessons/unreadable-state-zero-fill.md) — Historical zero-fill repaired; parser/text fixtures and commit-attributed counters distinguished from unavailable committed raw reads; actual compiled-runtime observation remains open.
- [Publication success was reported as workload success](lessons/publication-workload-oracle.md) — August stage success already carried a business PASS; September mode/token repairs narrowed reporting without supplying workload execution.
- [A successful callee was mistaken for the named root](lessons/global-verification-attribution.md) — Own-body admission needs the stock verifier’s success for that function.
- [An early stock checkpoint was not a whole-image delta](lessons/partial-stock-cohort-scope.md) — Prioritized subset verdicts provided feedback while complete admission and closure metrics remained pending.
- [A compiled callee was absent from its open load group](lessons/missing-load-group-bodies.md) — Inventory emission and loaded body availability differed, leaving the named caller unmeasured.
- [The verifier driver exhausted its budget before a small root](lessons/verifier-driver-budget-before-root.md) — A generated entry’s jump-limit failure occurred before the named 15-instruction source body was checked.
- [Crossing failure causes with idiom sets hid the largest cluster](lessons/failure-cause-clustering.md) — Candidate labels fragmented one compiler cause into many rows.
- [A smaller later failure count concealed earlier pipeline stops](lessons/earlier-stops-mask-later-failure-counts.md) — Follow per-root transitions: a later cluster can shrink through extraction failures or cohort loss.
- [A resolved name was counted before its targets were followed](lessons/barrier-dependency-closure.md) — Static-call graph correction reduced an apparent 4,998 removals to 53.
- [Frozen core membership outlived the prepared graph](lessons/frozen-core-membership-outlived-prepared-graph.md) — Current saved verdicts were joined to an older dependency subset; following the selected graph repaired the denominator without changing admission counts.
- [A -524 test-run return was not execution](lessons/test-run-not-execution.md) — Admission, supported invocation and result channels differ; the conversion fixture checks caller/state values, while printed provider values are fixed labels.
- [Admitted objects were offered to a guest without composition devices](lessons/composition-prerequisites.md) — An admission image may lack the runtime needed to invoke its objects.
- [Synthetic probes were counted as source admission](lessons/source-less-admissions.md) — Generated state methods and synthetic probes supply no Linux-body credit; the canonical conversion callee ran inside a toy caller/state lifecycle, not a full source closure.
- [The verifier checked a different program from the one executed](lessons/verified-executed-program-divergence.md) — Removed calls, values and scan backedges changed the checked subject; restoration obligations were not source-equivalence proofs; faithful stock closure remains open.
- [Different cohorts and recipes were compared as one compiler delta](lessons/measurement-identity-drift.md) — Changing inputs, source selection or execution windows invalidated causal gains.
- [An unchanged pass still changed the compilation input](lessons/noop-bitcode-roundtrip.md) — Preserve the original bitcode input when a pass makes no change, and isolate serialization effects.
- [Repeated call sites were counted as one imported target](lessons/call-sites-versus-distinct-targets.md) — Import-set deduplication lost emitted site multiplicity.
- [The closure count came from a pass that never split the function](lessons/splitter-closure-count-reporting.md) — A column must describe the actual selected stage that produced it.
- [A coverage field rename silently removed valid results](lessons/report-schema-silent-skips.md) — Unsupported report schemas were mistaken for empty coverage.
- [A partial run overwrote the complete result table](lessons/partial-run-overwrites-complete-report.md) — Historical pass tables concealed loss of the current report's later-stage outcomes.
- [A link-stage label did not establish compiler emission](lessons/emission-versus-loader-stage-count.md) — Separate compiler output from preparation, relocation and stock-load outcomes.
- [A report check ran before regeneration](lessons/checking-reports-before-generation.md) — Dependency order and meaningful values mattered beyond byte-identical stale output.
- [Missing candidate slices looked like a zero-candidate result](lessons/missing-candidate-slice-directory.md) — A chained pass looked beside its new report instead of using the original input.
- [A report comparison used the staging index as its baseline](lessons/git-diff-reference-plane.md) — Staging hid committed drift or produced a false mismatch.
- [A source check required a generated library archive](lessons/source-check-build-artifacts.md) — A clean pre-build checkout exposed an archive mistaken for committed source.
- [The wrong symbol table made source bodies collapse to fault returns](lessons/runtime-symbol-table-body-collapse.md) — Inflated admission totals were excluded after an unchanged control reproduced the collapse.
- [Absolute constants and duplicate aliases entered a runtime address table](lessons/native-symbol-inventory-kind.md) — A raw name/address dump is not a unique source-symbol binding.
- [Restoring a base archive overwrote newer compiled objects](lessons/archive-overlay-order.md) — Wrong extraction order replaced 66 deltas before the replay was corrected.
- [Rebuilding mutable outputs overwrote their hardlinked snapshots](lessons/hardlinked-output-snapshots.md) — Shared inodes did not preserve independent control artifacts.
- [One field observation changed the chosen component boundary](lessons/weighted-cut-tie-instability.md) — A weighted-cut cost tie and one sparse trace observation changed ten pipe placements.
- [A reused counter mislabeled the planner summary](lessons/planner-taxonomy-reused-counter.md) — The printed taxonomy contained proposed composition edges rather than coverage reasons; the separately written tables stayed correct.
- [Earlier field trace offsets no longer matched the planner's source layout](lessons/field-trace-key-layout-drift.md) — Seventeen recorded executions remained unmatched rather than being transferred across changed offsets.
- [Two assembly scanners classified the same instruction differently](lessons/assembly-census-class-parity.md) — Correct totals concealed inconsistent subtotals and stale prose.
- [Missing inline sites were mistaken for multi-instruction-only forms](lessons/assembly-form-coverage-set-direction.md) — A reverse set difference does not explain why a source form is absent.
- [Unexpanded assembly macros disappeared from the instruction inventory](lessons/assembly-textual-scan-macro-omissions.md) — Pasted mnemonics and whole-template macros were omitted before row totals could see them.
- [Path filtering counted foreign architecture and GPU assembly as x86](lessons/assembly-inventory-architecture-scope.md) — Architecture scope must follow actual paths and configured source selection.
- [A passing guest was rejected by an obsolete success record](lessons/guest-success-record-field-drift.md) — A new epoch-gap field invalidated the old wrapper expectation; guest and wrapper outcomes stayed separate.
- [Average overhead was stated without its aggregation](lessons/mean-overhead-versus-worst-case.md) — An under-1% literature average did not bound the reported workload maxima or predict compiled-kernel performance.
- [Interrupted or interleaved serial output changed verdict accounting](lessons/guest-output-attribution.md) — Missing records and printk fragments were not compiler rejections.
- [A booted diagnostic guest had no serial console](lessons/guest-serial-console-configuration.md) — Check the actual diagnostic image’s serial console before classifying missing output.
- [Quoted guest initialization suppressed the requested setup](lessons/guest-setup-heredoc.md) — Host setup commands remained unexpanded in the guest script.
- [Startup invoked cat before BusyBox installed its applet links](lessons/guest-applet-installation-order.md) — September direct-dispatch versus PATH requirements precede the later startup-order failure; actual invocation and command availability determine the fixture inputs.
- [One BusyBox load command ran failed module initialization twice](lessons/busybox-insmod-retries-failed-module-init.md) — One load command produced two real initializations and their effects after the initializer returned an error.
- [A runtime query used the admission descriptor](lessons/diagnostic-file-descriptor-role.md) — A valid fd did not support the control device’s counter operation.
- [Verifier log endpoints](lessons/verifier-log-endpoints.md) — A final printed store is not a proved missing exit or an identified denial branch.
- [Queued guest deadlines](lessons/queued-guest-deadlines.md) — Start the VM execution budget after resource waiting; retain child cleanup.
- [Four guests launched with no staged BPF objects](lessons/empty-guest-object-staging.md) — Check actual staged inputs before interpreting guest diagnostics as loads.
- [A concurrent probe shared progress and lost observations](lessons/probe-counter-concurrency.md) — Per-CPU progress and atomic test accounting repaired bounded loop fixtures.
- [Lifecycle probe hold window](lessons/lifecycle-probe-hold-window.md) — Observe closure and retirement before explicitly releasing the held call.
- [A compound lifecycle assertion hid its failed condition](lessons/compound-lifecycle-assertion-diagnostics.md) — Missing constituent observations left the failed held-call/drain condition unknown despite a passing retry.
- [Stale BTF IDs could bind the wrong KOperation](lessons/descriptor-id-drift.md) — Frozen numeric descriptors drifted after image rebuilds; a matching hash label did not establish the actual header-to-operation binding.
- [A compiled unit was bound against another image’s contract](lessons/compiled-unit-versus-image-contract.md) — Stale entry selection refused before packing and wrong-image closure refused at binding; optional-field coverage remains inferred and open.
- [An adapter or fixture failure was not an application result](lessons/workload-oracle-boundaries.md) — Earlier workload repairs showed why complete semantic observations matter.
- [A fixed-payload hash did not compare the complete byte stream](lessons/fixed-payload-hash-oracle.md) — Seeded payloads and full stream records repaired a documented observation limit; native controls did not execute compiled components.
- [A request exceeded the driver's rate-limited budget](lessons/io-size-versus-rate-limit.md) — Smaller requests tested queue wake without truncating source I/O.
- [QEMU hot removal failed before driver teardown](lessons/device-hot-remove-platform-support.md) — Sysfs remove/probe tested lifecycle with explicitly narrower platform coverage.
- [An unknown workload generated an empty passing comparison](lessons/empty-workload-oracle.md) — Warning with status zero let a misspelled kind compare two empty traces.
- [Background packets contaminated a deterministic network oracle](lessons/network-background-counters.md) — Device counters included ARP and IPv6 frames outside the submitted trace.
- [Call-shape and noisy timings did not establish product speed](lessons/performance-attribution.md) — Clock selection, baseline compilation and workload windows affected comparisons.
- [Disabled timing probes still executed branch conditions](lessons/disabled-probe-branches.md) — Disabled static keys did not become NOPs in the configured image.
- [Four CPU workers did not necessarily execute concurrently](lessons/concurrent-worker-overlap.md) — Launch coordination and replacement loops need actual overlap evidence; the July kernel fixture could pass after its updates.
- [Dividing a wrapped checksum lost the function’s return bits](lessons/wrapped-checksum-return-oracle.md) — A modular sum could not recover an arbitrary full-width return by division.
- [Resident copies of one BPF object reversed the timing comparison](lessons/px2-resident-jit-timing-spread.md) — Narrow timing spreads within each unchanged code copy missed a larger variation between loaded copies.
- [Experiment caches had to retain the actual stock evidence](lessons/offline-cache-validity.md) — Unchanged source labels were insufficient for safe verdict reuse.
- [Cached verdict logs were recompressed for each audit archive](lessons/cached-log-recompression.md) — Exact compressed-stream reuse reduced selected writes and queued bytes; whole-input and production-reader costs were measured separately.
- [New stock loads included unchanged objects excluded from verdict reuse](lessons/new-stock-loads-versus-changed-objects.md) — Transient-result exclusions sent unchanged objects back to KVM, separating new-load work from compiler output changes.
- [Direct binding and retirement are different performance questions](lessons/px1-direct-binding-retirement-cost.md) — cheap ordinary direct dispatch and expensive patch/drain work are separate performance properties.
- [A direct-call baseline can include different tail-call optimization](lessons/px2-native-tailcall-comparison.md) — The compared compilers used different call/return structures despite similar C dispatch.
- [Function numbers belong to one prepared module](lessons/px2-prepared-inventory.md) — The numeric inventory described an older prepared module, so extraction selected another body.
- [Verbose verifier logs can fail a valid timing load](lessons/px2-verifier-log-capacity.md) — Diagnostic retry ENOSPC was separated from primary E2BIG and a retained jump-limit refusal; no full log or faithful closure execution was recovered.
- [Verifier state memory exhausted the compiler guest](lessons/verifier-memory-capacity.md) — September guest RAM repair exposed the unchanged 1M-instruction rejection; later raised-budget evidence remains separate; faithful closure is open.
- [Worker overlap and weak controls matter in an ordering experiment](lessons/litmus-negative-controls-and-start.md) — A clean relaxed control reflected insufficient overlap rather than proof of a barrier.
- [A clean x86 message-passing control did not distinguish ordering variants](lessons/x86-message-publication-controls.md) — Identical native instructions made zero stale reads unable to demonstrate an added barrier’s effect.
- [Optional program-BTF fallback changed the verification experiment](lessons/px2-optional-program-btf.md) — Loading after BTF failure tested caller-context checks instead of the intended global contracts.
- [Syscall-driven re-entry did not establish kernel continuation cost](lessons/bounded-step-context-and-cost.md) — A resumable recurrence matched native values but did not preserve arbitrary kernel contexts.
- [A 32-bit test-run result could not carry a 64-bit sentinel](lessons/test-run-return-width.md) — The u32 return channel could not observe a u64 sentinel; September scalar driver narrows expected values but leaves the full result domain open.
- [An ext4 mount could still have memory-backed or shared-host storage](lessons/benchmark-storage-backing.md) — The visible filesystem type concealed the actual timed I/O substrate.
- [A page cutoff hid required low-frequency failure causes](lessons/cause-table-mandatory-blockers.md) — A correct full ranking could still publish a misleading truncated cause table.
- [Emitting frequently called bodies did not make their JIT cost measurable](lessons/hot-functions-without-executable-closures.md) — Seven hot-function objects stopped at unresolved real callees before verification or timing.
- [A workload trace omitted boot and uninstrumented kernel code](lessons/workload-trace-misses-kernel-closure.md) — Zero dropped events did not close code outside the trace window or instrumentation.
- [Function-entry frequency did not identify time spent in the kernel](lessons/trace-frequency-versus-cpu-time.md) — A complete entry trace ranks calls for one workload, not their cycle cost.
- [Trace markers worked while the instrumented site format section was absent](lessons/trace-printk-format-retention.md) — Marker presence does not prove source-site instrumentation is active.
- [A regular-file mknod reached FUSE create rather than mknod](lessons/regular-file-create-callback.md) — The engagement check expected the userspace syscall name to identify the filesystem callback.
- [A passing unchanged-mapping test missed DMTCP’s restart scan bug](lessons/dmtcp-restart-buffer-scan.md) — A pointer-sized scan bound concealed the changed restart environment from PathTranslator.
- [Readdir policy invocations exceeded the names returned](lessons/readdir-candidate-retries.md) — A buffer-full candidate was observed before the actor rejected it and retried it.
- [Root reads did not test ConfigMap’s permission behavior](lessons/configmap-consumer-credentials.md) — Mapped ownership and retained supplementary groups invalidated the initial permission oracle.
- [An unused post-destroy lookup had disabled the baseline’s normal cache](lessons/sandboxfs-baseline-cache-ttl.md) — Immediate disappearance was outside the Bazel workload but forced sandboxfs metadata caching off.
- [The FUSE baseline cached more than the focal policy objects](lessons/fuse-cache-scope-confound.md) — Alternating boots could not remove a systematic lower-filesystem and page-fault asymmetry.
- [Recording teardown did not establish when it happened](lessons/continuation-teardown-event-order.md) — Event order alone was insufficient; later scoped KVM continuation retained object identities and zero post-teardown policy deltas.
- [A typed helper result did not prove single-instruction emission](lessons/typed-helper-versus-instruction-emission.md) — The per-CPU control’s JIT still called a native selector despite accepted pointer typing.
- [Zero BPF stack storage still produced a machine frame](lessons/px2-jit-zero-stack-frames.md) — The stock x86 JIT’s prologue and epilogue remained even for tiny stackless BPF callees.
- [Early boot clock differences hid loader work](lessons/early-boot-timing-resolution.md) — Zero durations before the clocksource switch did not show free verification or JIT compilation.
- [Thousands of sequential cases left one argument untested](lessons/multivariate-input-sampling.md) — Mixed-radix seeds stayed on one input axis and missed the decoder’s other return.


## Infrastructure

- [Claiming an I/O resource did not reserve boot RAM](lessons/io-resource-claim-versus-boot-ram-reservation.md) — Early allocator reservation and later staging ownership are separate; old memmap control already excluded the RAM.
- [Build-wiring text extraction omitted repeated Make declarations](lessons/make-target-text-extraction.md) — Historical parser repaired for adjacent declarations; active commands and execution were not established.
- [A final index check crossed the review's publication snapshot](lessons/index-check-crossed-publication-snapshot.md) — Later pending entries enlarged a fixed review's link scope; explicit publication membership preserved both the evidence boundary and concurrent lines.

- [Restoring terminal cache results recompressed unchanged outputs](lessons/terminal-cache-recompressed-unchanged-outputs.md) — Validated gzip reuse reduced selected host restore work while increasing stored bytes and supplying no new admission or whole-image timing.
- [Guest power-off cut off a completed export](lessons/serial-poweroff-tail-loss.md) — A zero exit lacked the archive tail; a separately rerun delayed shutdown supplied the complete checksummed export.
- [Assembly examples added tabs to an unquoted table](lessons/unescaped-tabs-in-assembly-tables.md) — Reading the writer's fixed leading fields preserved trailing assembly text instead of dropping extra cells.
- [Two observed fields used the same output label](lessons/duplicate-case-output-label.md) — Source-schema recovery preserved both fault counts before dictionary construction could overwrite one.
- [An unused no_llseek initializer blocked a native control build](lessons/removed-no-llseek-fixture.md) — Removing an unused obsolete file-operation initializer repaired a host build without changing the release experiment.
- [A fixture helper collided with Linux's process-entry declaration](lessons/fixture-helper-collided-with-linux-entry.md) — Renaming a private helper repaired a real-header build failure before any notifier guest execution.
- [The libbpf BTF reader exposes function linkage through vlen](lessons/px2-btf-function-linkage-is-vlen.md) — A userspace reader needed the public kind-specific accessor after a kernel-style helper name failed to compile.
- [A void pointer has no concrete BTF pointee to resolve](lessons/px2-btf-void-pointee-is-type-zero.md) — The host reader had to recognize BTF type zero as void before concrete pointee resolution.
- [A switch break on an else line stopped the native build](lessons/kbuild-misleading-switch-break.md) — Misleading switch indentation failed Kbuild before any guest execution, and the corrected attempt retained separate evidence.

- [Renaming a generated package left its manifest pointing at staging files](lessons/published-manifest-retained-staging-paths.md) — Historical CLI consumer caught stale staged request paths; final-package path resolution remains a build obligation, not an admission result.
- [A package mismatch inherited an unrelated system-call error](lessons/artifact-mismatch-inherited-stale-errno.md) — Historical loader separates failed fstat from wrong type/size; error attribution remains relevant to compiled-runtime diagnostics.
- [Removing a disassembly label also removed branch operands](lessons/px2-disassembly-label-removal-ate-branch-operands.md) — Restricting symbol annotation removal restored complete guard text while encoded instructions and KVM results remained intact.

- [A probe used a linker-map filename that did not exist](lessons/probe-used-nonexistent-linker-map.md) — The failed producer and empty result remain separate from the corrected source query.
- [The MC-index extract expected the wrong function-name key](lessons/mc-index-extract-used-wrong-function-key.md) — Correcting the report field repaired CSV publication without changing the compiler outcome.

- [A generic affinity request can be overwritten at kernel thread startup](lessons/kthread-startup-overwrites-generic-affinity.md) — Pre-wake kthread binding repaired observed cross-trial migration that within-trial CPU checks missed.
- [A serializer fixture expected metadata the extractor did not copy](lessons/unit-context-control-expected-uncopied-metadata.md) — Testing retained source attachments isolated the serializer from an unsupported upstream metadata expectation.
- [The synthetic request used a stale subprogram size](lessons/generated-call-stride-lagged-body-size.md) — Subprogram stride repaired; fixed synthetic KVM runs supply placement evidence, not Linux workload execution.
- [Unused context metadata names invalidated unit hashes](lessons/context-metadata-kind-cache-invalidation.md) — Identical printed to_ratio IR had different bitcode kind tables; the active compiler checkpoint recorded zero original input-hash matches.
- [A hardlink saved file data but still added archive bytes](lessons/hardlink-payload-versus-archive-size.md) — Zero file payload still needs a newc header, pathname and padding; the reported zero-byte claim is corrected by source arithmetic.
- [A passing end record can outlive missing case records](lessons/printk-buffer-drops-completed-cases.md) — The printk ring overwrote 64 completed case records before a valid archive exported the surviving tail.
- [The Workspace image assumed its builder supplied an architecture](lessons/workspace-build-missing-target-architecture.md) — An amd64 default repaired absent-argument selection; the external builder invocation and startup outcome remain unreported.
- [A clear-DF control triggered objtool's redundant-CLD diagnostic](lessons/objtool-redundant-cld-in-controls.md) — Separate assembly paths preserved both tested flag modes and cleared the build warning without changing the measured outcomes.
- [BTF did not supply the kfunc’s executable address](lessons/btf-did-not-supply-kfunc-address-resolution.md) — The tiny diagnostic configuration needed the actual symbol resolver as well as BTF; no dedicated guest success was recorded.
- [A filesystem path did not name the retained tar member](lessons/archive-member-root-versus-filesystem-path.md) — An extra results prefix failed archive validation while raw stayed intact until corrected member-relative lookup passed.
- [Parent repository access did not configure the kernel repository](lessons/parent-repository-access-did-not-cover-kernel.md) — Repository-specific key names and SSH routes repaired the setup gap; no original access error or successful push was retained.
- [A readable metadata file still depended on its parent directory](lessons/readable-file-versus-directory-search-permissions.md) — Explicit directory setup complemented the file mode; the old access diagnostic and outcome remain unreported.
- [Readable host BTF was preferred over the target kernel's types](lessons/host-btf-versus-target-kernel-types.md) — Target-first declarations and later admission-kernel BTF repaired source selection; build setup and modified-kernel labels supply no stock verdict.
- [Host BPF setup failed before verifier admission](lessons/host-bpf-capabilities-versus-guest-verdict.md) — Host arena-map EPERM occurred before any program verdict on the intended guest.
- [Workload fixture IDs split or shared a result directory](lessons/workload-fixture-id-result-collision.md) — Whitespace tokenization and duplicate path names changed invocation grouping before any guest verdict.
- [A prepared retry reused an obsolete native oracle](lessons/prepared-native-oracle.md) — Rebuilding the changed native initializer restored 64/64 insertion snapshots; cached preparation had retained an earlier executable.
- [Linking a few functions still read every image body](lessons/eager-image-reading-for-selected-functions.md) — Lazy body materialization reduced selected host link time while preserving actual prototypes, storage and output bytes.
- [Report workers need an importable module](lessons/report-worker-module-import.md) — A dynamic module alias failed multiprocessing lookup after inventory publication; the normal CLI completed the report batch.
- [A scoped compiler replay omitted the stage's BTF input](lessons/scoped-compiler-stage-environment.md) — Replaying command text without its required BTF environment stopped preparation before the intended compiler comparison.
- [Package member order did not establish the declared file](lessons/package-member-order-versus-declared-section.md) — Section lookup removed positional selection but left an inferred producer/loader prefix mismatch.
- [A fixed boot reservation did not follow generated image size](lessons/fixed-boot-reservation-versus-generated-image.md) — Both QEMU paths now derive reservation capacity from actual image bytes; no overflow execution was recorded.
- [A string parameter attribute used the enum-only LLVM query](lessons/llvm-string-parameter-attribute-query.md) — Two host builds failed on the attribute API before the separately recorded source-width admission and execution controls.

- [A workload-label replacement changed a C++ library identifier](lessons/workload-label-replacement-changed-library-identifier.md) — An unrestricted label edit failed the host build before the separately recorded native KVM retry.

- [A loaded probe module read a kernel member at the wrong offset](lessons/probe-module-image-member-offsets.md) — A later structure member differed between observer headers and the boot image despite matching earlier offsets.

- [Concatenated JIT bytes lost the functions’ address layout](lessons/concatenated-jit-export-lost-function-layout.md) — Native byte offsets did not preserve gaps between actual compiler-guest function allocations.
- [Preparation cache hits still repeated large recursive source walks](lessons/repeated-recursive-source-closure-walks.md) — Shared recursive-group closures preserved complete graph facts while reducing scoped host traversal time.

- [The selected self-IPI method did not construct an NMI request](lessons/x2apic-self-ipi-nmi-request.md) — Observed handler delivery and the selected APIC driver distinguished a failed vector-only setup from the corrected NMI request.

- [Overlapping session snapshots were treated as divergent tasks](lessons/append-only-session-merge-collisions.md) — Count addition rejected identical or append-only versions of the same development history.
- [An explicit compiler input was still treated as a build output](lessons/explicit-compiler-path-built-as-output.md) — An unconditional producer dependency rebuilt an overridden executable path.
- [Guest launch prerequisites failed without a useful diagnostic](lessons/silent-guest-launch-preconditions.md) — Bare shell tests hid which preparation condition failed before QEMU.
- [Replacing the import resolver broke the test framework's next patch](lessons/mock-import-resolver-self-interference.md) — A global resolver mock redirected fixture setup before the orchestration handoff test could run.
- [Compiler fixtures lagged the committed call contract](lessons/compiler-fixtures-lagged-call-contract.md) — Positional arguments and required metadata lagged the actual tool before its pointer controls ran.
- [A Boolean control read the whole return byte instead of the declared bit](lessons/boolean-ffi-result-width.md) — Matching the LLVM result declaration to the C Boolean ABI repaired a host oracle whose meaningful low bits already agreed.
- [A QMP transport exception masked the guest's reported outcome](lessons/qmp-transport-failure-masked-guest-outcome.md) — A dead diagnostic connection raised a traceback and obscured the original outcome.
- [Manual additions duplicated existing lesson links](lessons/manual-index-duplicate-insertion.md) — Exact-target checks caught two manual additions to files that already had index entries.
- [Two unbounded option values produced different cache recipes](lessons/unbounded-option-cache-recipe.md) — Reusing the recorded CLI option repaired a diagnostic cache miss before unchanged restore timing began.
- [A remote SMP callback ran with IRQs disabled outside hard interrupt context](lessons/smp-callback-task-context.md) — Actual context counters corrected a failed fixture assumption without relaxing source or verifier rules.
- [A cgroup-wide clear coupled supposedly independent registry tests](lessons/clear-scope-coupled-independent-tests.md) — An operation that clears an entire registry cannot be treated as removing one test object when several independent test cells share that registry.
- [A rejected load retained its logs but lost the producer object](lessons/failed-producer-object-retention.md) — Failure-path retention now preserves actual producer inputs while the earlier missing object remains unavailable.
- [Git-quoted filenames omitted whole historical documents](lessons/git-quoted-paths-omitted-unicode-documents.md) — Git’s quoted path display hid eight Chinese-named reviews until literal filename coverage was checked.
- [A reader restart left record references ahead of their files](lessons/reader-restart-unpublished-records.md) — Recovery published complete local analyses and extracts before cleanup could rely on their inventory references.
- [An inventory rewrite exposed an incomplete CSV row](lessons/inventory-page-rewrite-exposed-partial-row.md) — Atomic page replacement preserves complete reader input and the prior bytes when publication fails.
- [Retention text replaced the data-index CSV links](lessons/data-index-retention-cell.md) — A trailing Markdown pipe made a negative cell index select the extract links; the repaired row restores all pushed companions.
- [A numbered failure reason was filtered as an instruction trace](lessons/numbered-failure-text-filter.md) — Instruction-syntax filtering recovered omitted missing-map reasons from retained raw before cleanup.
- [Compact archival dropped metadata needed to reproduce the report](lessons/compact-archive-lost-report-metadata.md) — Retaining actual report inputs kept live and archived checkpoint extracts equal.

- [A private native call referenced an unavailable module thunk](lessons/private-kernel-call-module-thunk.md) — The generated private call failed module linking despite a usable address and matching compiler version.

- [A reduced reproducer omitted the provenance relation machinery](lessons/minimal-fixture-omitted-provenance-relations.md) — A small fixture that reproduces a call shape may still omit the analysis inputs needed to run the real pass.
- [A shadowed local variable stopped slab image generation](lessons/generator-variable-shadowing.md) — An orchestration generator can fail before producing an image because a local variable accidentally replaces another value.
- [Whole-image cleanup lacked publication of its analysis and CSV](lessons/raw-retention-before-data-publication.md) — September test cleanup could erase its sole console; October retention publishes analysis/CSV before deletion and preserves payloads on publication failure.
- [Refreshing absent raw replaced published observations](lessons/refresh-overwrote-published-observations.md) — A later absence-marker refresh deleted recovered key fields and misdescribed the retired archive as reread.
- [A data refresh deleted CSVs still owned by live reports](lessons/refresh-deleted-report-owned-extracts.md) — A retained-raw refresh removed core and verdict tables that its generic replacement did not reproduce.
- [QEMU exit status was confused with the guest outcome](lessons/qemu-exit-ignored-after-success-markers.md) — Interpret emulator, debug-device and monitor outcomes through their actual producer.
- [Some compiler result tables have no header row](lessons/headerless-result-tables.md) — Positional retention repaired dropped first records while marking information that duplicate inferred keys could not recover.
- [Outcome columns were omitted from table counts](lessons/result-outcome-column-selection.md) — Named admission and historical-stage columns needed explicit selection to survive aggregation into small key-data extracts.
- [An interrupted replay left its request outside the pending queue](lessons/interrupted-replay-request.md) — The running marker stranded a failed request, requiring explicit incomplete evidence and a separate fresh timing trial.
- [Equivalent JSON records produced different identity bytes](lessons/dictionary-order-dependent-record-digest.md) — A record digest depends on serialization bytes, not just the represented dictionary.
- [Cached compiler bytes lost their executable mode](lessons/cached-output-lost-executable-mode.md) — Identical restored driver bytes were unusable until build-cache reuse restored executable permissions.
- [A zero-byte cached output interrupted a whole-image replay](lessons/damaged-generated-cache-output.md) — Retained invalid bytes triggered producer recomputation; interrupted replay time remained explicitly incomplete.
- [One metadata lock serialized independent cache input reads](lessons/cache-global-hash-lock.md) — Moving hashing outside the digest-map lock restored independent reads without a measured whole-image speedup.
- [A text wrapper queried an absent tar-stream method](lessons/streaming-tar-text-wrapper.md) — Decoding sequential binary member lines avoided a seekability query that stopped CSV extraction.
- [Guest outcomes inside nested archives](lessons/nested-guest-log-archives.md) — The outer console omitted retained DMA observations until the reader streamed nested guest-log members with their source coordinates.
- [Default CSV line endings failed the Git whitespace check](lessons/csv-writer-git-whitespace.md) — An explicit LF record terminator preserved parsed values and repaired publication formatting.
- [A language package changed the English PDF section labels](lessons/language-package-changed-english-section-labels.md) — A document package can alter generated headings even when all authored prose is English.
- [Successful printing masked a failed report expression](lessons/command-substitution-error-masked-by-output.md) — A shell command that prints the result of a failed command substitution can itself succeed.
- [Cached FUSE backing descriptors exceeded inherited file limits](lessons/fuse-descriptor-cache-inherited-rlimits.md) — An optimized FUSE baseline can retain a descriptor for each cached inode and exhaust its inherited open-file budget.
- [A long guest command displaced the root-mount arguments](lessons/encoded-guest-command-truncated-boot-arguments.md) — Passing repeated long artifact paths through an encoded guest command can exhaust the kernel command line.
- [A conditional subshell suppressed Bash failure exit](lessons/conditional-subshell-errexit.md) — A script can enable set -e yet continue past a failed command when its subshell is evaluated as the condition of an OR list.
- [Runtime packaging did not preserve compiled absolute paths](lessons/embedded-build-paths-in-runtime-bundle.md) — An executable bundle is not necessarily relocatable.
- [A variable-length directory record used the wrong header size](lessons/variable-dirent-header-size.md) — A directory record with a trailing variable-length name must be parsed from the name field’s offset.
- [Inherited pipe ends prevented a barrier from seeing child failure](lessons/inherited-barrier-pipe-writers-hid-child-failure.md) — A parent waiting for a child’s ready byte can block after that child exits if another process retains an unused write end of the pipe.
- [A shared helper search path selected the wrong audit module](lessons/px2-prototype-helper-import-shadowing.md) — Changing import order redirected postprocessing to WK's audit after the prototype's guest results were complete.
- [The declared-input map could not hold the planned workload](lessons/policy-map-capacity-versus-workload-scale.md) — A workload can be correct at small scale while its policy representation cannot encode the full planned input set.
- [Multiline Make arguments gained leading whitespace](lessons/multiline-make-call-leading-whitespace.md) — A multiline Make call can pass indentation as literal argument bytes.
- [Recursive evidence counts escaped direct-boot validation](lessons/recursive-evidence-count-versus-direct-validation.md) — A validator can count recursively discovered files while checking only direct boot directories.
- [Published analysis bundles omitted their replay inputs](lessons/published-summary-without-replay-inputs.md) — Portable replay inputs and console facts are distinct; the old guest artifact identity escaped reboot, but its byte handoff was not implemented.
- [An analyzer failure rewrote completed collection as failed](lessons/analysis-failure-versus-collected-run.md) — Expensive guest collection and repeatable analysis have separate failure boundaries.
- [The service runner depended on a disabled proc interface](lessons/proc-children-runtime-dependency.md) — A workload runner can time out before its advertised readiness probe when an earlier process-observation step requires a kernel configuration option that the guest lacks.
- [The first IR definition was not consistently the measured function](lessons/ir-function-order-reporting.md) — Linkage changed definition order, so the report needed the named recurrence rather than the first body.
- [A path was written into JSON without escaping](lessons/unescaped-path-in-json-observation.md) — A valid filesystem pathname can contain characters that require JSON escaping.
- [The FUSE directory callback ignored continuation offsets](lessons/fuse-readdir-offset-continuation.md) — A directory larger than one FUSE reply needs the callback to resume at the supplied offset.
- [Guest Git rejection silently left kernel metadata empty](lessons/guest-git-ownership-empty-metadata.md) — A command substitution can yield an empty value after its subprocess fails while the surrounding recipe still succeeds.
- [Each experiment copied its privileged lifecycle](lessons/copied-privileged-experiment-lifecycle.md) — Shared C helpers and host completion fixed copied lifecycle paths; Agent helpers and incomplete preparation remained explicit.
- [A process matcher selected its own shell command](lessons/process-command-text-self-match.md) — Literal search strings in the invoking shell matched its own argument text.
- [A debug fragment covered the entire variable and invalidated the fixture](lessons/debug-fragment-whole-variable.md) — LLVM rejected the metadata control before it could test whether a valid partial source description was usable.
- [Host benchmark overrides were not forwarded to guest Make](lessons/host-knobs-not-forwarded-to-guest.md) — An orchestration variable set on the host does not automatically configure a new Make invocation inside a VM.
- [The guest overlay could not serve as an OverlayFS upper](lessons/overlayfs-upper-on-guest-overlay.md) — A writable guest path is not necessarily a supported upper filesystem for another OverlayFS mount.
- [A Make recipe lost status in the next shell](lessons/make-recipe-shell-status-lifetime.md) — Variables assigned in one Make recipe shell do not survive into a later recipe line’s shell.
- [The FUSE control needed a feature absent from the guest kernel](lessons/guest-module-with-skip-modules.md) — A host filesystem control can work while the guest lacks its kernel implementation.
- [A chained helper failure lost its negative error code](lessons/negative-return-versus-errno.md) — A helper returning a negative error code need not set errno.
- [Archive hashes were recorded without checking the input](lessons/recorded-checksum-without-validation.md) — Recording a downloaded archive’s hash does not establish that it matches the intended source input.
- [A native loader must use the eBPF instruction member](lessons/native-bpf-instruction-array.md) — Equal instruction sizes did not make classic socket-filter fields suitable for binding eBPF call relocations.
- [Ordinary build cleanup included experiment results](lessons/build-clean-included-results.md) — A cleanup target that removes saved observations along with rebuildable outputs destroys the evidence needed to review a run.
- [A workload build searched the parent repository](lessons/parent-git-discovery-pollutes-build-trace.md) — A source tree extracted inside another repository can discover the outer Git metadata.
- [The static-library target omitted changed source dependencies](lessons/static-library-source-dependencies.md) — A runner can link an existing library archive even after its source has changed when the build graph omits those dependencies.
- [A shared LLVM plugin needed position-independent libbpf objects](lessons/pic-libbpf-shared-llvm-plugin.md) — Selecting PIC library objects repaired host plugin preparation without supplying a verifier or memory-model result.
- [The diagnostic used a register-state member absent from its kernel pin](lessons/pinned-verifier-register-offset-api.md) — Matching the internal offset API repaired host compilation while the proposed safety rule still needed independent controls.
- [Kernel command-line text was counted as a panic](lessons/kernel-commandline-versus-failure-record.md) — Searching boot logs for a failure word can match configuration text rather than a failure event.
- [Repeated run-ID expansion could split host and guest outputs](lessons/recursive-run-id-expansion.md) — A dynamically generated Make variable can produce different values at separate expansions.
- [BTF generation crashed with the default debug format](lessons/btf-generator-debug-format-crash.md) — A kernel compiler build can reach BTF generation and crash in the debug-information tool.
- [Distilled module BTF had several matching base types](lessons/distilled-module-btf-ambiguity.md) — IRQ fixtures failed at module load before exercising their gate.
- [Citations remained undefined without a bibliography command](lessons/missing-bibliography-command.md) — A bibliography database does not make citations render by itself.
- [Fixing the Dockerfile path would have broken its build context](lessons/dockerfile-path-versus-build-context.md) — A Docker build’s Dockerfile location and input context are separate.
- [An available tool environment lacked its build dependencies](lessons/guest-image-without-build-tools.md) — Guest build dependencies, LLVM development headers and explicit bpftool selection are preparation facts; missing historical tool/build outcomes remain scoped.
- [A Make dry-run executed recursive recipes](lessons/recursive-make-dry-run.md) — GNU Make’s dry-run mode can execute recipe lines containing recursive Make invocations.
- [A source wildcard compiled generated module files](lessons/generated-module-source-wildcard.md) — External kernel-module builds leave C files beside sources.
- [A booted guest was not ready to run the workload](lessons/guest-boot-versus-service-readiness.md) — Cloud-init completion and a login prompt do not establish that the host can execute commands or access the shared filesystem inside a guest.
- [The selected QEMU binary lacked the network backend](lessons/qemu-build-missing-network-backend.md) — A VM runner can find QEMU on PATH and still fail before boot because that build lacks the networking mode requested by the guest command.
- [Bare tracepoints generated names with a `_tp` suffix](lessons/bare-tracepoint-name-suffix.md) — The declared hook's generated call name differed from the module's initial invocation.
- [A host control exited before receiving its required IR input](lessons/test-runner-required-input.md) — A missing runtime argument stopped the diagnostic before it checked the compiler property.
- [Kernel notices interrupted structured guest records](lessons/interleaved-serial-records.md) — September token suppression narrowed console evidence; later exact parsing reconstruction retained complete cases and unchanged compressed raw.
- [A fixed header count rejected the compiler's complete catalog](lessons/catalog-header-count-assumption.md) — An obsolete eleven-header assertion failed while the C++ emitter produced twenty-two checked descriptions.
- [CTest knew test names before their executables existed](lessons/ctest-registration-versus-built-tests.md) — CTest registration can describe tests that were never built or were invoked from the wrong build directory.
- [A retained artifact path exceeded the UNIX socket name budget](lessons/unix-socket-path-budget.md) — A build or result path valid as a filesystem pathname can exceed the smaller pathname budget for an AF_UNIX socket.
- [The watcher missed sources already included in the compiler build](lessons/compiler-watcher-input-omission.md) — Ownership code outside the watched directory never reached the correctly keyed build cache after changing.
- [A BTF forward declaration did not provide the needed kernel feature](lessons/btf-forward-declaration-without-kernel-feature.md) — A type name can appear in kernel BTF without a complete definition or the runtime interface a program needs.
- [A default package cache was not writable by the experiment user](lessons/default-cache-permissions.md) — A dependency runner can fail before testing because its default user cache belongs to a different user or is not writable.
- [Large native benchmark arrays exhausted the process stack](lessons/native-benchmark-stack-exhaustion.md) — A benchmark can crash before its first observation because large automatic arrays exceed the native process stack.
- [Mounting a FUSE view could hide its own backing files](lessons/mount-hides-fuse-backing.md) — A userspace filesystem that opens backing paths through its own mountpoint can conceal the backing directory it needs.
- [Available dependencies were incompatible with the historical workload](lessons/third-party-dependency-abi-drift.md) — A package name or successful configure step does not establish that old workload code, generated bindings and runtime libraries use compatible APIs and ABIs.
- [Discovery changed its result shape without updating the migration consumer](lessons/metadata-producer-return-shape-drift.md) — An added metadata result broke positional unpacking before migration generation; both consumers needed the same interface.
- [Host headers hid the selected kernel API](lessons/host-uapi-header-selection.md) — Select the input kernel’s UAPI headers rather than silently mixing host and libbpf revisions.
- [A removed kfunc trust flag stopped the native build](lessons/removed-kfunc-trust-flag.md) — The flag was absent on the selected pin while referenced/trusted BTF-argument checks remained the default.
- [Internal data-map lookup accepted the ELF section name](lessons/internal-data-map-section-lookup.md) — A guessed generated map prefix failed after load while `.data` selected the actual internal storage.
- [An interrupted incremental build left unusable kernel products](lessons/interrupted-build-intermediates.md) — Existing generated output is not necessarily a completed build product.
- [A compiler retry succeeded without explaining the parser crash](lessons/compiler-retry-without-crash-diagnosis.md) — A serial object-build retry recovered the target while the original Clang parser failure remained undiagnosed.
- [The guest PATH selected a wrapper instead of the tested executable](lessons/runtime-path-resolved-wrapper.md) — A command name can resolve to a different implementation inside the guest.
- [Pretty-printed JSON objects violated the line-record format](lessons/pretty-json-in-jsonl.md) — A parser that accepts a stream of JSON values can hide a writer’s violation of a one-object-per-line contract.
- [A faster workload overwhelmed its complete-history capture](lessons/unbounded-evidence-capture.md) — A fixed-duration workload with per-operation logging generates evidence at machine speed.
- [A workspace bind mount concealed missing image inputs](lessons/container-bind-mount-hidden-inputs.md) — A container that succeeds with the source checkout mounted can still lack the files required to run as its built image.
- [A copied ABI constant drifted from its wire header](lessons/duplicated-wire-abi-identity.md) — Package generation and the kernel can use the same named contract while embedding different bytes.
- [New result fields broke formatting and literal-order consumers](lessons/generated-result-format.md) — Format arity and literal field adjacency repaired; generation-only tests did not execute reporting, and a report repair supplies no new admission.
- [Simultaneous source and target maps exhausted the guest](lessons/migration-peak-residency.md) — A replacement’s peak memory includes the live source, privately prepared targets and temporary conversion state.
- [A two-digit writer label violated the workload’s fixed record format](lessons/fixed-width-workload-records.md) — A failing correctness oracle can originate in invalid new fixture data before the new mechanism is exercised.
- [Image-wide roles were checked against a different request’s bound](lessons/resource-bound-scope.md) — A size limit applies to the object it protects.
- [A file mapping did not freeze the ELF bytes being validated](lessons/loader-input-snapshot.md) — MAP_PRIVATE is not an immutable read snapshot of a concurrently changeable file.
- [Delaying verification did not repair asynchronous vCPU pinning](lessons/vcpu-affinity-control.md) — A delay cannot by itself repair a failed asynchronous pinning path.
- [Generated dependency files retained the old workspace path](lessons/dependency-files-old-workspace.md) — A relocatable source checkout can reuse nonrelocatable generated dependency files.
- [An earlier root build left generated files unwritable](lessons/generated-build-file-ownership.md) — Reusing generated products across users can stop an otherwise valid experiment before compilation or guest execution.
- [New test definitions appeared after the test runner started](lessons/tests-after-runner-entry.md) — Historical collection/comment defects repaired; actual AST calls and negative mutations distinguished from control-flow or guest execution proof.
- [Host builds concealed unavailable freestanding library calls](lessons/freestanding-link-dependencies.md) — Host/forced-header declaration gaps and missing stage library calls were repaired; actual recipes and remaining fixture errors stay distinct from boot.
- [A libbpf C initializer failed the strict C++ build](lessons/libbpf-options-cxx-initialization.md) — Partial options initialization stopped the host harness before KVM, while explicit zero initialization preserved the API defaults.
- [A prototype's C++ global collided with POSIX link](lessons/prototype-posix-link-name-collision.md) — An included function declaration conflicted with the controller handle name and stopped the host build before KVM.
- [The first map was not the arena map](lessons/map-role-versus-position.md) — Multi-map requests exposed a positional loader assumption.
- [An error-valued map BTF record crashed publication](lessons/error-valued-map-btf-record.md) — An unrelated scalar map carried ERR_PTR(-EINVAL); a NULL-only metadata guard crashed after stock admission.
- [Recorded arena aliases were absent from the page tables](lessons/arena-aliases-missing-page-tables.md) — Installing hardware aliases avoided a halt while leaving the low-address classification difference.
- [Canonical inputs disappeared from /tmp](lessons/canonical-inputs-tmp.md) — Lost exact IR and traces prevented comparable reruns.
- [Concurrent builds changed the artifacts a round was using](lessons/shared-build-output-races.md) — Overlapping builders corrupted final exception tables; later review left unprotected readers and a schedule-dependent fixture explicit.
- [Another round’s cleanup deleted reused guest scratch](lessons/experiment-scratch-ownership.md) — New admission and composition files needed their own cleanup ownership.
- [A shared cleanup removed another lane’s route source](lessons/shared-source-cleanup-removal.md) — Shared source cleanup must preserve code another active lane still needs.
- [Kernel callback signature propagation](lessons/kernel-callback-signature.md) — Update every implementation and forwarding caller before measuring a coherent build.
- [A frozen compiler build omitted headers and flattened their paths](lessons/frozen-compiler-header-layout.md) — Cold builds and poisoned reused directories exposed missing dependencies and include precedence.
- [A partial compiler snapshot mixed two copies of its headers](lessons/partial-source-snapshot-mixed-headers.md) — Capturing the enclosing compiler tree repaired relative includes that mixed archived and live definitions.
- [A retained encoder loaded an older shared library](lessons/frozen-tool-shared-library-drift.md) — The executable alone did not retain the patched BTF encoder implementation.
- [A patch command skipped the ignored private source tree](lessons/patch-ignored-source-snapshot.md) — Successful invocation did not modify the encoder or kernel fixture source.
- [The persistent vmlinux no longer matched the saved image](lessons/changed-vmlinux.md) — A changed ELF could not redefine the canonical function denominator.
- [One process OOM killed the whole Workspace](lessons/workspace-group-oom.md) — cgroup group-kill policy enlarged the impact of competing compiler jobs.
- [A guest memory panic did not increment the host OOM counter](lessons/guest-memory-without-host-oom.md) — QEMU returned zero after incomplete stock output and a guest memory deadlock; host counters stayed unchanged.
- [Completed-record compression reduced stock-guest transport time](lessons/result-transport-compression.md) — Six real KVM transfers preserved all loader records; scoped gzip/zstd medians were 14.84/6.89 seconds, with whole-rerun timing pending.
- [Raising the virtual UART clock did not speed up result transport](lessons/uart-clock-transport-control.md) — Exact KVM payload transfers slowed in the higher-clock control; automatic serial routing first produced only monitor output.
- [Deleting the devcontainer broke the Workspace bootstrap](lessons/workspace-dev-image.md) — Repository cleanup removed an external Workspace configuration dependency.
- [Shared disk filled with duplicate inputs and raw runs](lessons/disk-pressure.md) — Canonical copies and small-file overhead exhausted the 125 GB volume.
- [Repinning copied a retained library onto itself](lessons/same-library-copy.md) — SameFileError stopped orchestration before the intended measurement.
- [Kernel wording triggered an agent-session risk flag](lessons/agent-session-wording.md) — The recorded tooling interruption required clearer compiler and OS descriptions.
- [Reused output directories retained an obsolete optional report](lessons/stale-output-files.md) — Absent input left old candidate-opcodes.tsv looking current.
- [Missing assertion command](lessons/missing-check-command.md) — A search execution error cannot stand for absence of a forbidden pattern.
- [Unwired compiler differentials](lessons/unwired-regression-tests.md) — Aggregate success only covers tests actually built and invoked.
- [TSV output corrupted original assembly fields](lessons/report-field-quoting.md) — Tabs, newlines and quotes needed byte-preserving quoting.
- [BTF diagnostics entered the numeric operation-ID table](lessons/stderr-contaminated-data-table.md) — Keep raw diagnostics separate from machine-readable compiler input.
- [Archiving runners can break repository lookup](lessons/archive-relocation.md) — Relocation changed the meaning of fixed-depth repository lookup.
- [Reusing an info result requested unowned output buffers](lessons/jit-info-buffer-query.md) — Size-query counts and lengths remained active without matching caller-owned arrays.
- [A byte counter counted one machine operation twice](lessons/overlapping-jit-sequence-counts.md) — Consume complete overlapping JIT sequences so a prefixed instruction or recipe is not counted twice.
- [An operand-free mnemonic made a multiline parser skip the next instruction](lessons/px2-disassembly-operandless-lines.md) — A line-local recount repaired push totals from retained JIT bytes while preserving the original executed report and failure.
- [Private ioctl numbers must not collide with VFS commands](lessons/prototype-module-toolchain.md) — The literal ioctl command collided with a common VFS ioctl handled before the private module.
- [Native probe modules must use the test kernel compiler](lessons/px1-module-compiler.md) — Kbuild supplied flags from the GCC-built test kernel that Clang did not accept.
- [A BPF section name can collide with a global symbol](lessons/px2-bpf-license-symbol.md) — The assembler saw the section and global variable under the same symbol name.
- [A detached wait entry’s poisoned links were not membership evidence](lessons/detached-wait-membership.md) — list_empty on a deleted entry was an invalid queue-membership check.
- [A halted Linux guest did not exit QEMU](lessons/kvm-halt-marker.md) — Completed serial evidence had to be distinguished from a live emulator process.
- [Guest BTF discovery depended on mounting sysfs](lessons/px2-guest-btf-sysfs.md) — The image contained BTF, but the minimal guest did not expose its sysfs path.
- [An incremental image retained an earlier test-context layout](lessons/px2-context-image-rebuild.md) — The source described 56 bytes while the built guest context still contained 32 bytes.
- [A remembered MSR helper name did not match the configured header](lessons/msr-safe-helper-name.md) — The first native control failed to build because the actual header exposed rdmsrq_safe.
- [Isolated test snapshots omitted runtime dependencies](lessons/test-snapshot-runtime-fixtures.md) — Isolated functions and C++ include snapshots missed runtime globals or fixture files.
- [A declaration placed at its own checked use hid the real bug](lessons/dominance-self-use-control.md) — An unrelated LLVM value-availability refusal prevented a compiler control from exercising the intended omission.
- [Importing the CLI module duplicated its live orchestration state](lessons/python-main-module-state.md) — A second run-module instance had no active cache, so queued replay was silently skipped.
- [Reloading the runner kept its imported cache policy old](lessons/runner-reload-kept-old-cache-policy.md) — Correct runner state transfer still used an old imported dependency until the completed-run handoff reloaded it explicitly.
- [A probe’s unsequenced counter update changed its branch target](lessons/probe-backedge-sequencing.md) — Two generated backedges reset the visit counter; the same latent index dependency was removed from the minimal probe.
- [An arena probe cast a map immediate instead of its mapped address](lessons/arena-probe-address-origin.md) — The wrong input address made a coherence failure uninterpretable.
- [A store-only BPF probe still needed a defined return register](lessons/probe-defined-return-register.md) — An unwritten R0 rejected the second arena probe after the first defect was fixed.
- [Compiler progress reached a missing state-map setup](lessons/loader-skipped-state-map.md) — A newly emitted jiffies user failed in guest loading because its component .bss map was absent.
- [The historical component loader required freezing its state map](lessons/component-state-freeze-before-load.md) — Initialized storage still needs the actual consumer’s load contract; historical component policy is not today’s architecture.
- [Clang and llc used different stack-metadata option spellings](lessons/stack-metadata-tool-options.md) — An initial diagnostic failed before measuring frames because it passed the wrong tool option.
- [Callback-field initialization did not initialize wait-entry links](lessons/px1-wait-entry-initialization.md) — The prototype’s wait helper left NULL list links that later detachment dereferenced.
- [Relative artifact paths changed meaning inside workload children](lessons/workload-artifact-path-bases.md) — Bazel, nginx and Spindle setup used artifact paths under a different directory or prefix.
- [Nginx’s default worker owner did not fit the mapped guest filesystem](lessons/nginx-mapped-guest-ownership.md) — Physical validation failed on chown before pathname selection was exercised.
- [The collector looked for direct boot observations at nested depth](lessons/readdir-observation-depth.md) — All guest cells completed but a mistaken optional argument blocked publication.
- [BTF did not imply an fexit attachment site existed](lessons/tracing-btf-without-ftrace-site.md) — BTF did not supply the fexit patch site; paired probes needed saved arguments and matching register layouts.
- [A remaining process-group member did not establish a live Spindle process](lessons/process-group-zombie-completion.md) — The source command finished but a process-group existence check rejected cleanup.
- [A fresh ext4 filesystem was not an empty directory](lessons/ext4-lost-found-cleanup.md) — The cleanup predicate rejected mkfs’s expected lost+found after all workload files were removed.
- [Unmount success was rejected by the wrong mountpoint exit code](lessons/mountpoint-exit-status-contract.md) — The harness expected 1 where util-linux reports 32 for an existing non-mountpoint.
- [A clean Git status produced an empty report file](lessons/clean-status-empty-file.md) — The report required content where file existence was the valid condition.
- [Parsing the guest Makefile eagerly queried source Git](lessons/eager-make-guest-identity.md) — A deferred variable avoided identity lookup until the value was actually needed.
- [A PTY put the VM launcher into a stopped process group](lessons/pty-background-guest-launch.md) — The timeout expired without guest execution because QEMU inherited a controlling terminal.
- [A nested timeout left two completed QEMU guests alive](lessons/nested-timeout-process-group-cleanup.md) — Nested timeout groups require cleanup of the actual owned guest.
- [A queued experiment worker vanished without an exit record](lessons/unrecorded-orchestrator-termination.md) — Durable phase outcomes enabled bounded resume without inventing a stopping cause.
- [A control attempt failed before constructing its guest image](lessons/undiagnosed-initramfs-preparation-failure.md) — A pre-guest initramfs failure remains undiagnosed and cannot become a verifier verdict.
- [The guest root did not provide a writable mountpoint parent](lessons/guest-mountpoint-parent.md) — Both VFS fixtures needed a writable guest parent; relocating scratch preserved ext4 but did not make later failed runs valid.
- [A raw BTF fixture did not tell libbpf its pointer width](lessons/raw-btf-pointer-width-inference.md) — A custom integer name left architecture inference unknown despite a 64-bit host.
- [An L1 image from another configuration had different source layouts](lessons/configured-btf-layout-cohort.md) — Reusing a NET-enabled build for NET-disabled canonical IR produced missing field descriptions.
- [Separate globals did not form the assumed userspace structure](lessons/px2-global-map-layout.md) — Equal map size concealed different ELF offsets for the harness’s fields.
- [Program descriptor publication added a filesystem boot dependency](lessons/bootstrap-file-descriptor-publication.md) — The public loader wrapper reached anonymous-inode publication before that service had initialized.
- [The diagnostic’s native triple disabled a BPF-specific pass](lessons/target-triple-before-specific-pass.md) — Matching pass names did not mean the source unit took the intended lowering path.
- [A scalar diagnostic excluded original narrow arguments](lessons/narrow-scalar-differential-driver.md) — Its width filter blocked execution; the repaired diagnostic also exposed a target already admitted by an earlier rule.
- [The differential runner expects compressed derived units](lessons/derived-unit-compression-format.md) — Raw bitcode failed before KVM; gzip was an input-format requirement.
- [A padding control used a layout the pass had already replaced](lessons/padding-control-target-layout.md) — BPF DataLayout conversion invalidated a custom i16-padding fixture before instruction lifting.


## Process

- [A compiler worker disappeared without a completion event](lessons/worker-lifetime-across-supervisor-command.md) — Detached resume later survived supervisor turns without implementation; process survival, delivery and undiagnosed termination are separate.
- [Historical test-patch and trajectory replay limits](lessons/historical-test-patches-and-trajectories.md) — Missing replay actions, environments, concrete patches and evaluator contracts summarized with their original evidence.
- [A review judged an extension interface as a different research goal](lessons/review-criteria-versus-declared-goal.md) — A review can reject an OS extension interface for failing to be a unique application or an end-to-end acceleration, even though those are different proposed goals.
- [A failed review generator was treated as a weak design direction](lessons/generation-failure-versus-research-evidence.md) — Failure to obtain a generated design review is missing evidence about that direction, rather than evidence that the direction is weak.
- [Bibliography metadata disagreed with the primary sources](lessons/bibliography-metadata-versus-primary-source.md) — A reachable URL or a compiling citation does not establish correct authors, publication identity or support for the cited claim.
- [Run workflow displaced the implementation description](lessons/implementation-description-replaced-by-run-workflow.md) — A description of builds, checks and result storage can occupy the space where a reader needs to understand the actual compiler or kernel mechanism.
- [Undefined design shorthand obscured the actual behavior](lessons/undefined-design-shorthand-obscured-behavior.md) — Internal workload labels and compressed design terms can conceal which operation, object or correctness condition a statement means.
- [A rewrite removed required semantic observations](lessons/rewrite-erased-semantic-obligations.md) — A clearer or shorter document can lose a required behavior or measurement while still retaining its research question and compiling successfully.
- [A writing review lacked its starting baseline](lessons/missing-writing-entry-baseline.md) — A final review cannot reliably detect what a rewrite removed if it has no record of the text at entry.
- [The described action set exceeded the implemented ABI](lessons/design-action-set-outran-implemented-abi.md) — A design can describe useful actions that the current program cannot express.
- [Review findings used the wrong data domain and execution state](lessons/review-data-domain-and-execution-order.md) — A review can report a blocker when it mistakes a mask for a count, a per-boot assertion for an aggregate, or a reused variable’s later value for its earlier state.
- [Renaming an unchanged protocol would reset its attempt history](lessons/renamed-protocol-reset-attempt-budget.md) — A new target or result-family name does not make an unchanged experiment scientifically distinct.
- [Several documents appeared to own the current claims](lessons/competing-current-claim-documents.md) — Old claim bodies and a July tracker recommending a deleted target outlived their current owners.
- [Writing refinement silently narrowed the research goal](lessons/silent-goal-narrowing.md) — A milestone can become a replacement objective when cautious wording and review edits reduce the intended system to the subset already implemented.
- [The parent branch name was not the kernel submodule's ref](lessons/submodule-upstream-ref.md) — Publishing the pinned kernel required its existing upstream rather than the parent's branch name.
- [Existing component interfaces were mistaken for the research gap](lessons/novelty-from-interface-or-execution-format.md) — A typed component interface or a change of execution format does not establish a new live operating-system replacement result.
- [Project prompts stopped already-authorized implementation](lessons/artificial-authorization-stops.md) — A prompt or skill can impose coordinator-only roles, repeated preflights or blanket dirty-tree stops after the operator has authorized useful work.
- [Supervisor activity and retry timing did not track real work](lessons/automation-activity-and-retry.md) — Stale process evidence, threshold equality and an observation-based retry clock could obstruct authorized continuation.
- [Archiving a document removed a live orchestration input](lessons/cleanup-external-document-consumers.md) — Document cleanup can break a tool that still expects a canonical path.
- [Regenerating a shared index removed concurrent lessons](lessons/shared-document-rewrite-lost-entries.md) — A stale scratch catalog erased another lane’s index entries despite retaining the lesson files.
- [Pilots and documents displaced the whole-image compiler](lessons/whole-image-course-correction.md) — Local closures and extensive design work provided little whole-kernel progress.
- [Adding kernel views before the core was admitted](lessons/scope-before-core.md) — Per-process kernel design widened scope before shared kernel dependencies compiled.
- [Splitting an idiom’s design and implementation delayed correction](lessons/split-idiom-ownership.md) — Per-CPU design and code needed one owner able to change both.
- [Competing whole-image batches caused memory pressure](lessons/duplicate-image-batches.md) — Independent full runs duplicated parsing and guests on the shared host.
- [Testing rules with no expected admission gain](lessons/zero-gain-probes.md) — A plausible idiom fix could not move functions with other unresolved barriers.
- [New rules accumulated while old admissions regressed](lessons/regressions-before-new-rules.md) — Broad pass cleanup and changed contracts could invalidate formerly admitted bodies.
- [A successful retry inherited the failed base verdict](lessons/retry-selection-coverage-consistency.md) — Select and describe the actual admitted retry, including when the original root failed compilation.
- [Removing an architecture required removing its consumers](lessons/transitional-removal.md) — Retired recipes and adapters could restore deleted transitional mechanisms.
- [Checks without a safety property obstructed delivery](lessons/unnecessary-admission-gates.md) — Retired claim gates, signatures and byte-distinct role checks exceeded their properties; dry-run cleanup was not a guest result.
- [Concurrent Git operations needed explicit-path commits and retries](lessons/shared-checkout-commits.md) — Index locks and remote ref races occurred during this documentation lane.
- [Adding timing overflowed the compact cause-ranked report](lessons/report-timing-page-budget.md) — Appending another section exceeded the existing one-page publication limit.
- [A repeated report appended an inherited timing as another current result](lessons/repeated-report-inherited-timing.md) — Repeated formatting must replace the generated annotation while preserving prior raw timing and distinguishing a queued replay from a measurement.
