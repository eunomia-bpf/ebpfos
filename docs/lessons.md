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

## Verification model

- [L1/L2/L3 compatibility layers changed the proof goal](lessons/compatibility-layering.md) — Arena-isolated compatibility components preserved an intermediate architecture rather than typed static safety.
- [Runtime fallback did not supply static admission](lessons/native-fallback.md) — Checked entry and native fallback transferred unresolved compiler obligations to execution.

## Components and switching

- [Donor publication did not establish a zero-C kernel](lessons/zero-c-donor-handoff.md) — Root publication and bounded continuation left hardware and compiler dependencies open.
- [Native imports made compilation appear closure-complete](lessons/native-imports.md) — Registered native callees and D_L accounting measured a transitional route rather than an eBPF kernel.
- [Native entries and argument slots solved the wrong ABI](lessons/native-caller-bridges.md) — Native marshalling machinery did not establish compiled component callers.
- [Tracing and ops-table hooks were not a general replacement runtime](lessons/substitution-hooks.md) — ftrace, fentry, freplace and struct_ops had distinct context and lifetime limits.
- [Redirecting methods did not transfer a live object](lessons/live-object-ownership.md) — Bounded live-file results and hook demos needed honest ownership limits.
- [Per-call staging changed shared-object semantics](lessons/copy-in-staging.md) — Copy-in and delayed writeback obscured aliasing, partial effects and concurrent visibility.
