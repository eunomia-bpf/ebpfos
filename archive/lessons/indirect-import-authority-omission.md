# An indirect target was absent from the import decision table

A callback target can be present in the compiler’s target inventory yet absent from import bindings if the cut visits only source-backed fallback definitions. A complete-looking direct-call manifest then omits an actual indirect boundary.

## What happened

On October 5 U changed the cut to pass every inventoried indirect target through the ordinary native/import decision. A permitted declaration used only as callback became a binding candidate; a denied source-less declaration blocked its root. Three matching-image BusyBox roots changed from 2 to 51 import candidates but still built 1/3 objects: notifier_call_chain and filp_flush stopped at unavailable arch_bpf_timed_may_goto, while rw_verify_area built. Raw: `results/u-indirect-authority-20261005/{round-before,round-final}/`. The later paired splitter/authority recipe reproduced 51 candidates and 1/3 objects. These were host checks, with no admission or composition gain. [C++ cut authority](https://github.com/eunomia-bpf/ebpfos/blob/85e2410a/archive/experiments/u-imports/CUT-AUTHORITY-CPP.md), [4dbf8904](https://github.com/eunomia-bpf/ebpfos/commit/4dbf8904).

## Root cause

Traversal filtered the inventory by source-backed fallback availability before recording the import decision. Definition availability and the existence of a callable dependency were incorrectly treated as the same fact. [C++ cut authority](https://github.com/eunomia-bpf/ebpfos/blob/85e2410a/archive/experiments/u-imports/CUT-AUTHORITY-CPP.md), [4dbf8904](https://github.com/eunomia-bpf/ebpfos/commit/4dbf8904).

## Options and trade-offs

Ignoring declarations reduces manifest size and may permit incomplete cuts. Recording every actual inventory target costs ordinary graph/authority work and exposes honest unavailable-source barriers. Signature-wide enumeration would add unproved targets and is not a closure proof. Compiling available callback bodies is faithful but can enlarge the verifier unit and expose unsupported idioms. Native registration was a historical workaround; today’s design requires closed compiled targets and typed exports. No call cost was measured. [C++ cut authority](https://github.com/eunomia-bpf/ebpfos/blob/85e2410a/archive/experiments/u-imports/CUT-AUTHORITY-CPP.md), [4dbf8904](https://github.com/eunomia-bpf/ebpfos/commit/4dbf8904).

## Decision and rule location

The C++ cut retained indirect declarations and kept static-call trampolines under their key-resolution rules. [Design Calls through function pointers](../../docs/design.md) owns closed target sets, and [CONTRIBUTING.md](../../CONTRIBUTING.md) owns honest missing-source barriers. The manifest omission was fixed; complete callback closure remains open. [C++ cut authority](https://github.com/eunomia-bpf/ebpfos/blob/85e2410a/archive/experiments/u-imports/CUT-AUTHORITY-CPP.md), [4dbf8904](https://github.com/eunomia-bpf/ebpfos/commit/4dbf8904).

## Notice it early

Use a declaration reachable solely through an indirect call, with permitted and denied variants. Compare inventory targets to the actual cut bindings, rather than checking only direct callees or emitted object counts. [C++ cut authority](https://github.com/eunomia-bpf/ebpfos/blob/85e2410a/archive/experiments/u-imports/CUT-AUTHORITY-CPP.md), [4dbf8904](https://github.com/eunomia-bpf/ebpfos/commit/4dbf8904).
