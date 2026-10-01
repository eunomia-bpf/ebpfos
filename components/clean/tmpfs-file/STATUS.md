# Clean tmpfs file status

- Works: bounded 64 KiB BPF state machine for read/write, O_APPEND, llseek, fsync and release; host Clang BPF build passed in `results/tmpfs-clean-20261001/`.
- Migration helper: non-consuming `pread` snapshot, array-map import/export; host memfd test passed and checked that the open-file offset stays unchanged.
- Raw evidence: host `results/tmpfs-clean-20261001/`; real 4-vCPU/1 GiB KVM stock-verifier load passed at `results/tmpfs-clean-kvm-20261001T091727Z/` (tmpfs snapshot seven bytes, live offset unchanged). First load's explicit map-bound rejection is at `results/tmpfs-clean-kvm-20261001T091627Z/`; source index proof fixed it without changing the verifier.
- Integration gap: current E3 route passes only a byte count and does not route offset/append/llseek/fsync/release. `README.md` specifies the ABI needed for the BusyBox closure oracle; no zero-Linux-entry claim is made.
- Next: routed `/hello` plus append oracle and retired-entry counter after the generic route supplies the required per-call context; then exercise live replacement and rollback with E3/R.
