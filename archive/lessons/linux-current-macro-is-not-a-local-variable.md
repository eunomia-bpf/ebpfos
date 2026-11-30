# Linux's current macro cannot name a local variable

Linux headers expand macros before C parsing. A local name that looks harmless
in an isolated fixture can turn into a different declaration and prevent the
intended native oracle from building.

## What happened

On 2026-10-10 [74d3b711c](https://github.com/eunomia-bpf/ebpfos/commit/74d3b711c8f2802bc9dcc1cc3b365ba6f3f138e1)
recorded the first host build of the
[memory-exchange prototype](../../experiments/proto/archive/native-abi/xchg-memory-implicit-lock/analysis.md)
used `current` for its local chain cursor. Linux's x86 header defines
`current` as `get_current()`, so the declaration became a conflicting
function declaration and cursor assignments were no longer lvalues. GCC
reported four errors, starting with a strict-prototype error and a conflict
with the existing task-pointer accessor. No module or KVM execution was
produced by that attempt.

The source was corrected to use `chain_value`; the separately recorded final
attempt built and ran the native control. [Both attempts and CSV](../../experiments/proto/archive/native-abi/xchg-memory-implicit-lock/analysis.md).

## Root cause

Kernel headers bring macro
names into every included translation unit; an ordinary-looking local name
can therefore change the parsed program. Inspect the actual macro expansion
when diagnostics describe a function declaration that the source never
intended. This is a host C toolchain fact, independent of verifier behavior.

## Options and trade-offs

Renaming this fixture-local cursor preserves its meaning and Linux's task
accessor at minimal effort; no runtime cost was measured. Undefining `current`
can alter later source that expects that accessor. Editing Linux to avoid the
macro would change the unmodified compiler input. The compiler must process
the actual configured headers and preprocessing context. This fits source
fidelity in the design; none of these choices supplies BPF pointer authority
or changes stock admission. The alternatives are inferred engineering choices,
not separately measured builds.

## Decision and rule location

The prototype uses `chain_value` in its [native module](../../experiments/proto/archive/native-abi/xchg-memory-implicit-lock/probe.c).
[Design Compilation](../../docs/design.md) owns actual source/header context;
[AGENTS.md Execution evidence](../../AGENTS.md) separates a failed host build
from a real KVM result. No new naming rule is needed.

The README analyzes `results/px3-xchg-memory-implicit-lock-20261010-01/`
and the subsequent run. Its
[adjacent CSV](../../experiments/proto/archive/native-abi/xchg-memory-implicit-lock/measurements.csv)
retains all four original error notices and the failed make command. Raw
retains the compressed original C/runner/Makefile, build log, commands and
frozen source headers. The defining header is
[asm/current.h](../../kernel/arch/x86/include/asm/current.h), also preserved
at the build's frozen `b809cfaaf37b` revision in the raw header archive.

## Notice it early

Inspect preprocessing when diagnostics describe a declaration absent from the
intended source. Build against the real kernel headers before scheduling the
guest, and retain the failed attempt separately from successful execution.
[Four original diagnostics](../../experiments/proto/archive/native-abi/xchg-memory-implicit-lock/measurements.csv).

## Related lessons

[Memory exchange atomicity](memory-xchg-is-atomic-without-lock-prefix.md),
[actual module compiler](px1-module-compiler.md),
[configured machine features](configured-machine-features.md).

## Another header collision: a private barrier function

The [exit-RCU prototype](../../experiments/proto/archive/runtime/exit-rcu-descendants/analysis.md)
repeats the same preprocessing trap with a function name: `barrier(void)`
collides with Linux's function-like `barrier()` macro in `compiler.h`.
The first native Kbuild emits five error notices and exits through make
status 2; no guest runs. Renaming only the private helper and three calls
to `drain_barrier` preserves Linux's actual macro and source context.
The subsequent KVM guest passes 36 cases and 84 callbacks. Raw
`results/px1-exit-rcu-descendants-20261010a/` retains the original source,
build log, failure metadata and runner traceback; the successful guest is
`results/px1-exit-rcu-descendants-20261010b/`. The adjacent
[50-record CSV](../../experiments/proto/archive/runtime/exit-rcu-descendants/measurements.csv)
keeps the complete diagnostics separate from execution results. This
recurrence adds no naming rule or verifier claim.

## Private tree membership mask, 2026-10-11

The [red-black reuse prototype](../../experiments/proto/archive/typed-memory/rb-node-reuse-phases/analysis.md)
repeats the exact `current` collision for a private integer membership mask.
Its first native Kbuild reports a strict-prototype error, initialization of
`get_current` as a variable and a non-lvalue assignment; make returns 2 before
KVM. Renaming the fixture-local mask to `live_mask`, retaining Linux's macro,
builds successfully. The following one-vCPU native KVM run passes 732 cases
and 2,928 tree checks. This repair changes no source helper or verifier rule.
[Attempt CSV](../../experiments/proto/archive/typed-memory/rb-node-reuse-phases/attempts.csv), raw
`results/proto-rb-node-reuse-phases-20261011/module-build.log.gz` and
`corrected/`; both attempted source snapshots remain compressed.
