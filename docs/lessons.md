# Lessons

One file per trap or learned fact. Read after [the design](design.md) and [the implementation plan](implementation.md). Each file records evidence, inferred causes, design trade-offs and the location of the current rule. Raw results paths identify historical artifacts; their presence today is not assumed.

Add a new finding with its implementation commit; update the existing lesson when the same trap recurs. Rules remain in AGENTS.md, design.md or implementation.md; detailed idiom arguments remain in docs/idioms/. The [history review](history/2026-10-10-lessons-review.md) records review scope and coverage.
## Process

- [Pilots and documents displaced the whole-image compiler](lessons/whole-image-course-correction.md) — Local closures and extensive design work provided little whole-kernel progress.
- [Adding kernel views before the core was admitted](lessons/scope-before-core.md) — Per-process kernel design widened scope before shared kernel dependencies compiled.
- [Splitting an idiom’s design and implementation delayed correction](lessons/split-idiom-ownership.md) — Per-CPU design and code needed one owner able to change both.
- [Competing whole-image batches caused memory pressure](lessons/duplicate-image-batches.md) — Independent full runs duplicated parsing and guests on the shared host.
- [Testing rules with no expected admission gain](lessons/zero-gain-probes.md) — A plausible idiom fix could not move functions with other unresolved barriers.
- [New rules accumulated while old admissions regressed](lessons/regressions-before-new-rules.md) — Broad pass cleanup and changed contracts could invalidate formerly admitted bodies.
- [Removing an architecture required removing its consumers](lessons/transitional-removal.md) — Retired recipes and adapters could restore deleted transitional mechanisms.

## Compilation and lifting

- [Moving the verifier frontier did not compile Linux](lessons/successor-verifier-frontier.md) — The execve successor accumulated bytecode repairs and verifier changes without passing BusyBox.
- [Product generators reappeared after removal](lessons/product-generators.md) — Python and regex code generation needed replacement by LLVM and BTF compiler passes.
- [Assembly spelling is not an instruction semantics](lessons/exact-text-assembly.md) — Exact-text rules gave tiny gains and failed to cover operand, flag and section behavior.
- [Whole closures hid local compiler progress](lessons/per-function-compilation.md) — Per-function units expose failures while complete callee closure remains a separate requirement.
- [Separate census and execution pipelines produced incomparable counts](lessons/two-pipelines.md) — One compiler path needed to carry the same source object through measurement.
- [Per-message fixes did not generalize Linux idioms](lessons/idiom-census-before-patches.md) — Generic designs must distinguish candidate patterns from actual failure causes.
- [Static-call trampolines are mutable bindings](lessons/static-call-bindings.md) — Decoding an initial trampoline target did not close Linux’s runtime target set.
- [LLVM callx was not stock-verifier input](lessons/indirect-callx.md) — Function-pointer calls require a closed, typed dispatch before BPF code generation.
- [Native call ABIs exceeded BPF registers and return forms](lessons/bpf-call-abi.md) — Wide arguments and aggregate returns needed generic compiler lowering.
- [Unlifted x86 constraints reached LLVM BPF](lessons/assembly-backend-residue.md) — Register and condition-code errors were lifting failures, not verifier rejections.
- [LLVM 18 BPF did not emit a plain fence](lessons/llvm-fence.md) — A memory-ordering operation cannot be discarded to get code generation.

## Verification model

- [L1/L2/L3 compatibility layers changed the proof goal](lessons/compatibility-layering.md) — Arena-isolated compatibility components preserved an intermediate architecture rather than typed static safety.
- [Runtime fallback did not supply static admission](lessons/native-fallback.md) — Checked entry and native fallback transferred unresolved compiler obligations to execution.
- [Per-variable CPU arrays changed Linux addresses](lessons/percpu-instance-arrays.md) — A verifier-friendly representation broke the in-place per-CPU design.
- [BTF did not accept a pointer to a DATASEC](lessons/btf-datasec-pointer.md) — The per-CPU extent loaded, but its proposed producer prototype failed BTF validation.
- [this_cpu_off was a delta, not a typed section base](lessons/percpu-delta.md) — A read-only slot and scalar relocation value could not grant section access.
- [Memory bytes did not retain pointer provenance](lessons/loaded-pointer-is-scalar.md) — Loading an address word through PTR_TO_MEM yielded a scalar.
- [Repeated narrow contracts signaled a memory-model gap](lessons/typed-memory-model.md) — Per-pattern field and pointer rules could not replace one coherent typed-object contract.
- [Arena acceptance did not prove object memory safety](lessons/arena-confinement.md) — Confinement and successful casts left type, lifetime and fault semantics unresolved.
- [An arena free call returned without freeing the intended page](lessons/arena-free-representation.md) — Address-space conversion changed the value consumed by the allocator.

## Components and switching

- [Donor publication did not establish a zero-C kernel](lessons/zero-c-donor-handoff.md) — Root publication and bounded continuation left hardware and compiler dependencies open.
- [Native imports made compilation appear closure-complete](lessons/native-imports.md) — Registered native callees and D_L accounting measured a transitional route rather than an eBPF kernel.
- [Native entries and argument slots solved the wrong ABI](lessons/native-caller-bridges.md) — Native marshalling machinery did not establish compiled component callers.
- [Tracing and ops-table hooks were not a general replacement runtime](lessons/substitution-hooks.md) — ftrace, fentry, freplace and struct_ops had distinct context and lifetime limits.
- [Redirecting methods did not transfer a live object](lessons/live-object-ownership.md) — Bounded live-file results and hook demos needed honest ownership limits.
- [Per-call staging changed shared-object semantics](lessons/copy-in-staging.md) — Copy-in and delayed writeback obscured aliasing, partial effects and concurrent visibility.
