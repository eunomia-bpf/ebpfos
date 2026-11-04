# Compact private calls while retaining181 linked entries

**Functions linked in place:181 together, unchanged:kernel/sched140 and41
across other modules.** Canonical BusyBox membership remains49/1,012; individual
execution hits and source-level differentials remain unmeasured. This step
removes measured-in-code argument setup, without a new timing study. All per-call
median/tail cells remain unavailable. [Module counts](../../archive/experiments/rt-live/private-arguments-data/modules.csv),
[all181 functions/cost cells](../../archive/experiments/rt-live/private-arguments-data/functions.csv),
[root instruction comparisons](../../archive/experiments/rt-live/private-arguments-data/root-code.csv).

Raw: `results/rt-private-args-20261016-01/`; extract with
`python3 experiments/rt-live/private_arguments_review.py --run RAW --out EXTRACTS`.
This is a scoped recompilation of the preceding181 linked artifacts. There is
no new WK admission, whole-image batch, native kernel rebuild, KOperation,
verifier rule or budget change. The preceding L1 image and real global/per-CPU
bindings remain. Its historical2,048-subprogram configuration is unchanged;
these runs do not establish upstream256-budget admission.

The preceding [code audit](register-analysis.md) shows four scalar register
clears before each generated read-helper call. The helper's first pointer is
used; its other four scalar formals have no uses. Inlining the actual read
previously lost verified pointer provenance. This step preserves those helper
calls, pointer formals, checks and reads while shortening their private ABI.
The ordinary caller still executes one native-entry JMP directly into stock
JIT machine code. The manager and load driver remain outside source calls.
No per-call lock, atomic, lookup, ticket, version check or counter is added.

`private_arguments.cpp` works on closed linkonce-ODR definitions whose uses
are exact direct calls. It preserves selected exports, ordinary strong
interfaces, address-taken functions, variadic/musttail/bundled calls, pointer
tails and functions carrying custom source/authority metadata. It removes only
an unused trailing sequence of integer formals. LLVM CloneFunction preserves
the implementation while the C++ pass updates direct calls, parameter
attributes, debug prototype and retained formal descriptions. The dropped
arguments have no IR uses; the clone mapping introduces no executable poison.
The source return, pointer positions, call convention and remaining attributes
stay intact. No native or published source prototype is shortened.

The common entry-tool build installs `private-arguments`. `component.py` finds
it alongside `entry-abi` or accepts a global `--private-arguments` tool path.
It runs after C export and before publication contracts, the existing closure
and undefined-operand audit, emission and native-entry checks. The same WK
member list protects the exports; no Linux function names or per-function
configuration occur in the pass.

Across181 previously verified artifacts, **10 programs change**, with17 copied
helper definitions (not17 Linux functions),68 removed formal slots and35
source helper-call sites. All181 source field-authority tables remain equal.
[Preparation](../../archive/experiments/rt-live/private-arguments-data/preparation.csv),
[helper instances](../../archive/experiments/rt-live/private-arguments-data/helpers.csv).
Eight compiler controls protect exported/source interfaces, escaping addresses,
used arguments and pointer tails, and check idempotence. A writer fixture's
4,097 separate native before/after return-and-memory records match.
[Controls](../../archive/experiments/rt-live/private-arguments-data/controls.csv). These are host diagnostics,
not Linux function differentials or a proof over all arguments.

The actual old/new KVM JIT dumps remove **140 scalar-register zeroing
instructions at35 static call sites**, four per call. This is a sum of static
sites, not140 instructions removed on every invocation. Each of17 helper
machine-code bodies is byte-identical; no load, NULL/probe guard, trap or source
memory effect is deleted. [Byte comparisons](../../archive/experiments/rt-live/private-arguments-data/helper-code-controls.csv).
The two scheduler roots change `group_balance_cpu`37→29 instructions
(106→88 bytes) and `sd_degenerate`61→45 (185→149). The largest other root,
`is_mergeable_anon_vma`, changes169→117 (501→380). Register allocation exchanges
r14/r15 in seven retained instructions there, and branch displacements follow
layout changes; these are listed separately from deleted zeroings.
[All root/helper instructions](../../archive/experiments/rt-live/private-arguments-data/jit-instructions.csv),
[sequence differences](../../archive/experiments/rt-live/private-arguments-data/instruction-diffs.csv),
[function counts](../../archive/experiments/rt-live/private-arguments-data/code-counts.csv),
[resolved helper calls](../../archive/experiments/rt-live/private-arguments-data/calls.csv).

The native Linux ELF is independently disassembled for all10 changed roots:
205 instructions total. The retained native caller scan checks E8/E9 targets
and confirms instruction alignment within each owning function. It finds12
static native call/tail-jump edges, including two to `sd_degenerate`; four
roots, including `group_balance_cpu`, have no confirmed direct edge.
[Native instructions](../../archive/experiments/rt-live/private-arguments-data/native-instructions.csv),
[caller edges](../../archive/experiments/rt-live/private-arguments-data/native-callers.csv). Raw includes whole
caller disassemblies. These are possible native caller paths, not recorded
execution hits. Installed entry bytes prove the JMP into the queried JIT
export; the per-root JIT exports retain the helper portion of the path.
Indirect/address-taken calls and native inlined copies remain separate issues.

Frames/save-restore, argument/pointer moves, actual read helpers, source NULL
checks and stock JIT probe-memory guards remain extra work relative to native
Linux. For example, the native `group_balance_cpu` body has10 instructions;
the new JIT root still has29 plus two22-instruction helper bodies. This is a
static code comparison, not a dynamic instruction count or nanosecond cost.
Eliminating the checked helper needs the missing verified object/loaded-pointer
relationship, as the prior rejection demonstrated. No arbitrary pointer bits,
trusted facts or layout assumptions are introduced here. The few-nanosecond
performance target is unestablished.

Three primary four-vCPU/2GB KVM guests run separate native Linux, the compacted
181-entry set and forced workload failure. One publication journal binds all181
at once; both independently loaded versions update, and all181 native prefixes
restore. The positive arm completes22 BusyBox blocks, including two begun after
full-cohort/version validation. The failure arm completes18 matching blocks,
then kills the workload and restores181; its259-byte partial tail gets no
complete-block credit. All complete bodies match two separate native blocks:
CPU hotplug, eight RR workers, nine interval checks, file/console/process/signal
work. Each compiled arm passes905 actual entry-byte/target observations and
loads all181 without a refusal. [Arms](../../archive/experiments/rt-live/private-arguments-data/arms.csv),
[workload](../../archive/experiments/rt-live/private-arguments-data/workload.csv), [progress](../../archive/experiments/rt-live/private-arguments-data/progress.csv),
[journals](../../archive/experiments/rt-live/private-arguments-data/journals.csv), [entry bytes](../../archive/experiments/rt-live/private-arguments-data/entry-bytes.csv),
[JIT extents](../../archive/experiments/rt-live/private-arguments-data/jit-roots.csv).

The normal compiler-path check rebuilds eight changed BusyBox roots from the
still-retained WK source archive. The older scheduler source archive has been
retired; its initial missing-input diagnostic is retained, and no replacement
source or new WK verdict is invented. Both scheduler programs are transformed
from the exact previously verified final IR in the primary arm. For the eight
regenerated programs, code sections and field tables equal the primary inputs;
full ELFs differ in BTF/debug/symbol metadata, and one load-fixture map extent
also differs. [Full-object comparison](../../archive/experiments/rt-live/private-arguments-data/product-controls.csv),
[section differences](../../archive/experiments/rt-live/private-arguments-data/product-sections.csv). Two further
KVM guests therefore load the actual regenerated objects with the other173,
keeping181 linked together. They complete21/23 matching blocks and restore181
on normal/forced exits; partial failure tail362 bytes. Together the four
compiled arms pass3,620 byte checks with zero controller errors/kernel faults.
The installed four-tool suite also rebuilds, and its group bitcode equals the
standalone tool output. None of these checks changes the call-cost claim.

Initial host diagnostics are preserved: JSON was first sent to std::ostream
instead of LLVM's output stream; a dependent diagnostic then sees no binary.
The first control omitted a call debug location and LLVM discarded its invalid
debug information, correctly preventing compaction. Fixing the fixture yields
the eight controls above. An initial CSV extraction has a duplicate dictionary
keyword; the corrected deterministic extraction passes. None receives execution
credit. No guest in this step fails. Entry rollback remains distinct from source
effect reversal and physical code retirement; old graphs stay resident for
suspended frames as before.

Publication's first post-commit formatting check finds trailing display spaces
in normalized zero-operand instruction strings and stops that publisher before
push. `a282707af` normalizes those CSV fields without changing raw bytes,
instruction counts or KVM outcomes; the feature commit stays in shared history.
After both commits are pushed, retire **319,886,020 logical bytes** of completed
guest/preparation/diagnostic builds and the preceding published BusyBox raw.
[Retirement](../../archive/experiments/rt-live/private-arguments-data/retirement.csv). Keep the181-entry
`compact/current-functions.json` artifacts (two scheduler and eight regenerated
BusyBox changes plus171 unchanged), current code evidence and the small prior
poison/source handoff under this raw run's `prior-poison/`. Only two RT build
roots remain; the shared SDK/provider and native image remain available.

After the [scheduler arrival step](arrivals-analysis.md) is pushed, the remaining
raw directory for this step is retired; its committed CSV evidence remains.
The source/fault handoff is retained at
`results/rt-provider-closure-20261016-01/prior-poison/`, and complete native
caller dumps at that run's `prior-native-callers/`. The successor also retains
actual old/new JIT dumps from one running guest and the current182 artifacts.
Its [retirement record](../../archive/experiments/rt-live/arrivals-data/retirement.csv) includes this removal.
The later [provider retirement](../../archive/experiments/rt-live/provider-data/retirement.csv) moves the small
handoff and distinct-version code forward again before retiring arrival raw.
