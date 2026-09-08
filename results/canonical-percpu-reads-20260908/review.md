# Canonical per-CPU reads (v61)

195 authenticated directly rooted GS memory-read operations now emit their
actual BPF loads. CPU specialization changes only the storage address; no
pointer identity or loaded value is inferred or substituted. The operation
width/template, per-CPU source-symbol extent, map relocation and straight-line
argument edge bind the lowering. Ambiguous/unsupported shapes remain unresolved.
55 focused tests passed, including all four widths, changed CPU storage,
branch-entry ambiguity, descriptor corruption, donor ownership and bounds.

The real four-vCPU KVM compiler fails after 472 processed instructions. Trace
115198 loads the actual current-task value into scalar R0; trace 115199 rejects
its offset-1360 task-field read. This replaces the previously fabricated map
base result. No JIT artifact or BusyBox success. Raw command, exact identities,
stdout and failure status are in sibling
upstream-jit-busybox-compiler-20260908-canonical-percpu-reads-v61.

The existing v60 image, pinned compiler kernel and historical v32 runtime were
reused; this is incremental compiler evidence, not the authoritative workload
gate. Next is a task-object lifetime/identity contract for stored pointers and
credential access. Other projections and runtime publication remain unresolved.

Current AGENTS.md, docs/implementation.md, project milestone skill and supervisor
prompt retain direct execution/recovery and explicit-path dirty-tree rules.
No competing worker was active; unrelated dirty files and kernel were preserved.
