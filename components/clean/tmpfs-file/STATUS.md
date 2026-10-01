# Clean tmpfs file status

- Works: bounded 64 KiB BPF state machine for read/write, O_APPEND, llseek, fsync and release; host Clang BPF build passed in `results/tmpfs-clean-20261001/`.
- Migration helper: non-consuming `pread` snapshot, array-map import/export; host memfd test passed and checked that the open-file offset stays unchanged.
- Raw evidence: `results/tmpfs-clean-20261001/tmpfs_file.bpf.o`, `test_export`. No KVM execution or stock-verifier load has occurred yet.
- Integration gap: current E3 route passes only a byte count and does not route offset/append/llseek/fsync/release. `README.md` specifies the ABI needed for the BusyBox closure oracle; no zero-Linux-entry claim is made.
- Next: real 4-vCPU KVM verifier-load and routed `/hello` plus append oracle after the generic route supplies the required per-call context.
