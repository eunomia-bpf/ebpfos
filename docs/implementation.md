# Implementation TODO

The current work follows [the design's staged plan](design/README.md). Rules live in [AGENTS.md](../AGENTS.md); acceptance evidence lives in [acceptance-pocs.md](acceptance-pocs.md). Earlier phases and lane reports are preserved in [history](history/2026-10-25-implementation-before-organization.md).

## Goal

The minimal kernel that runs BusyBox, compiled automatically from unmodified
Linux source into verified eBPF components, boots and runs BusyBox with no
native kernel code except KOperations; then larger configurations.

## Headline

Two levels, both from the whole-image batch (lane WK,
`experiments/wk-whole-kernel/STATUS.md`): functions admitted on their own
out of the image's IR functions (the gradient), and closure-complete
functions (every member of the call closure admitted, no external native
dependency); then whether the kernel boots and runs BusyBox as eBPF.

## Current phase

1. **Organization pass: done 2026-10-25** (ORG).
2. **Dyn link completion**, following [the staged design](design/README.md):
   - Whole-image relinkability (F1) and bindability (F2) measurements.
   - Per-object binding for more operations tables: inode, socket and scheduler class.
   - The layout-change epoch with migration from [Components, data and versions](design.md#components-data-and-versions).
   - Per-task transition for changed units.
   - One library and one command as the user interface.
   - Evaluate switch time and per-call cost against livepatch and a trampoline baseline, and per-process benefit on real workloads.
3. **The verified tier's whole-image failure table**, ranked by class, with the verifier-scope options A–F applied first ([design](design/verifier-scope.md)), with one generic compiler rule or one generic, upstreamable verifier rule per class, accepted by whole-image gain ([AGENTS.md](../AGENTS.md#work-rules)).
4. **Restore the census to at least 3,707**, using the frozen lists and reporting losses. The current measured count remains in [WK STATUS](../experiments/wk-whole-kernel/STATUS.md) until a complete rerun replaces it.

## Lanes

| Lane | Current work (priority order, 2026-10-27) |
|---|---|
| P | Unblock callers: a function with assembly that has no KOperation (CLI, STI, PUSH, POP and others, about 150) stays native as a whole, joins the declared native set, and its callers compile against it through the native boundary. Unclosed indirect calls follow option C (2,205). Then options A–D. |
| U | First the low-level PoC: relink, live and in place, the syscall entry C path (`do_syscall_64`), the page-fault handler (`exc_page_fault` → `do_user_addr_fault`), the context-switch C part (`__switch_to`) and the virtio-blk request path, each with a native version built from source, through the same link form. Assembly stays native. Run a workload, compare with native, then restore. Then `%gs` per-CPU (existing inline per-CPU KOperations only; otherwise the function stays native). No new KOperation work. |
| RT | Components: automatic discovery (operations tables, syscall groups, Kconfig objects, subsystems), component versions, and the library and command (list, load, link, bind, update, unlink). |
| V | Components in the kernel: a multi-target component bpf_link over journals (create, `BPF_LINK_UPDATE`, detach, pin), per-process selection by cgroup, bpftool listing, then the migration epoch for owned types. |
| WK | Census reported by tier, after each unblocking step; component-level evaluation (scheduler class, ramfs, socket protocol) against livepatch and sched_ext. |
