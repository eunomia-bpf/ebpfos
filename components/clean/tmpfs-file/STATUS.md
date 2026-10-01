# Clean tmpfs file status

- Works: bounded 64 KiB BPF state machine for read/write, O_APPEND, llseek, fsync and release; host Clang BPF build passed in `results/tmpfs-clean-20261001/`.
- Migration helper: non-consuming `pread` snapshot, array-map import/export; host memfd test passed and checked that the open-file offset stays unchanged.
- Raw evidence: host `results/tmpfs-clean-20261001/`; real 4-vCPU/1 GiB KVM stock-verifier load and map roundtrip passed at `results/tmpfs-clean-kvm-20261001T091959Z/`. Generic route in Linux mode read and appended successfully with exactly two counted Linux entries at `results/tmpfs-clean-kvm-20261001T092049Z/`.
- First load's explicit map-bound rejection is at `results/tmpfs-clean-kvm-20261001T091627Z/`; source index proof fixed it without changing the verifier. A later BTF extraction raced another lane's `vmlinux` build at `results/tmpfs-clean-kvm-20261001T091934Z/`; subsequent run passed.
- Integration gap: E3's BTF generator confirms IDs 1/2, but the current route passes only a byte count, lacks offset/append/llseek/fsync, always calls original release, and counts only read/write native entries. `README.md` specifies the ABI; no component-mode or `D_L=0` claim is made.
- Next: routed `/hello` plus append oracle and retired-entry counter after the generic route supplies the required per-call context; then exercise live replacement and rollback with E3/R.
