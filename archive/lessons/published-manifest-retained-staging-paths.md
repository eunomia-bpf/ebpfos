# Renaming a generated package left its manifest pointing at staging files

A complete generated file set can become unusable at publication if its manifest records the temporary paths used while building it. The September role-set emitter renamed its staging directory into the final location, so the runtime consumer could no longer find the named requests. The [September 22 commit](https://github.com/eunomia-bpf/ebpfos/commit/be06f2553c1f91020b48d1be3ecbbc6bd4b0f6a5) attributes discovery to the consumer test; the committed fixture checks package paths, not verifier admission or Linux execution.

## What happened

The [October16 RT224 arrival intake/CSVs](../../experiments/rt-live/union-analysis.md)
first required retired entry-sites.json beside SCH's retained executable,
owner table and final IR, so a complete handoff stopped before boot. The
native entry site already lived in the actual ready manifest. The generic
collector now requires the three consumed artifacts and copies old diagnostic
reports only when present. All24 report-free triples pass fresh real KVM
load/link and join200 retained bindings; both normal/forced arms restore224.
The actual L1 prototype and entry-byte checks remain. A second intake joined
source IDs through WK's own-admitted subset and missed task_woken_rt, which
admits under the RT entry recipe; the complete scheduler compiler checkpoint
supplies the original ID. Neither host stop receives guest or WK-gain credit.


On 2026-09-22 at 10:20 UTC, [be06f255](https://github.com/eunomia-bpf/ebpfos/commit/be06f2553c1f91020b48d1be3ecbbc6bd4b0f6a5) connected the previously uninvoked role-set functions to the existing CLI, emitted members under `<output>.staging`, and renamed that directory only after all members had been processed. Its body reports that the first version's recorded paths became stale after the rename and the runtime consumer could not find the requests. The repair rewrote emitted program/request paths and described artifact/request/binding paths whose parent was the staging directory to the final directory before writing the manifest. Paths to externally supplied artifacts remained unchanged. Evidence: the full [emitter source](https://github.com/eunomia-bpf/ebpfos/blob/be06f2553c1f91020b48d1be3ecbbc6bd4b0f6a5/tools/component-gen/upstream_jit_binding.py).

The complete [CLI fixture](https://github.com/eunomia-bpf/ebpfos/blob/be06f2553c1f91020b48d1be3ecbbc6bd4b0f6a5/tests/upstream-jit-relocations/test_role_program_set.py) constructs a six-instruction BPF input with entries `[0, 2, 4]`, emits requests and builds synthetic artifact records with eight repeated native bytes. It runs the actual Python CLI, passes the published members unchanged to `target_successor_runtime.entrypoint_program_set`, and checks that request/binding files exist. It also asserts exit 2 and no final directory when one export is missing or belongs to another request, and refuses an already existing output. These are authored host controls, not a retained passing invocation or an upstream JIT/KVM result. The patch records no results directory.

## Root cause

Inference from the [path rewrite and rename order](https://github.com/eunomia-bpf/ebpfos/commit/be06f2553c1f91020b48d1be3ecbbc6bd4b0f6a5): the manifest described the builder's temporary namespace rather than the consumer's published namespace. Completing all files and publishing them together did not make the embedded references correct. This is distinct from the later [incomplete file-set publication](graph-publication-atomicity.md) and the unrelated earlier [embedded ELF build paths](embedded-build-paths-in-runtime-bundle.md).

## Options and trade-offs

The historical repair planned final paths before the rename, requiring little orchestration work and leaving supplied external artifacts at their actual locations. An alternative is package-relative references resolved by the consumer from the manifest location; that makes relocation easier but requires a defined consumer convention. Keeping the staging directory alive only hides the broken package boundary and leaves extra storage and cleanup work. These alternatives are design inferences from the [repair](https://github.com/eunomia-bpf/ebpfos/commit/be06f2553c1f91020b48d1be3ecbbc6bd4b0f6a5). Correct path resolution changes neither Linux behavior nor what the stock verifier accepts, and the fixture measures no performance. [Today's loading/linking design](../../docs/design.md) still needs usable build artifacts, while its C++ compilation and compiled runtime replace this retired Python/native role route.

## Decision and rule location

[be06f255](https://github.com/eunomia-bpf/ebpfos/commit/be06f2553c1f91020b48d1be3ecbbc6bd4b0f6a5) adopted final-path rewriting and exercised the actual manifest consumer in the authored CLI fixture. The historical defect was repaired; usable final-package references remain a normal build obligation under [design Compilation and Loading/linking](../../docs/design.md). Host directory visibility does not establish power-loss durability, verifier acceptance or an atomic running-kernel replacement; [graph publication](graph-publication-atomicity.md) records those separate boundaries. The old fixed staging name and cleanup code are historical implementation facts, not a rule for today's shared checkout.

## Notice it early

Consume the published package from its final location using the real reader, and check generated references after the staging name disappears. Include a missing late member and an existing destination so a partial build is distinguishable from a complete set. These are the targeted controls in the [September fixture](https://github.com/eunomia-bpf/ebpfos/blob/be06f2553c1f91020b48d1be3ecbbc6bd4b0f6a5/tests/upstream-jit-relocations/test_role_program_set.py); synthetic members supply no loaded-program or guest evidence.
