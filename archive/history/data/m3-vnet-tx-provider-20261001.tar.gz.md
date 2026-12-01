# m3-vnet-tx-provider-20261001.tar.gz

Recorded 2026-10-10 from `results/m3-vnet-tx-provider-20261001.tar.gz`. Run date 2026-10-01 (name); workstream M3. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [docs/history/toolchain-before-end-state/retired-takeover/experiments/modules/restricted/virtio-net-tx-live-summary.md](../../../docs/history/toolchain-before-end-state/retired-takeover/experiments/modules/restricted/virtio-net-tx-live-summary.md):

> Raw provider and verifier load: `results/m3-vnet-tx-provider-20261001/`,
> `results/m3-vnet-tx-provider-load-20261001/guest.log`; route IR, kernel build
> and live guest: `results/m3-vnet-tx-live-20261001/`. RX and config IRQ
> regressions passed in the same image at
> `results/m3-vnet-rx-regress-20261001/` and
> `results/m3-vnet-config-regress-tx-20261001/`.

Recorded command/input/tool observations:

- `m3-vnet-tx-provider-20261001/x86/sources/drivers/net/virtio_net/command.txt`: clang -nostdinc -I/workspaces/repository/kernel/arch/x86/include -I./arch/x86/include/generated -I/workspaces/repository/kernel/include -I./include -I/workspaces/repository/kernel/arch/x86/include/uapi -I./arch/x86/include/generated/uapi -I/workspaces/repository/kernel/include/uapi -I./include/generated/uapi -include /workspaces/repository/kernel/include/linux/compiler-version.h -include /workspaces/repository/kernel/include/linux/kconfig.h -include /workspaces/repository/kernel/include/linux/compiler_types.h -D__KE

Observed results (source statements, including failed attempts):

- `m3-vnet-tx-provider-20261001/filter.log`: context=irq imports=0 rejected=0
- `m3-vnet-tx-provider-20261001/frontend.log`: X86_IR_PASS drivers/net/virtio_net.c /workspaces/repository/results/m3-vnet-tx-provider-20261001/x86/sources/drivers/net/virtio_net/source.ll

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

The [CSV](m3-vnet-tx-provider-20261001.tar.gz.001.csv) records the source callback `skb_xmit_done` from `drivers/net/virtio_net.c`, its owner binding and its generated NAPI route. The [historical writer](https://github.com/eunomia-bpf/ebpfos/blob/12f7f42c9/tools/componentizer/context/build_vq_napi.py) and [C++ consumer](https://github.com/eunomia-bpf/ebpfos/blob/072b381e/tools/componentizer/context/vq_napi_route_pass.cpp) establish byte offsets, element size, queue-index arithmetic and effect flags. The TX counter sentinel is interpreted as an absent counter address. The filter and object observations are compiler diagnostics; stock-load and live-guest outcomes belong to the separate runs cited by the historical experiment document. Resolving this table-schema hold changes reporting only. The native NAPI coexistence route remains retired by the current design.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 31 regular files and read 19 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [m3-vnet-tx-provider-20261001.tar.gz.001.csv](m3-vnet-tx-provider-20261001.tar.gz.001.csv).
