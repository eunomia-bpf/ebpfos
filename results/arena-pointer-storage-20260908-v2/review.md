# Upstream stored-pointer contract, 2026-09-08

Diagnostic PASS: array-map dereference rejected; arena dereference without cast rejected; arena with upstream address-space cast admitted and actually executed (71 JIT bytes, return 42, pointed-to word 41 -> 42). All cases ran in the same real four-vCPU guest. No performance or application continuity claim.

Command: `tests/arena-pointer-storage/run.sh .build/kernel-x86_64-arena-storage results/arena-pointer-storage-20260908-v2`. Build: separate copy of the retained compiler output; `kernel/scripts/config --file <copy>/.config -e NET`; `make -C kernel O=<absolute-copy> olddefconfig`; `make -C kernel O=<absolute-copy> -j8 bzImage`. Raw build log, complete config and content hashes accompany the UART and QEMU logs. Original compiler output and kernel sources were preserved.

The first attempt with networking disabled failed program admission before a verifier log; retained uncommitted under `results/arena-pointer-storage-20260908-v1/`. Upstream syscall test-run is compiled under CONFIG_NET (kernel/include/linux/bpf.h), so the executed diagnostic enables it. This is now part of the parent compiler config.

The probe explicitly encodes upstream BPF instructions to isolate the storage mechanism. It is not a compiler, replacement verifier, runtime interpreter or production canonical artifact. The result does not grant LLVM pointer provenance: arena reads still return scalars and address-space casting supplies containment, not per-object lifetime/authority. Next implementation is a source/LLVM-derived representation contract across stored pointers; blindly casting the current-task scalar is unsound.

Parent entry revision: 992d822b7bd2469e47302c81a9128479e6effbc4
Kernel revision: b9f21ad136a09594ec22f255f2c35e7c81fd9ba2
