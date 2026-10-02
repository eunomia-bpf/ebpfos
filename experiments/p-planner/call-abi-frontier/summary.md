# BPF call ABI frontier in the fixed whole-tree round (2026-10-02)

An LLVM IR audit of the saved round-16 `bound.ll` objects found 79 calls with
more than five arguments across all 26 components whose first codegen stop
was `bpf_call_abi`. Every first `too many arguments` diagnostic matches an IR
call at the same function and debug location:

| First stop | Components | Call |
|---|---:|---|
| `dir_context.actor` via `dir_emit*` in `include/linux/fs.h` | 21 | Indirect, 6 arguments |
| `show_vma_header_prefix` in `fs/proc/task_mmu.c` | 4 | Direct, 7 arguments |
| Hugetlbfs tracepoint probe in `include/trace/events/hugetlbfs.h` | 1 | Indirect, 6 arguments |

Across those closures, 63 over-limit calls load an indirect target: 62 are
the directory actor and one is the tracepoint probe. The other 16 are direct
calls: `proc_fill_cache` (8), `show_vma_header_prefix` (4), FAT helpers (3),
and `__ext4_check_dir_entry` (1). Arity is 6 for 66 calls, 7 for 12, and 9
for one. Raw per-call and first-error reports are under
`results/p-call-abi-20261002/audit/`.

The directory actor is a runtime callback in a shared core object; an
equivalent typed callback binding or call-frame design is needed before it
can cross the component boundary. The direct calls are separate ABI cases.
This audit changes no IR, bytecode, verifier behavior, or contract. It is
static codegen diagnosis, not KVM execution or admission. The fixed round-16
baseline remains 35/139 BPF ELF, 0/139 verifier passes and 0 takeovers.
