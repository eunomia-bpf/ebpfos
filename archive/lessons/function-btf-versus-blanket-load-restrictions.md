# A blanket program-load restriction excluded normal function BTF

A loader can create valid BTF yet prevent the program using it from reaching normal function-contract checking. Grouping every metadata field under one custom load-flag refusal made function descriptions unavailable alongside unrelated attachment inputs. This is an input-interface problem, separate from whether the submitted function layout or body is valid. [Historical load restriction and repair](https://github.com/eunomia-bpf/ebpfos-linux/commit/b4355573479e95a9c3c0250e99771dba5e702814).

## What happened

On 2026-09-21 [1b38c382](https://github.com/eunomia-bpf/ebpfos/commit/1b38c3823ec3c48e81ffb16e0c54cb13b10da4e5) added opt-in BTF generation for scalar global subprograms. Its C service first calls BPF_BTF_LOAD, then supplies prog_btf_fd and the func_info pointer/count/record size to BPF_PROG_LOAD using the historical BPF_F_EBPFOS_INVARIANTS flag. The preceding syscall code grouped that flag with META and COMPONENT and returned EINVAL when any of those function-metadata fields was supplied.

Kernel [b4355573](https://github.com/eunomia-bpf/ebpfos-linux/commit/b4355573479e95a9c3c0250e99771dba5e702814), pinned minutes later by [9095a7c5](https://github.com/eunomia-bpf/ebpfos/commit/9095a7c5cdca34e1857155b0da3f94d1baea09c3), separated the invariant flag's restrictions. It permits the ordinary function-BTF tuple while retaining refusals for attachment, line information, CO-RE and fd-array inputs. The [whole fixture](https://github.com/eunomia-bpf/ebpfos/blob/9095a7c5cdca34e1857155b0da3f94d1baea09c3/tests/target-upstream-jit-request/test_btf_global_functions.py) searches kernel source for permitted/forbidden fields and the normal BTF checker, and tests constructed BTF bytes. These commits name no original load-error stream or successful KVM control. The source sequence is retained evidence; its expected failure is an inference, not an executed verdict. Later [function-offset remapping](instruction-coordinate-domains.md) remains a separate obligation.

## Root cause

Inference from the [old and new condition](https://github.com/eunomia-bpf/ebpfos-linux/commit/b4355573479e95a9c3c0250e99771dba5e702814): an overbroad input restriction rejected metadata needed for independently checked global function contracts before the checker could validate it. A successful BTF object load, an eligible scalar prototype or a source-text assertion does not establish program admission. The fault was in the historical extension's interface, without evidence of a stock verifier defect.

## Options and trade-offs

Omitting BTF avoids that particular restriction but abandons the proposed independent global-function contract and keeps caller-context verification. Allowing the necessary tuple through normal BTF checking requires interface integration and still permits rejection of malformed metadata or unsafe bodies. Removing every input restriction would broaden unrelated interfaces without a source-derived reason. The historical patch chose the narrower tuple; neither it nor the fixture measures admission cost, runtime performance or Linux equivalence. Today [C++ LLVM compilation and stock verification](../../docs/design.md#compilation) must emit coherent code, logical/physical prototypes and final function records; the retired invariant-mode flag and private analysis are not current options. [Actual producer and consumer](https://github.com/eunomia-bpf/ebpfos/commit/1b38c3823ec3c48e81ffb16e0c54cb13b10da4e5), [Safety invariant](../../CONTRIBUTING.md#safety-invariant).

## Decision and rule location

The historical kernel allowed function metadata to reach its normal checker; this repairs the inspected interface mismatch, without a retained standalone execution witness. Current rules live in [Design Verification](../../docs/design.md#verification) and [CONTRIBUTING.md](../../CONTRIBUTING.md), with no additional gate or custom verifier rule adopted here. Complete faithful stock closure admission remains **open**. [Pinned interface change](https://github.com/eunomia-bpf/ebpfos/commit/9095a7c5cdca34e1857155b0da3f94d1baea09c3).

## Notice it early

Keep BTF-object loading, program-load attribute validation, function-layout checking and body verification as separate stages. Inspect the exact submitted metadata tuple and load flags when a refusal happens before instruction analysis. A proposed control must submit the real tuple through the real loader; parsing source field names cannot show that the invocation reaches the checker. No such fresh control was run here. [Historical source-only fixture](https://github.com/eunomia-bpf/ebpfos/blob/9095a7c5cdca34e1857155b0da3f94d1baea09c3/tests/target-upstream-jit-request/test_btf_global_functions.py).
