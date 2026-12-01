# m3-virtnet-config-20261001.tar.gz

Recorded 2026-10-10 from `results/m3-virtnet-config-20261001.tar.gz`. Run date 2026-10-01 (name); workstream M3. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [docs/history/toolchain-before-end-state/retired-takeover/experiments/modules/restricted/virtio-net-config-summary.md](../../../docs/history/toolchain-before-end-state/retired-takeover/experiments/modules/restricted/virtio-net-config-summary.md):

> | Phase | Link | Native | Component | Hard IRQ | Faults | Active |
> | --- | ---: | ---: | ---: | ---: | ---: | ---: |
> | Native | Down | 2 | 0 | 0 | 0 | 0 |
> | Executed fault fallback | Up | 3 | 0 | 0 | 1 | 0 |
> | Source takeover | Down | 3 | 1 | 1 | 1 | 1 |
> | Return to native | Up | 4 | 1 | 1 | 1 | 0 |
>
> Raw provider and generated route: `results/m3-virtnet-config-20261001/`;
> stock-verifier load: `results/m3-virtnet-config-load-20261001/guest.log`;
> live guest and QMP output: `results/m3-vnet-config-live-20261001/`.
>
> Per-target cost: **zero new effect kinds**, **zero arch headers**, **zero
> driver-source edits**, and a 14-line target contract. The device-table
> route pass and work effect were reused without changes. No arena was used.

Recorded command/input/tool observations:

- `m3-virtnet-config-20261001/provider/x86/sources/drivers/net/virtio_net/command.txt`: clang -nostdinc -I/workspaces/repository/kernel/arch/x86/include -I./arch/x86/include/generated -I/workspaces/repository/kernel/include -I./include -I/workspaces/repository/kernel/arch/x86/include/uapi -I./arch/x86/include/generated/uapi -I/workspaces/repository/kernel/include/uapi -I./include/generated/uapi -include /workspaces/repository/kernel/include/linux/compiler-version.h -include /workspaces/repository/kernel/include/linux/kconfig.h -include /workspaces/repository/kernel/include/linux/compiler_types.h

Observed results (source statements, including failed attempts):

- `m3-virtnet-config-20261001/provider/filter.log`: context=irq imports=0 rejected=0
- `m3-virtnet-config-20261001/kernel-build.log`: Kernel: arch/x86/boot/bzImage is ready  (#6)
- `m3-virtnet-config-20261001/provider/frontend.log`: X86_IR_PASS drivers/net/virtio_net.c /workspaces/repository/results/m3-virtnet-config-20261001/provider/x86/sources/drivers/net/virtio_net/source.ll

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

The [CSV](m3-virtnet-config-20261001.tar.gz.001.csv) shows the generated device routes and direct owner binding for the `virtnet_config_changed` callback from `drivers/net/virtio_net.c`. The [historical writer](https://github.com/eunomia-bpf/ebpfos/blob/b13f89eea/tools/componentizer/context/build_vq_work.py), [device-route consumer](https://github.com/eunomia-bpf/ebpfos/blob/072b381e/tools/componentizer/context/device_work_route_pass.cpp) and [owner-binding consumer](https://github.com/eunomia-bpf/ebpfos/blob/072b381e/tools/componentizer/context/vq_owner_bind_pass.cpp) establish the named byte offsets and the meanings of `none` and `direct`. The filter and kernel-build logs are build diagnostics. The linked historical experiment report records separate stock-load and live-guest runs; their outcomes are not executions of this build archive. The table-schema hold is resolved, while the current design has retired this native/eBPF workqueue coexistence mechanism.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 35 regular files and read 22 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [m3-virtnet-config-20261001.tar.gz.001.csv](m3-virtnet-config-20261001.tar.gz.001.csv).
