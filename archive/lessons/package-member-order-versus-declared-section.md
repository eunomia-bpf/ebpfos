# Package member order did not establish the declared file

A package loader must select the file its entry actually describes. Pairing an ordinal with another producer's ordering can select a different program, while changing just the consumer's naming convention can make the real file disappear from its lookup. The September repair and the remaining producer/consumer mismatch are source evidence, not an executed wrong-program load. [Loader patch](https://github.com/eunomia-bpf/ebpfos/commit/ceee3e411f2c1d160e1910882dbaec9a9b232684), [producer](https://github.com/eunomia-bpf/ebpfos/commit/b6d457d5816a0a73fafe6a770b14a8b1d399841c).

## What happened

On September 23, [ceee3e41](https://github.com/eunomia-bpf/ebpfos/commit/ceee3e411f2c1d160e1910882dbaec9a9b232684) records the old stage looking for `component-member-%03zu.bpf.bin` by package-entry position. A reordered package could pair a role with the wrong bytes until the later load-image digest comparison refused it. The patch instead constructs `component-member-<section>.bpf.bin`. Its committed C fixtures use sections such as `role0`, plus empty, slash-bearing, hidden and overlong names; distinct sections must produce distinct paths. The commit reports negative mutation checks, but identifies no raw mismatched-package run or successful KVM rerun.

The complete [September 22 producer patch](https://github.com/eunomia-bpf/ebpfos/commit/b6d457d5816a0a73fafe6a770b14a8b1d399841c) reveals an integration gap in that correction: `component_package_files()` writes `component-member-000.bpf.bin` and declares section `component-member-000`. The corrected loader therefore asks for `component-member-component-member-000.bpf.bin`. The producer fixture asserts the former filenames; the loader fixture never consumes that produced package. The same spelling remains in the scoped producer and consumer at the era's final [runtime source](https://github.com/eunomia-bpf/ebpfos/blob/e40a3a1/tools/component-gen/target_successor_runtime.py) and [stage source](https://github.com/eunomia-bpf/ebpfos/blob/e40a3a1/cmd/ebpfos-selfhost-stage.c). Inference: this unmodified pair cannot open that member under its produced name. No actual ENOENT, lost application output or wrong-program execution is claimed here.

## Root cause

The old consumer inferred a file identity from list position. The correction established its own section-to-filename convention without updating the producer's already-prefixed section. Independent helper fixtures checked each local convention and missed their disagreement. This is distinct from [ELF section identity](elf-section-name-versus-index.md): an ELF relocation uses a section index, while this package defines an external file lookup. [Both complete patches](https://github.com/eunomia-bpf/ebpfos/commit/ceee3e411f2c1d160e1910882dbaec9a9b232684), [producer fixtures](https://github.com/eunomia-bpf/ebpfos/commit/b6d457d5816a0a73fafe6a770b14a8b1d399841c).

## Options and trade-offs

Keeping ordinal lookup is inexpensive but requires a real ordering contract and preserves the reported late mismatch. Using an explicit declared filename or one shared section-to-file convention costs producer/loader work and permits reordering without changing source roles. A digest comparison can reject wrong bytes; it cannot locate a file the consumer misnames. Path-capacity and directory-containment checks protect actual file selection, while the historical leading-dot refusal is a namespace restriction, not a generic verifier requirement. These choices preserve the selected Linux program and leave stock checking unchanged; no admission, execution-cost or performance comparison is recorded. Today's [Design Loading and linking](../../docs/design.md) requires actual compatible compiled entries, with C++/libbpf product code rather than revival of the retired Python package generator.

## Decision and rule location

The stage changed from position to declared section, but the era-end source still shows the mismatched prefix. The historical integration defect remains **open at its recorded scope**; the route itself was retired. Current obligations live in [Design Loading and linking](../../docs/design.md) and [AGENTS.md honest execution evidence](../../AGENTS.md#execution-evidence). No new package identity gate or product policy is added.

## Notice it early

Pass a real producer's two distinct members through the actual loader, including reordered package entries. Compare its requested paths with the produced filenames before diagnosing a late digest rejection or application failure. The historical separate fixtures are the evidence for this proposed integration control; it was not run here. [Producer and loader tests](https://github.com/eunomia-bpf/ebpfos/commit/ceee3e411f2c1d160e1910882dbaec9a9b232684).
