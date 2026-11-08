# SC: call memory domains

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Classify argument and other memory separately from inaccessible memory, including readonly pointer parameters | Pending WK; no standalone gain expected | Existing C++ controls and plugin verification pass; KVM not executed |

The scoped canonical comparison removes **18 false prefetch writers** in seven
functions, including two in `task_sched_runtime`. **3,496 other call summaries
are unchanged**; three `llvm.assume` summaries also become write-free but were
already excluded from writer discovery. Source bodies, attributes and ordering
remain unchanged. Writable alias arguments, global writes and operand bundles
retain their effects. This follows LLVM's [memory domains and parameter
contracts](https://releases.llvm.org/18.1.7/docs/LangRef.html#memory).

[CSV](addressable-effects-20261010.csv) uses M2's existing graph tool: these
writers have **zero direct CORE roots**, but their unresolved effects currently
keep every field and static binding open. The active WK report lists 19,074
unattributed writes; removing these 18 does not resolve the remaining producers.
APIC read / clock read remain the priorities (8,915 / 8,910 compiled closures).

Raw: `results/sc-addressable-effects-20261010.tar.gz` (`before.jsonl`,
`after.jsonl`, `delta.json`, `checks.json`, `probe.cpp`, paired headers,
`product.patch`, build/control/run logs, `plugin-discovery.json`, `check.py`,
`commands.json`, `base-commit.txt`, `compiler.txt`).
LLVM 18.1.3; canonical inputs read in place. No whole-image batch or new fixture.
