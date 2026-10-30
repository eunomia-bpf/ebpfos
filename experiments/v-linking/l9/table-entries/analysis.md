# Callable table entries without text patches

Question: can the existing component loader publish table-callable programs
without asking for an independent patchable entry in their native functions?

Setup: Linux 7.1.8 in real KVM, built with Ubuntu Clang/LLVM 18.1.3 from kernel
`da9bb376` plus the uncommitted synchronous mapping experiment. The module and
image match. Their distinct prepared pahole v1.31 binaries and the existing
packager/controller commands are recorded in `config.json`. The fixture marks
its callback bodies `no_instrument_function`; a guest check confirms the original
callback has no patchable entry. Replacement bodies are source-built staged
Native diagnostics, not verified eBPF. The cgroup selection rule uses the kernel
verifier. No padding, reserved entries or callback instrumentation is added.

The component loader now distinguishes callable programs from native text
targets. An explicitly supplied `entry_bindings` list names the complete text
target set; callable entries absent from it remain available to generated table
bindings. An absent list retains the existing same-name text-target default.
The C API expresses a table-only entry with a NULL target. Loading, updates and
retirement continue through the existing component library and kernel links.
The multi-component entry view and its Python target catalog follow the same
text-target distinction; table migration epochs remain unsupported.

| Control | Result |
|---|---|
| Real ELF/libbpf table-only and mixed-entry declarations | Pass |
| Provider BTF callback path controls | Pass |
| Original callback has no patchable entry | Pass |
| Global table publication has no text targets | Pass |
| Global table update and detach restore expected behavior | Pass |
| Per-view selection preserves the original table address | Pass |
| Rule rollback restores an existing handle | Pass |
| Final module release | Pass |

Raw guest output is under `results/autobind-l9/table-entry-kvm/`; unit output is
`results/autobind-l9/table-entry-loader-unit.log`. The global control uses the
legacy owner handoff. The per-view control uses the pending mapping backend
and observes the original table pointer throughout. These are separate arms of
the existing generated-operations test and controller.

Limits: the prepared component records exercise this loader primitive; they
are not automatically republished whole-image holders. Compiler discovery and
live-image table publication still need to be joined. The mapping backend stays
uncommitted because its broader deferred-origin acceptance test fails, as
recorded in the mapping experiment. This control exercises fixture methods,
not the complete real ext4, socket, scheduler and workqueue acceptance workload.
It establishes no whole-kernel instruction or verification proof and reports
no coverage or performance measurement.

Conclusion: callable table programs can be loaded and published without native
text targets, including when the native callback has no patchable entry. This
removes a loader obstacle to private-holder publication. Automatic holder
republishing and deferred inheritance remain necessary before L9 is complete.
