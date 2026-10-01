# Z: LLVM componentizer, eventfd first

The first compat target is unmodified pinned-kernel `fs/eventfd.c`; pipe follows. E2 reports 25 exact crossings in two families for `eventfd_ctx` (`experiments/e2-ownership/scale/eventfd.tsv`). This is a small test of the same boundary and synchronization problems as pipe. Arena compat gives isolation, not verification.

## Build route

`tools/componentizer/arch/ebpf/compile.py` builds the pinned source with `clang --target=bpf -mcpu=v3 -O2 -g -nostdinc -D__KERNEL__ -fpass-plugin=...` and the source `include/`, `include/uapi`, plus an out-of-tree `asm` overlay. It records the full commands in its output directory. The eventfd build, including its generated-header translation units, reuses 50 `asm-generic` headers and supplies 18 local headers (322 lines); [eventfd-arch-headers.txt](eventfd-arch-headers.txt) records each one. The generated config selects 64-bit, SMP, four CPUs, EVENTFD, thread-info-in-task, tiny RCU/SRCU, and HZ=250. `bounds.h` and `rq-offsets.h` are now generated from BPF-target pinned kernel C; `timeconst.h` comes from the pinned kernel's `timeconst.bc`. The fresh run at `results/z-eventfd-arch-final-20261001/` uses no x86 generated headers. This remains an arch front end, not a complete BPF kernel port.

The pass (`tools/componentizer/pipe_pass.cpp`) runs inside normal pinned x86 Kbuild and this BPF-target command. It inventories IR types, GEPs, calls, and layouts, then retains the read/write/poll/release closure through LLVM's `ExtractGVPass`. It uses the four file-operation names as manual entry input, not a source regex or handwritten per-function shim. The BPF arch run produced verified IR and a BPF ELF from unchanged eventfd source: `results/z-eventfd-arch-clean-20261001/` and `results/z-eventfd-arch-final-20261001/`. The IR inventory has 49 owned `eventfd_ctx` GEPs, 18 candidate foreign GEPs, 13 sync candidates, and seven allocation candidates. These are IR sites, not E2 exact crossings.

## Current limit

The package is a diagnostic ELF, not a component. Its four entries still take Linux pointers; owned `eventfd_ctx` remains in address space 0; core file/task fields remain direct loads; lock/wait/copy/lifetime calls are unresolved; it has no BPF program entry section. In a real four-vCPU KVM guest booting upstream Linux 7.1.8, libbpf stopped at `OPEN_FAIL -2` because `_copy_from_user` lacked BTF (`results/z-eventfd-kvm-20261001/guest.log`). The stock verifier was not reached. No eventfd oracle or execution claim follows from the ELF build.

The lock in `eventfd_ctx.wqh` currently has only a placeholder handle field in the BPF arch type. The pass must move the actual lock and wait state to kernel-side L1 services, preserving Linux's lock scope and ordering; no kernel lock struct may be stored in arena memory. E1's `bpf_ebpfos_effect_lock/unlock/wait/wake/poll` are candidate imports, but stable object-to-handle mapping and field-level migration are still manual inputs. The next passes must move owned fields to arena address space, turn E2 file/task crossings into typed handle imports, and lower loops and callbacks before a verifier load is possible.

Earlier pipe experiments and the separate pinned x86 Kbuild pass run remain in git history and `results/z-*20261001/`. Pipe is now the second target.
