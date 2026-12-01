# Emitting frequently called bodies did not make their JIT cost measurable

A small emitted BPF body is not an executable kernel function when its real callees are missing. Instruction counts cannot supply the JIT/native cycle comparison requested for an unavailable closure.

## What happened

On 2026-10-10 [f24d234c](https://github.com/eunomia-bpf/ebpfos/commit/f24d234c) ranked twenty functions from the retained native trace, compiled their actual canonical bodies with saved LLVM 18.1.3 passes, and offered the seven emitted objects to canonical stock `2d3e88d9f` in KVM. Twelve failed assembly lowering and one failed LLVM opcode 22. All seven objects stopped at unresolved real callees before verifier invocation: zero complete loads, zero named admissions, zero timing comparisons. See [the report](../experiments/proto/archive/performance/hot-twenty-admission/README.md) and compressed logs/rows in `results/proto-hot-twenty-admission-20261010/`. The native trace remained at its canonical path; there was no new workload execution or whole-image batch.

## Root cause

The requested measurement depended on compilation and complete linking, which were not yet available. Inference: extending the successful scalar code-quality control to these kernel bodies without checking their closures would mistake emission for executable coverage.

## Options and trade-offs

Counting emitted instructions is a useful structural diagnostic but cannot measure unavailable execution. Native-only timing cannot provide the absent JIT cost; replacing missing callees with stubs changes Linux semantics. Reporting the blocked measurement and its actual dependencies is honest and cheap; completing generic compilation and real linking costs more work but preserves P1/P4 and makes P6 measurable. Stock admission remains unchanged. Focused controls can explain code quality within their stated scope, not predict whole-kernel performance.

## Decision and rule location

[Design Measurement and Performance](../../docs/design.md) separate compilation, named admission, closure completion and execution. [CONTRIBUTING.md](../../CONTRIBUTING.md) owns honest raw failures; the [whole-image plan](../../docs/implementation.md) supplies the order of work.

## Notice it early

Before scheduling timing, link every real dependency and record whether failure occurred before verifier invocation. Keep instruction counts, named checks, complete loads and executed cycle samples in separate columns.

## Related lessons

[global verification attribution](global-verification-attribution.md), [source less admissions](source-less-admissions.md), [zero gain probes](zero-gain-probes.md).

## Retained object-only archives

The data review found `results/i-codegen-objects-20261006.tar.gz` containing 814 regular object files and no invocation, verdict or guest logs. Reading only their 20-byte ELF prefixes classified all 814 as ELF64, machine 247 (BPF), type 1 (relocatable). This records the stored artifacts and their target format, not their compiler version, real-call closure, admission or execution. The data reader extracts file/byte/extension counts and ELF header counts without installing objects or copying canonical inputs. Its later analysis preserves the missing-log scope explicitly. The same distinction between emitted artifacts and executable closures applies; no new guest experiment was run.
