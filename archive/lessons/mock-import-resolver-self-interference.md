# Replacing the import resolver broke the test framework's next patch

A test can replace a shared dependency and then accidentally make its own framework use that replacement while arranging another mock. The fixture fails before it exercises the orchestration behavior it was meant to check, so the failure cannot be attributed to production import or guest execution.

## What happened

On 2026-10-10 [6e34a786](https://github.com/eunomia-bpf/ebpfos/commit/6e34a786) added the completed-baseline replay handoff control. Its first fixture replaced `importlib.import_module` before resolving a later string patch target. `unittest.mock` used that resolver, received the fake runner and raised AttributeError for `reload`. Patching attributes on the already captured importlib object repaired fixture construction. [Analysis and CSV](../history/wk-runs/wk-20261010T035509Z-terminal-reuse.md) cite `results/wk-20261010T035509Z/terminal-compile-reuse/tests-first.txt.gz` and the corrected `tests.txt.gz`, with one initial fixture error and 90 passing host tests. The actual baseline-to-replay handoff remained pending; no product import or KVM failure was claimed.

## Root cause

String-based patch resolution depends on module import machinery. The first patch changed that machinery globally before the second patch resolved its owner. The [test/implementation diff](https://github.com/eunomia-bpf/ebpfos/commit/6e34a786) and retained failure isolate fixture self-interference, distinct from a running CLI and imported runner having different live state.

## Options and trade-offs

Patching string targets is convenient but fragile after replacing their resolver. Capturing the actual owner first and patching its attributes avoids the framework dependency with small fixture effort. A narrower injected resolver could reduce global coupling but requires an orchestration interface change; it was not necessary for this control. Dropping the failed test would leave the requested live-state handoff unchecked. None changes Linux source semantics, stock-verifier behavior or compiled runtime performance. Honest fixture scope and actual operation timing fit [Design Measurement](../../docs/design.md); the passing host fixture establishes neither a real queued replay nor new admission.

## Decision and rule location

[WK's cache tests](../../tools/eval/whole_image/test_cache.py) own fixture arrangement; [the replay helper](../../tools/eval/whole_image/single_pass_benchmark.py) owns the active state transfer. [CONTRIBUTING.md](../../CONTRIBUTING.md) owns evidence honesty. No product check, gate or general import prohibition follows.

## Notice it early

List the framework operations that use a dependency before mocking it. Capture real owner objects before global replacements; confirm the fixture reaches the intended handoff and its failure cleanup. Retain setup failure separately from failures inside the actual compiler/cache workflow.

## Related lessons

[CLI module state](python-main-module-state.md), [unwired tests](unwired-regression-tests.md), [runtime fixture snapshots](test-snapshot-runtime-fixtures.md), [offline cache validity](offline-cache-validity.md).
