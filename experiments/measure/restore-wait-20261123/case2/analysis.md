# Coding-agent workload status

Question: which requested Linux/LLVM/npm agent results exist? The four
retained controls use installed tools in the unchanged c6426300d8 guest,
2 GiB/four vCPUs, pinned host CPUs 0–3. No kernel/backend build occurs.

| Workload | Image/job | Guest task seconds | Result | Proposed versions / item 19 / service tails |
|---|---|---:|---|---|
| Linux tools/lib/api | Native 2293 | 0.391420 | Valid libapi.a | 0 / not run / not recorded |
| LLVMCore 18.1.8 | Native 2291 | 110.133536 | Valid libLLVMCore.a | 0 / not run / not recorded |
| LLVMCore with guest-IP capture | AOT 2303 | 95.722861 | Valid libLLVMCore.a | 0 / not run / not recorded |
| npm CLI 9.2.0 tests | Native 2297 | 24.671748 | 4,207 pass, 1 fail, 2 skip | 0 / not run / not recorded |

The npm failure is commands/pack.js, one workspace, registry EAI_AGAIN; it
remains a failure. Linux means a userland library, not a new kernel image;
LLVMCore means a library target, not a replacement installed compiler.
These are separately scheduled single controls, not paired speedups or
completed coding-agent tasks. The earlier libbpf changed-version runs are
a separate population and do not supply checker verdicts for these rows.

Still missing: profiling each task, an actual USECASE-proposed source
component version, the standalone item 19 report for every attempted
version, the scoped retain/rollback decision, end-to-end agent task time,
and nginx/Pg tails beside that task. No version has a fabricated pass
verdict, and no missing tail is represented as zero. Original full logs,
ELF validation and host/memory observations are in agent-workloads-20261123.
