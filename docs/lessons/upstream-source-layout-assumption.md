# The nginx source check used a nonexistent configure path

An orchestration check can reject valid upstream source when it assumes the wrong release-tree layout. Such a failure precedes compilation and says nothing about the compiler or verifier.

## What happened

The [June 14 source-fetch report](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-06-14-real-workload-fetch-infrastructure.md) records make workload-provenance initially failing its nginx layout check on June 14: nginx 1.26.3 has configure at the source root, rather than auto/configure. After correcting that path, source acquisition passed; `results/workloads/provenance/nginx-source.json` records the input. The report supplies no separately named failed-run artifact. This differs from [relative paths changing base inside a child](workload-artifact-path-bases.md): the assumed upstream path itself was wrong.

The July 29 [Spindle post-review correction](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-29-spindle-hpc-staging-plan-review.md) supplies a second layout assumption: for the actual frozen configuration, testsuite/test_driver was already the generated ELF, with no .libs/test_driver or libtool shell wrapper. The build check recorded that actual ELF before any KVM root was created, retaining the reviewed command/environment and 47 objects. Assuming another libtool configuration’s layout would reject the real producer; inspecting the selected build preserves source fidelity at little effort.

## Root cause

The check encoded a mistaken layout assumption. The report establishes the correction, without identifying where the original assumption came from.

## Options and trade-offs

Reading the pinned release tree and checking its actual configure entry point preserves the intended workload for little effort. Searching for any similarly named file can select an unsupported build path; editing upstream source to satisfy the check changes the oracle. Version-specific layout handling costs maintenance when versions change. These are source-acquisition repairs, with no stock verifier acceptance or performance result implied; they fit today’s configured-source compilation.

## Decision and rule location

The historical check used the source-root configure path. [Design P4/Measurement](../design.md) owns faithful matching source and bounded evidence; [AGENTS.md](../../AGENTS.md) owns honest failure attribution.

## Notice it early

Classify source-presence failures before compiler failures. Inspect the actual pinned archive layout and the upstream build entry point rather than copying assumptions from another project.
