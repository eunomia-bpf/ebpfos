# A fixed boot reservation did not follow generated image size

A boot memory reservation must cover the actual image placed into it. A fixed capacity can remain in a runner after compiler output and required data have grown. The historical change proves that the old runner used a constant; exceeding it or corrupting memory is an inferred risk, not a retained failure in this evidence. [September 23 patch](https://github.com/eunomia-bpf/ebpfos/commit/a448468246521d66c7474038e86524da65c53b30).

## What happened

On September 23, [a4484682](https://github.com/eunomia-bpf/ebpfos/commit/a448468246521d66c7474038e86524da65c53b30) replaced `ebpfos_successor=24M@32M` in both committed and returning QEMU paths. The runner reads the actual `successor-runtime.bin` byte length and rounds up by 1,048,576 bytes to form the reservation at the same 32 MiB base. The complete patch includes no fixture, failing image length, raw result directory or passing KVM rerun. The [whole later stage runner](https://github.com/eunomia-bpf/ebpfos/blob/25347f50cf96905e9b701018b3a119ec8b516477/scripts/run-selfhost-successor-stage-qemu.sh) retains this calculation. Neither rounding nor a launched QEMU proves that every image object has a correct mapping; [the alias lesson](../history/lessons/arena-aliases-missing-page-tables.md) records that separate failure.

## Root cause

The physical reservation was a runner literal rather than a value derived from its selected image. Inference from the old/new expressions: image changes could outgrow the old region independently of source or verifier correctness. This evidence does not identify a particular overrun or establish that the reservation was the cause of a reported halt. [Complete repair](https://github.com/eunomia-bpf/ebpfos/commit/a448468246521d66c7474038e86524da65c53b30).

## Options and trade-offs

Keeping a generous constant is cheap and consumes memory even for small images; increasing it again postpones dependence on the actual size. Rounding the selected image up preserves its bytes at negligible orchestration cost and less arbitrary reservation, but still leaves physical-memory availability, complete runtime objects, alignment and hardware mappings to the actual boot protocol. Truncating the image would lose source code or data. These choices affect native boot preparation and require no stock-verifier relaxation; this patch measures neither boot-time overhead nor kernel performance. Today's [Design Bootstrap](../../docs/design.md) requires the complete compiled kernel and runtime, rather than the retired donor image builder.

## Decision and rule location

The historical runner derives capacity from actual bytes in both paths; that literal defect is **fixed in source**, with execution unrecorded here. [Design Bootstrap](../../docs/design.md) owns today's full boot prerequisites, and [AGENTS.md execution evidence](../../AGENTS.md#execution-evidence) keeps host preparation distinct from real KVM execution. No new arbitrary capacity or safety gate is proposed.

## Notice it early

Compare the selected image's actual length with the region the guest receives, including an exact MiB multiple and one extra byte. Keep physical capacity separate from page-table coverage and stock admission. These are proposed boundary controls for the inspected expression; the historical patch did not execute them. [Sizing expression](https://github.com/eunomia-bpf/ebpfos/commit/a448468246521d66c7474038e86524da65c53b30).
