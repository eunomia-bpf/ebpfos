# An explicit compiler input was still treated as a build output

An overridden compiler pathname can still be rebuilt if Make's dependency graph unconditionally invokes its producer. Selecting a diagnostic compiler must also select whether that path is an existing input or an output owned by the build. Otherwise preparation can change the tool being tested before it is used. [September 24 repair](https://github.com/eunomia-bpf/ebpfos/commit/af40e25c69d4f6bfa9406cd8efbc146de12836c6).

## What happened

On 2026-09-24 [af40e25c](https://github.com/eunomia-bpf/ebpfos/commit/af40e25c69d4f6bfa9406cd8efbc146de12836c6) changed the successor role-artifact target. Previously it always depended on the phony upstream-JIT-compiler target, even when the operator supplied a compiler path through Make's command line or environment. The [whole historical builder](https://github.com/eunomia-bpf/ebpfos/blob/af40e25c69d4f6bfa9406cd8efbc146de12836c6/scripts/build-upstream-jit-compiler.sh) passes that path directly to the C compiler's output option. Inference from those two source files: an override selected the destination of a rebuild, rather than necessarily preserving an existing executable for the diagnostic.

The [Makefile at the repair](https://github.com/eunomia-bpf/ebpfos/blob/af40e25c69d4f6bfa9406cd8efbc146de12836c6/Makefile) adds the producer dependency only when the variable's origin is the Makefile, retaining role-request preparation and the executable-file check in every case. Its default is a conditional assignment under the successor build root. The commit contains this dependency change alone: no named overwritten binary, failing build log, negative-control invocation or KVM result is retained with it. This review inspected the source and did not run that builder.

## Root cause

The old prerequisite graph did not distinguish an internally produced executable from an explicitly supplied input. Because the producer is phony, an existing pathname does not prevent that producer from running. The actual graph and output command establish the hazard; damage to a particular operator-supplied executable is not established. [Repair](https://github.com/eunomia-bpf/ebpfos/commit/af40e25c69d4f6bfa9406cd8efbc146de12836c6), [builder](https://github.com/eunomia-bpf/ebpfos/blob/af40e25c69d4f6bfa9406cd8efbc146de12836c6/scripts/build-upstream-jit-compiler.sh).

## Options and trade-offs

Always rebuilding is convenient for the default producer but can change an explicitly chosen tool or fail while trying to build over it. Never rebuilding preserves external tools but leaves the normal path without its producer. Conditional dependency selection is a small orchestration repair; separate input and output variables would make ownership clearer at greater interface-maintenance cost. The historical origin test distinguishes command-line/environment settings from file settings; it does not recognize every way another included Makefile might supply an external path. A resulting compiler still needs its real identity and load results reported. This affects diagnostic reproducibility, not Linux behavior or verifier acceptance, and gives no measured performance gain. [Historical Makefile](https://github.com/eunomia-bpf/ebpfos/blob/af40e25c69d4f6bfa9406cd8efbc146de12836c6/Makefile), [Design Measurement and testing](../../docs/design.md).

## Decision and rule location

The September target retained its default build while preserving explicit command-line/environment compiler inputs. The successor service is retired; this record does not authorize restoring its executor, generated runtime or post-codegen pipeline. Today's real-input and honest-failure obligations live in [AGENTS.md](../../AGENTS.md#safety-invariant) and [Design Compilation and Measurement](../../docs/design.md). The recorded dependency defect was repaired in its historical scope; there is no evidence here of a current recurrence.

## Notice it early

Inspect the actual prerequisite graph and producer output before running a diagnostic with an external compiler path. Include an existing external executable and an absent default output in orchestration controls; the former should remain an input and the latter should reach its actual producer. Avoid assuming that a variable override alone suppresses a phony prerequisite. [Observed dependency repair](https://github.com/eunomia-bpf/ebpfos/commit/af40e25c69d4f6bfa9406cd8efbc146de12836c6).

The [fixed-prefix native binding report/CSVs](../../experiments/p-asm-files/formatted-prefix-20261014.md) records another input/output role error: global text substitution rewrites the borrowed `--archive` into the not-yet-produced image archive. The first link stops before LTO; initial structured reconstruction also duplicates `--base` and refuses before linking. Corrected argument construction supplies each role separately and borrows the preceding archive unchanged. Both failed commands/logs remain under `results/p-formatted-prefix-20261014/first-*` and `second-*`; neither reaches KVM. The corrected image registers1,595 IDs with unchanged checker/prototypes.
