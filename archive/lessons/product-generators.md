# Product generators reappeared after removal

Python or regular-expression producers made product compilation depend on text templates and duplicated source knowledge. Deleting them without removing their consumers allowed old generators and bindings to return.

## What happened

The 2026-10-06 [transitional removal record](../history/2026-10-06-transitional-removal.md) inventories the producers and consumers, including generated native registrations, slots and post-codegen bindings. [bf36c005](https://github.com/eunomia-bpf/ebpfos/commit/bf36c005) removed 82 Python product generators. Subsequent removal rounds document resurrected untracked producers and cleanup; final stopped-workstream removal records inventory `0cba2c9d` before the authorized deletion. [Abandoned paths](../history/2026-10-01-abandoned-paths.md) also records regex extraction and rejected AI-written components.

The October 5 02:29 UTC [whole initial producer review at 98d9b24b](https://github.com/eunomia-bpf/ebpfos/blob/98d9b24bbe040e3b3739cfd399e364c10077b464/experiments/m2-busybox-set/PRODUCT-PYTHON.md) makes the restoration concrete. The untracked unified_cohort.py draft emitted entry.ll, source.ll and args.c in prepare(), rewrote BPF assembly with re.sub in finish(), and emitted function_stubs_generated.c in main(); it also imported deleted producer dependencies. share_route_types.py rewrote generated C and emitted typed accessors/BTF registrations. Neither draft supplied a published unified measurement. At 02:34 UTC the [whole corrected review at 2fa6700a](https://github.com/eunomia-bpf/ebpfos/blob/2fa6700a99493c9e2c07026e9bc6da6aa6d1069e/experiments/m2-busybox-set/PRODUCT-PYTHON.md) recorded share_route_types.py removed and unified_cohort.py ported to orchestration only. The TSV/guest-log reporter no longer imported select_verified_routes.py, and historical census reports could not replace the unified headline. This dates the already-described removal/restoration sequence by actual commit times, rather than assuming the October 6 archive date was the original observation date.

## Root cause

Inference: removing files while retaining launch recipes and generated-binding consumers left the old product path reachable. Text matching also lacked LLVM types, data flow and section semantics.

The runnable draft retained both semantic producers and imports of deleted dependencies, so tracked script deletion did not remove the generation path. This is directly observed in the initial producer table; no unseen execution of those drafts is inferred. [whole initial producer review at 98d9b24b](https://github.com/eunomia-bpf/ebpfos/blob/98d9b24bbe040e3b3739cfd399e364c10077b464/experiments/m2-busybox-set/PRODUCT-PYTHON.md).

## Options and trade-offs

Python is useful for running tools, joining reports and tests, with low orchestration cost. Product generation in scripts is quick to prototype but duplicates compiler semantics and is fragile under source changes. C++ LLVM passes with libbpf C BTF APIs cost more initially but operate on actual IR and types, can share analyses, and fit design P2. Host generator success never establishes stock admission or performance.

Porting only coordination and report joins to Python retains quick experiment tooling; moving IR generation, type handling and lowering into C++ LLVM passes costs compiler work but preserves actual Linux types and effects. Keeping regex assembly rewriting would change the product compilation path and supply no stock-verifier correctness proof. Deleting another workstream's draft without coordinating its consumer risks disrupting ongoing work. The review preserved that ownership and deferred execution credit; it measured no runtime performance. [whole initial producer review at 98d9b24b](https://github.com/eunomia-bpf/ebpfos/blob/98d9b24bbe040e3b3739cfd399e364c10077b464/experiments/m2-busybox-set/PRODUCT-PYTHON.md), [whole corrected review at 2fa6700a](https://github.com/eunomia-bpf/ebpfos/blob/2fa6700a99493c9e2c07026e9bc6da6aa6d1069e/experiments/m2-busybox-set/PRODUCT-PYTHON.md), [Design Compilation](../../docs/design.md).

## Decision and rule location

[Design Compilation and Not part of the design](../../docs/design.md) require C++ compiler code and forbid Python/regex generators and BPF object rewriting on the product path. Python orchestration, reports and tests remain permitted.

The October 5 producer review recorded both findings resolved and kept incomplete unified execution separate from old route/synthetic counts. [Design Compilation and Not part of the design](../../docs/design.md) owns the C++ product boundary; [CONTRIBUTING.md](../../CONTRIBUTING.md) owns preservation of shared work. [whole corrected review at 2fa6700a](https://github.com/eunomia-bpf/ebpfos/blob/2fa6700a99493c9e2c07026e9bc6da6aa6d1069e/experiments/m2-busybox-set/PRODUCT-PYTHON.md).

## Notice it early

Trace a runnable recipe through every producer and consumer. Check untracked files and generated binding regions, not just tracked script deletion; preserve other workstreams’ work under [CONTRIBUTING.md](../../CONTRIBUTING.md).

Inspect prepare/finish and their imports as well as top-level script names. Regex parsing of guest logs is reporting; emitting source, registrations or rewritten assembly is product generation. The initial table names the actual remaining producers. [whole initial producer review at 98d9b24b](https://github.com/eunomia-bpf/ebpfos/blob/98d9b24bbe040e3b3739cfd399e364c10077b464/experiments/m2-busybox-set/PRODUCT-PYTHON.md).

## Related lessons

[two pipelines](two-pipelines.md), [successor verifier frontier](../history/lessons/successor-verifier-frontier.md), [transitional removal](transitional-removal.md).
