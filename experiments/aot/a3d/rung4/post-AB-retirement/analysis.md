# Completed rung 4 output retirement

## Question

How much more must rung4 preparation write before it can release outputs, and which owned artifacts can retire now?

## Setup

The maintainer’s notice concerns earlier preparation. Canonical rung4 A and full production AOT/native B have since passed, and all IMAGE compiler, link, guest and test jobs are terminal. Therefore remaining preparation writes are zero. Receipt/analysis metadata is small and separate from preparation payloads.

The maintainer reports a SIGSTOP around11:15–11:25 UTC. Its retained guard log independently records rung4 paused12:36:53 at8.5GB and resumed12:39:53 at15.3GB. The earlier IMAGE12:38 stopped-tree observation is now attributed to that maintainer throttle; IMAGE sent no signals. These are infrastructure pauses, not compiler/verifier failures. The earlier08:13 container restart remains a separate interruption. The maintainer credits LIVEbf02edd35b and CODEGEN51f4fc568b for their earlier releases; no such bytes are credited to IMAGE.

Before retirement, the completed build tree occupied about82GiB, including about69GiB of prepared artifacts. The existing retire_build_outputs helper removes only explicitly listed completed link intermediates and single-link prepared/load.bc. Active command arguments, cwd, file descriptors and map_files were checked; original identities/link counts were retained before removal. One initial reference was the workstream’s own queued inventory command; that inventory finished before link outputs were removed. The deletion control shell’s textual argv is excluded from its own path search; actual fd/map checks still apply.

Emitted BPF objects, stack frames and constant pools remain for A replay. Original compiled Source source/lowered IR and the verified earlier SourceIR archive remain for preparation regeneration. The complete exported JIT objects/manifest, Native37 oracle/ELF/object, matched engine44, final AOT image/ELF and all compiler/guest execution receipts remain. No foreign input root or scratch was removed.

## Results

| Item | Result |
| --- | --- |
| Additional preparation payload required | 0 bytes; A/B are complete |
| Completed Kbuild link intermediates | 795,226,112 allocated bytes retired |
| Consumed prepared load IR | 30,836,961,280 allocated bytes retired |
| Owned retirement total | 31,632,187,392 bytes, 29.46GiB |
| Volume headroom after retirement | Observed81.94GiB free; global changes are not all attributed to IMAGE |
| Pause attribution | Maintainer throttle confirmed; no IMAGE SIGCONT |

Raw receipts contain the exact path/allocated-byte lists. Earlier Source emission-copy retirement remains in its original receipts and is not counted again. The helper already has a focused real Native49 source-pool test that retires consumed IR before rebuilding downstream plans and executing native/linked artifacts; its latest pass is40.347779s, recorded in the pool-relocations PoC. No new compiler, measurement, kernel link or guest was launched for this artifact-only retirement.

## Limits

These are inode allocated bytes for single-link owned files, not a claim about coverage or sole causation of global free-space changes. A new binding run cannot consume deleted load.bc. Restore the documented completed SourceIR archive into the Source build root, then regenerate the prepared modules and provider map together through the existing census stage1. providers.json remains a historical receipt, not a ready IR provider set. The successful Source0 need not be replayed. Normal export replay uses retained emitted BPF; normal B uses the retained JIT manifest. The completed A/B verdicts and their workload scope do not change.

## Conclusion

No additional preparation payload is needed. Completed owned IR and link outputs release29.46GiB while preserving the actual compile/load/boot inputs and evidence needed by TEST and MEASURE. Maintainer pauses are recorded with their proper attribution; IMAGE sends no resume signal.
