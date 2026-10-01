# M3 null_blk (2026-10-01)

- Unchanged `drivers/block/null_blk/main.c` compiles to BPF LLVM IR with Clang 18.1.3 when the shared source driver supplies `MODULE` and `KBUILD_MODNAME`; raw `results/m3-nullblk-20261001/source-module/`. A source-derived no-storage `null_process_cmd` provider builds to 15 BPF instructions with no foreign relocations (`results/m3-nullblk-20261001/provider-build/`). LLVM specializes the configured `memory_backed=0`, `badblocks.shift=-1` path to success; this is a host diagnostic until stock-verifier and live KVM execution pass. No arena is used.
- The BTF generator resolves `blk_mq_ops.queue_rq` from the current vmlinux and reproduces the generated route header (`results/m3-nullblk-20261001/mqops-generated.h`). The generic route and dd workload remain under KVM validation.
- Incremental cost so far: 0 L1 effects, 0 arch headers, 4 source-driver module-identity lines; route and adapter cost to be recorded after validation.
- Next: boot null_blk with no page storage, test dd under native, absent-provider fallback, source provider and return to native; report exact route entry counts.
