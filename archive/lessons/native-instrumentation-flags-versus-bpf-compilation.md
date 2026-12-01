# Native instrumentation flags needed treatment before BPF compilation

A saved native Kbuild command contains both the source's compilation environment and choices for native machine code. Passing it through a BPF front end requires distinguishing those roles. The August 22 source-component parser added an explicit classification for three native function-tracing flags; its bounded parser fixture showed the intended argument transformation, not equivalence of Linux tracing or accepted compiled Linux. [Repair](https://github.com/eunomia-bpf/ebpfos/commit/0468b1bf58d3e2325924ecb3560b402d7d545f80).

## What happened

The [October 20 WK clean-native evaluations/CSV](../experiments/eval/witnessed-pure-20261020/analysis.md)
find the same backend distinction in an oracle: inherited `fentry-call` emits
`__fentry__` calls when canonical kernel IR is rebuilt as userspace code,
while BPF omits them. Relocations exposed 18 such calls in the scalar oracle.
Removing that native profiling attribute changes no source IR instructions;
24/24 scalar BPF objects remain byte-identical. Real KVM reruns use zero-entry-probe
native objects; earlier prices remain explicitly instrumented diagnostics.

The [October 12 skipped-interval prototype/CSVs](../experiments/proto/archive/loops/percpu-zero-area-verified-steps/analysis.md)
omitted the kernel's `-fms-extensions` from a focused Clang source compile.
Four header errors report missing anonymous structure members and a failed
layout assertion. Restoring the language flag compiles unchanged Linux source;
the configured preprocessed input is then frozen for the measured extraction.
Raw `results/proto-percpu-zero-area-20261012-preflight/` retains both compiler
returns. This is a source parsing requirement, not a native instrumentation
option, BPF rejection or verifier repair.

On 2026-08-22, [0468b1bf](https://github.com/eunomia-bpf/ebpfos/commit/0468b1bf58d3e2325924ecb3560b402d7d545f80) added `-mrecord-mcount`, `-mfentry` and `-pg` to `parse_saved_command`'s recognized native-code-generation/diagnostic prefixes. The [complete parser version](https://github.com/eunomia-bpf/ebpfos/blob/0468b1bf58d3e2325924ecb3560b402d7d545f80/tools/component-gen/source_component.py) preserves include paths, preprocessor definitions/undefinitions, language mode and its listed semantic flags, translates `-m64` to an x86 source definition, and separately handles its own output path/mode. The unclassified-option branch raises an error. Source inference: the three newly classified strings previously reached that branch; the commit supplies no original error log or failing guest run.

The new [whole host fixture](https://github.com/eunomia-bpf/ebpfos/blob/0468b1bf58d3e2325924ecb3560b402d7d545f80/tests/source-component/test_saved_command.py) synthesizes a GCC saved command containing all three flags, checks the retained arguments and their recorded classification, and requires `-munknown-instrumentation` to remain rejected. The [whole check script](https://github.com/eunomia-bpf/ebpfos/blob/0468b1bf58d3e2325924ecb3560b402d7d545f80/tests/source-component/check.sh) invokes that fixture. No retained output is named by the repair, and this workstream did not run it. The pinned [kernel Makefile](https://github.com/eunomia-bpf/ebpfos-linux/blob/94b993bb3b098d4761715ddb5c342c82383947b2/Makefile) places `-pg`, and conditionally the other two flags, in `CC_FLAGS_FTRACE` under function-tracer configuration. Their classification is therefore a real native-build concern, rather than an invented invalid flag.

The [contemporary design](https://github.com/eunomia-bpf/ebpfos/blob/0468b1bf58d3e2325924ecb3560b402d7d545f80/docs/design.md) still used transitional native/BPF providers. The parser repair establishes no closure, stock-verifier verdict or zero-native completion for that system.

## Root cause

The parser treated a known native build option as an unknown source-compilation requirement until the classification was added. Compatibility and source behavior are different questions: the fixture tests the former argument transformation for its synthetic input. Inference from the kernel's function-tracer flags: dropping instrumentation flags does not by itself establish preservation of the instrumentation behavior they requested. The source and fixture neither demonstrate a lost tracing event nor prove that all native-code-generation prefixes are safe to omit. [Parser repair](https://github.com/eunomia-bpf/ebpfos/commit/0468b1bf58d3e2325924ecb3560b402d7d545f80), [configured flag producer](https://github.com/eunomia-bpf/ebpfos-linux/blob/94b993bb3b098d4761715ddb5c342c82383947b2/Makefile).

## Options and trade-offs

Explicit classification allowed these saved commands to reach the historical BPF compilation path at modest parser/fixture effort. Rejecting unknown flags made unsupported input visible but limited coverage. Ignoring every unfamiliar flag would reduce compatibility work while leaving the source environment and effects unexamined. The fixture contains one unknown option, so it is not a proof of the parser's whole prefix classification. Keeping the configured native front end and lowering its resulting IR/assembly preserves more of the actual input but requires compiler support for those instructions and effects; [today's compilation design](../../docs/design.md) selects that broader work. Native probes instead need their image's compatible toolchain, as [the module-compiler lesson](px1-module-compiler.md) records. None of these choices changes stock-verifier budgets or establishes runtime performance; the August patch records no timing measurement.

## Decision and rule location

The historical parser adopted the three classifications and retained unknown-option rejection. Its source-component route is retired; the choices are evidence about a compiler input boundary, not a current permission to discard tracing. [Design Compilation and Linux fidelity](../../docs/design.md) own the configured source environment and complete source effects; [CONTRIBUTING.md](../../CONTRIBUTING.md) owns honest compiler identities and stock semantics. Complete faithful lowering remains open in [implementation](../../docs/implementation.md).

## Notice it early

For an unsupported flag, inspect its producer and the full saved command before changing Linux source or deleting flags broadly. Distinguish source definitions, target code generation and requested effects, then state which transformation the host fixture actually exercises. The [August parser fixture](https://github.com/eunomia-bpf/ebpfos/blob/0468b1bf58d3e2325924ecb3560b402d7d545f80/tests/source-component/test_saved_command.py) establishes argument selection, not tracing execution.
