# Product generators reappeared after removal

Python or regular-expression producers made product compilation depend on text templates and duplicated source knowledge. Deleting them without removing their consumers allowed old generators and bindings to return.

## What happened

The 2026-10-06 [transitional removal record](../history/2026-10-06-transitional-removal.md) inventories the producers and consumers, including generated native registrations, slots and post-codegen bindings. [bf36c005](https://github.com/eunomia-bpf/ebpfos/commit/bf36c005) removed 82 Python product generators. Subsequent removal rounds document resurrected untracked producers and cleanup; final stopped-lane removal records inventory `0cba2c9d` before the authorized deletion. [Abandoned paths](../history/2026-10-01-abandoned-paths.md) also records regex extraction and rejected AI-written components.

## Root cause

Inference: removing files while retaining launch recipes and generated-binding consumers left the old product path reachable. Text matching also lacked LLVM types, data flow and section semantics.

## Options and trade-offs

Python is useful for running tools, joining reports and tests, with low orchestration cost. Product generation in scripts is quick to prototype but duplicates compiler semantics and is fragile under source changes. C++ LLVM passes with libbpf C BTF APIs cost more initially but operate on actual IR and types, can share analyses, and fit design P2. Host generator success never establishes stock admission or performance.

## Decision and rule location

[Design Compilation and Not part of the design](../design.md) require C++ compiler code and forbid Python/regex generators and BPF object rewriting on the product path. Python orchestration, reports and tests remain permitted.

## Notice it early

Trace a runnable recipe through every producer and consumer. Check untracked files and generated binding regions, not just tracked script deletion; preserve other lanes’ work under [AGENTS.md](../../AGENTS.md).

## Related lessons

[two pipelines](two-pipelines.md), [successor verifier frontier](successor-verifier-frontier.md), [transitional removal](transitional-removal.md).
