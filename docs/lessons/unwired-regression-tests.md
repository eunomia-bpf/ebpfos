# A passing aggregate omitted landed compiler differentials

An aggregate test runner can pass while never executing existing tests for the compiler changes it claims to cover. Tracked fixtures and successful standalone runs do not establish aggregate coverage.

## What happened

On 2026-10-03 [0abbe909](https://github.com/eunomia-bpf/ebpfos/commit/0abbe909) found that the section suite checked metadata stripping but never invoked its existing alternative-instruction selection differential. The runner added `sections/test_alternative.py` so a selected machine alternative could no longer regress outside the aggregate verdict. On 2026-10-04 [6cfa06c1](https://github.com/eunomia-bpf/ebpfos/commit/6cfa06c1) found only the core assembly lifter test wired, leaving fifteen per-opcode differentials outside the aggregate. The repair ran those native-versus-lifted controls plus section/import tests and recorded 19 passing tests. [0366a956](https://github.com/eunomia-bpf/ebpfos/commit/0366a956) then added standalone stack-restore and field-boundary tests, also checking invocation from `/tmp`. On October 5 [88d4e3ff](https://github.com/eunomia-bpf/ebpfos/commit/88d4e3ff) added nine real LLVM/BTF component, route, version and discovery tests whose tracked files had never joined the runner. Later [ea9cf734](https://github.com/eunomia-bpf/ebpfos/commit/ea9cf734) added caller-context, counter and ten entry-root controls, explicitly leaving a test dependent on deleted Python generators unwired until its C++ port. The full commit bodies/diffs retain each invocation and reported `DIFFERENTIALS_PASS`; they identify no separate raw KVM archive for these host aggregate repairs.

## Root cause

Landing a new test and updating the invocation list were separate steps. A success marker described only the runner's actual subset; it could not detect tests it never invoked.

## Options and trade-offs

Explicit invocation makes plugin dependencies and scope reviewable but requires maintenance. Discovery reduces omissions but still needs correct builds, exclusions and environment; neither method may silently skip an unavailable real regression. Comparing actual invocations with existing meaningful tests catches this observed gap at modest orchestration cost. Restoring deleted generators to make an old fixture run violates today's compiler design; port the diagnostic to C++ outputs or describe its missing coverage. These choices improve compiler verification without changing Linux, stock semantics or runtime performance. Host aggregate success is separate from admission and KVM execution.

## Decision and rule location

[AGENTS.md](../../AGENTS.md) owns observed-bug checks and honest validation; [design.md](../design.md) owns C++ production with Python orchestration/tests. The recorded decision connected existing differentials to actual builds and invocations, without creating a new admission gate.

## Notice it early

When adding a lowering test, inspect its runner entry and plugin build. Verify invocation from another working directory and that a deliberate failure reaches the aggregate verdict. Report exclusions and distinguish running one test from rerunning the entire aggregate.
