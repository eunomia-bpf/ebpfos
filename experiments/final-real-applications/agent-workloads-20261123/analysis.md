# Retained Linux, LLVM and npm guest workload controls

These are input/runner controls for item 4, before any agent-proposed kernel
version. They do not complete the coding-agent experiment. The unchanged
c6426300d8 Native/AOT boots mount the existing read-only userland data disk,
with writable guest overlays, installed tools, four vCPUs pinned to host CPUs
0–3, 2048 MiB and four build/test jobs.

| Workload | Image/job | Guest wall seconds | Result |
| --- | --- | ---: | --- |
| Linux tools/lib/api | Native 2293 | 0.391420 | libapi.a, readelf success |
| LLVM 18.1.8 LLVMCore | Native 2291 | 110.133536 | libLLVMCore.a, readelf success |
| LLVMCore with KVM exit-IP observer | AOT 2303 | 95.722861 | libLLVMCore.a, readelf success |
| npm CLI 9.2.0 upstream tests | Native 2297 | 24.671748 | 4207 assertions passed, 1 failed, 2 skipped |

These separately scheduled controls are not alternating pairs; no speedup
is inferred from the LLVM times. Readers 2309–2312 retain zero paired
comparisons and the original build logs, metrics and ELF reports. Linux is
the tracked userland API library, not a new kernel build. LLVMCore is the
LLVM core library target, not a newly installed compiler/backend. Existing
workload binaries and frozen kernel images remain unchanged.

2290 first exposed an omitted shared Linux tools/lib/str_error_r.c input.
The common runner now stages tracked tools/lib/*.c into the writable overlay;
2293 passes without modifying the data disk. npm 2292 first failed because
the distro CLI lacked color-support. 2297 uses the retained upstream CLI and
its prepared dependencies, running the full upstream test command with
post-test hooks disabled. Its one failure is commands/pack.js, test "one
workspace": a request for workspace-a reaches registry.npmjs.org and fails
EAI_AGAIN. This remains a real failing control; no test was removed or
application code changed to make it pass.

Next: profile these workloads, have USECASE prepare actual component changes,
run the standalone item19 report before each version, then measure the scoped
changed arm and services. Those agent version runs have not been executed.
The existing libbpf ten-pair result is unchanged. No paper edits.

The [19:45 request status table](../../measure/restore-wait-20261123/case2/analysis.md)
explicitly records zero proposed kernel versions, no applicable item 19
verdict and no co-running service tails for each of these four controls.
The seconds above are guest workload time, not end-to-end coding-agent task
time. Earlier libbpf version verdicts do not fill these missing cells.
