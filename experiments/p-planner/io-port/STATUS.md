# Matching-image BusyBox port-I/O lowering

- Works: the exact x86 `inb`/`outb` 8-bit inline-asm forms lower to generic L1 port-I/O kfuncs. Generated declarations carry `.ksyms` BTF metadata, and the guest resolves both kfuncs.
- Raw evidence: `results/p-port-busybox-20261002/` (ignored), especially `control/coverage.tsv`, `port-btf-paired/coverage.tsv`, and `port-btf-paired/guests/0/guest.log`.
- Image: SHA-256 `9ca0983c1b0fda29c4252b4d64e6e145103fe359f84e12026ff20e687251364a`, with matching whole-kernel IR in `/tmp/p-port-lto-20261002/lto-vmlinux.o.0.4.opt.bc`. BusyBox KVM trace selected 1,030 exact IR functions, with zero trace drops or overruns.
- Compiler: Clang/LLVM 18.1.3. Both arms used the same image, IR, selected functions, kernel BTF IDs, and saved compiler pass snapshot. Only the two port-form table rows differed.
- Control: **109/1,030 BPF compiled; 15/1,030 stock-verifier admitted**. Port rule: **111/1,030 BPF compiled; 15/1,030 admitted**. The only changed functions are `io_serial_in` and `io_serial_out`, both newly compiled.
- The two BPF objects resolve their kfuncs in the real four-vCPU KVM guest, then the stock verifier rejects a null device-structure dereference supplied by the synthetic entry probe. Their verified count remains zero. This load test does not execute their port-I/O calls; it makes no live-execution claim. Arena isolation is not verification.
- Next: carry a verifier-typed device handle into the entry contract for these serial functions; preserve the stock verifier's invalid-access rejection until that contract exists.
