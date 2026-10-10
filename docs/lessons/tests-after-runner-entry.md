# New test definitions appeared after the test runner started

A source file can contain the intended tests while its normal execution never collects them. A green result with an unchanged test count can hide this mistake.

## What happened

On 2026-09-22 [commit 3ac745c0](https://github.com/eunomia-bpf/ebpfos/commit/3ac745c0) records four new continuation-byte mutation tests appended after unittest.main(). They were defined too late for collection: the suite still ran 18 tests. Moving them before the entrypoint produced 22 and caught the deliberately weakened guards. Separately [commit 894b237e](https://github.com/eunomia-bpf/ebpfos/commit/894b237e) found a text test matching a refusal message inside a comment; replacing it with an AST call check caught the missing refusal.

## Root cause

Test declaration/collection order and a text-only observation failed to exercise the intended live control flow. Both defects are directly documented; the security semantics of the retired continuation record are not endorsed here.

## Options and trade-offs

Counting source methods is cheap but does not establish collection. Executing the normal runner and a focused negative mutation costs modest test effort and catches real observed bugs. Reimplementing every product predicate in tests can merely repeat its mistake. These are orchestration checks, not Linux, stock-verifier or performance evidence.

## Decision and rule location

[AGENTS.md execution and check hygiene](../../AGENTS.md) requires honest executed claims and checks tied to real bugs. The collection and comment-matching defects were repaired historically.

## Notice it early

Check the collected count/names and demonstrate that deleting the live refusal fails the test. Use the normal command as well as imported test discovery.
