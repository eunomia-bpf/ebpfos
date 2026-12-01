# Discovery changed its result shape without updating the migration consumer

A metadata producer and its consumer can become incompatible even when both read valid BTF. Extending an internal result tuple without updating every consumer stops migration generation before any verifier or runtime question is reached.

## What happened

On October 4 at 13:25 UTC, eb56869e repaired both old/new calls to discovery's `load_btf`: the migration generator still unpacked two results after discovery added anonymous-field lookup metadata as a third result. The source change updates both unpackings to three. The whole trial records the four-vCPU rerun at `results/m3-component-version-api-20261004/`, again observing staged count/epoch, candidate mutation, native count 17 after abort, `G_VERSION_RC 0` and zero guest exit status. The report identifies the interface repair but gives no named original failure log or exact exception; none is invented here. The successful bounded trial did not replace the eventfd read/write provider. [Consumer repair](https://github.com/eunomia-bpf/ebpfos/commit/eb56869e), [whole corrected trial](https://github.com/eunomia-bpf/ebpfos/blob/eb56869e/experiments/m3-components/VERSIONED-UPGRADE.md).

## Root cause

The producer's result arity changed while its migration consumer retained the old positional contract. This is directly visible in the four-line source repair; the exact old exception is not documented in the trial. [Consumer repair](https://github.com/eunomia-bpf/ebpfos/commit/eb56869e), [whole corrected trial](https://github.com/eunomia-bpf/ebpfos/blob/eb56869e/experiments/m3-components/VERSIONED-UPGRADE.md).

## Options and trade-offs

Updating both positional unpackings is a small repair, but positional tuples make added metadata a runtime compatibility issue. A named result structure can make additions clearer; typed C++ interfaces also catch incompatible uses at build time, though external metadata still needs actual format handling. Freezing producer and consumer together preserves a historical comparison but does not repair the current interface. Today's C++ LLVM/libbpf implementation must share the actual metadata contract instead of restoring the retired Python generator. This is toolchain integration effort, with no change to Linux state semantics, stock checks or measured runtime performance. [Consumer repair](https://github.com/eunomia-bpf/ebpfos/commit/eb56869e), [whole corrected trial](https://github.com/eunomia-bpf/ebpfos/blob/eb56869e/experiments/m3-components/VERSIONED-UPGRADE.md).

## Decision and rule location

Both migration calls accepted the producer's new result shape, and the bounded trial was rerun. [Design Compilation and P2](../../docs/design.md) owns product implementation in C++; [CONTRIBUTING.md](../../CONTRIBUTING.md) owns honest separation of setup failure, verifier rejection and execution. The old interface defect was repaired; complete compiled provider migration remains open. [Consumer repair](https://github.com/eunomia-bpf/ebpfos/commit/eb56869e), [whole corrected trial](https://github.com/eunomia-bpf/ebpfos/blob/eb56869e/experiments/m3-components/VERSIONED-UPGRADE.md).

## Notice it early

After a producer result changes, locate every actual consumer and run its real entrypoint with both old/new layout inputs. A producer-only test cannot show the migration consumer still works. Keep a pre-generation failure separate from stock rejection and candidate publication. [Consumer repair](https://github.com/eunomia-bpf/ebpfos/commit/eb56869e), [whole corrected trial](https://github.com/eunomia-bpf/ebpfos/blob/eb56869e/experiments/m3-components/VERSIONED-UPGRADE.md).
