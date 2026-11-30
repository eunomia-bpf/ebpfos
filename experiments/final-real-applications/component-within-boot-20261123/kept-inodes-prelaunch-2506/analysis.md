# Kept-inode diagnostic prelaunch, job2506

Question: can the existing kept-inode callback witness run with the restored Native package?

The command passed its shell dry-run, but failed before guest launch while staging libcomponent.so. Upstream changed tools.toolchain.HOME to the ignored project path .build/toolchain; this checkout lacked the local alias to the sole retained toolchain. The library remains at /workspaces/.agent-state/toolchain/llvm-bpf/bin/libcomponent.so. A symlink now exposes that same build through .build/toolchain; no library, compiler or image was built or copied. Worker/receipt are retained here. This attempt executed zero guests and supplies no callback outcome. Frozen CC/LD/AR counts are0/0/0. The next attempt uses a new raw run name and identical workload/settings.
