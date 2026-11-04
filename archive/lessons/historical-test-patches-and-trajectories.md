# Historical test-patch and trajectory replay limits

The old agent-workload survey found that published tasks, transcripts, images and evaluator scripts often represented different stages of a benchmark. Downloading them or running an adapted environment could not recover missing actions or regression oracles. This summary replaces eight separate lessons; the [mapping](../history/before-2026-10-consolidation.csv) retains all original problems and evidence.

## What happened

The June 29 [trajectory export probe](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-06-29-agent-trajectory-export-probe.md) found sampled Docent assistant records without tool calls and selected Open-SWE-Traces command arguments for replay instead. Raw: `results/research-probes/20260620T-agent-trace-download-probe/`; the report dates the follow-up June 29 despite the directory name. Transcript availability did not establish executable actions.

The July 1 [polyglot evaluation](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-01-menvdata-polyglot-eval-extension.md) retained a Rust test-patch conflict with an already present file and scoped passing Python/Go images as patched-state tests. The same day's [Multi-Docker-Eval probe](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-01-multi-docker-eval-evaluator-probe.md) found 334 published task rows lacking the generated environments its evaluator required. A constructed Go row exercised before-fail/after-pass behavior, without reproducing the missing official construction stage. Raw: `results/reproduction/2026-07-01-official-workloads/multi-docker-eval-evaluator-probe/`.

On July 2 the [DockSmith smoke](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-02-docksmith-trajectory-smoke-reproduction.md) found `[CONTENT OF TEST PATCH]` in 646 scripts. Removing that unavailable step allowed a declared base-state smoke, not the official regression oracle. The [language extension](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-02-menvdata-swe-language-extension.md) kept a C++ row negative despite Docker exit zero: its embedded evaluator status was 8 and its test failed. Raw: `results/reproduction/2026-07-02-official-workloads/menvdata-swe-language-extension/`. Unfinished-task denominators, placeholder test names and July 29 optional JUnit fields are also retained in the mapping.

## Root cause

The released artifacts lacked a required action, environment, base-tree precondition or concrete test oracle; an outer launcher or parser sometimes represented another status. These are separate documented defects, not inferred missing compiler capabilities.

## Options and trade-offs

Recovering the exact task, base revision, test patch and environment offers higher replay fidelity at acquisition/build effort; some stages remained unavailable. A declared synthetic environment or subset smoke is cheaper and useful, with narrower meaning. Inferring commands or inventing expected test names introduces ambiguity. Removing conflicting files or missing patches silently changes the experiment. These orchestration choices do not change Linux source or stock-verifier acceptance and provide no product performance evidence; today's [design](../../docs/design.md#measurement-and-testing) requires its own native/compiled closure observations.

## Decision and rule location

Keep adapted smokes, patched-state tests and actual before/after oracles distinct; preserve launcher and semantic failures. Missing official environments and patches remain historically unclosed, rather than today's compiler blockers. [AGENTS.md](../../AGENTS.md#execution-evidence) owns honest execution scope. The published detail remains available through the mapping, without retaining one lesson file for every old replay fixture.

## Notice it early

Inspect representative actions and evaluator requirements before importing a corpus. Check real source-state patch applicability, concrete test identities and semantic verdicts alongside process status. The cited failures demonstrate those checks; no general provenance gate is added.
