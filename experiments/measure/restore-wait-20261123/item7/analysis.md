# Executed definitions observed by host perf KVM

Setup: successful AOT LLVMCore job 2303 on c6426300d8; the existing perf
attaches to the four actual vCPU TIDs on host CPUs 0–3. It records the
kvm:kvm_exit guest_rip tracepoint with -c 100. The requested marker window
is 95.71302034 seconds; frozen aot.vmlinux ELF function extents and runtime
_stext give slide zero. No image or toolchain build occurs.

| Observation | Count |
|---|---:|
| Guest instruction-address records | 1,599,204 |
| Mapped to ELF function extents | 698,780 |
| Outside mapped extents | 900,424 |
| Distinct mapped function start addresses | 996 |

One start address counts once; every ELF alias stays in the original
functions.csv. This is an exit-biased observed-definition lower bound, not
uniform-frequency sampling, full executed C-definition coverage, or a
change to any published six-number definition. Unmapped records can include
userspace and dynamically generated code; they are not failed or unexecuted
functions. Attachment latency and unestablished loss coverage prevent an
extrapolation. SIGINT ends perf (-2); perf script succeeds.

PMU control 2298's 385 host vmx_vmexit samples are excluded, with guest count
unknown, not zero. LTP/kselftest and other workload guest-IP populations
remain unmeasured. Existing raw perf data, trace format, pins and symbol
rows remain at the original executed-llvm-20261123 paths.
