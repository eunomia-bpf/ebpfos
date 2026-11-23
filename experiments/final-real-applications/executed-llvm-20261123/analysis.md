# Observed guest instruction addresses during LLVMCore compilation

Item 7 control, kernel c6426300d8, frozen AOT image, installed-toolchain
LLVMCore workload, 2048 MiB/four vCPUs pinned to host CPUs 0–3. Job 2303
finishes the guest build and ELF validation successfully.

| Observation | Value |
| --- | ---: |
| Requested capture window | 95.71302034 seconds |
| KVM exit sample period | 100 exits |
| Recorded guest_rip samples | 1,599,204 |
| Samples mapped to ELF function extents | 698,780 |
| Distinct mapped ELF function start addresses | 996 |
| Samples outside mapped image function extents | 900,424 |
| Runtime/image _stext slide | 0 |

The observer attaches perf to the four actual vCPU TIDs between workload
markers. It records the existing kvm:kvm_exit tracepoint and reads guest_rip.
Its trace format, command and raw perf.data remain under
raw/executed-llvm-exit-aot-20261123/cycle-00/aot. Mapping uses the frozen
aot.vmlinux STT_FUNC extents and guest /proc/kallsyms _stext correspondence.
One address is counted once; all ELF aliases remain in functions.csv.
Guest build outputs and per-arm host/memory context are in the adjacent
agent-workloads-20261123/llvm-aot control.

This is an exit-biased execution lower bound, not uniform CPU sampling, a
complete executed-definition census or a redefinition of any six-number row.
The 900,424 unmapped samples are not classified as failures or unexecuted
functions; they can include guest userspace and code outside this ELF. The
requested window includes attachment latency; there is no startup gate or
timing correction. perf exits on the observer's SIGINT (-2), and perf script
returns zero. The raw trace is retained. No frozen image is changed.

PMU control 2298 actually sampled 385 host vmx_vmexit addresses, marked K,
rather than guest-kernel records. Corrected reader 2302 reports its guest
definition count as unknown. It is excluded from the 996. Linux's
[perf script documentation](https://github.com/torvalds/linux/blob/master/tools/perf/Documentation/perf-script.txt)
distinguishes K (host kernel) from G (guest kernel). This is a report/observer
repair, not a new loader or verifier check.

LTP, kselftest and other real-application sampling arms remain to run.
No paper files were edited.
