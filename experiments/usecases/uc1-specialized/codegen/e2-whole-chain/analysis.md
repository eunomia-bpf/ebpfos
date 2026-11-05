# E2 compiler generation checkpoint

## Question

Can the existing compiler generate a whole private pread path from ordinary unmodified Linux source under a stable file-operations assumption? Does the admitted result beat stock? This checkpoint establishes LLVM generation only. E2 admission, binding, restoration and workload performance remain unfinished.

## Setup

The existing version-object module now accepts a recorded pointer-field value and exposes prepared private definitions to LLVM's normal optimizer. It retains entry signatures, shared data names, original loads for LLVM's effect handling, and explicit source inline attributes. It adds no assumption validation, refusal, guard, wrapper or kernel runtime path. Legacy scalar-argument and force-inline options remain unchanged.

The actual input comes from E4's support-native O2/full-LTO frontend objects. A cached upstream LLD link produced its preoptimization IR. The unused native-code emission tail was stopped after that snapshot existed; no new completed kernel build is claimed. Upstream extraction retained __x64_sys_pread64, vfs_read, the shmem read callback and actual operations-table initializer. The matching native layout places file.f_op at byte8. The stable assumption applies to every reached vfs_read file in the selected pread scope; size, position and descriptor number remain variable. The generator applies it before namespacing private definitions.

The pread entry avoids applying a tmpfs assumption to the publisher's ordinary pipe reads. An eventual SQLite run must use an upstream static executable on both baselines, and every post-publication publisher/worker pread must satisfy the assumption. Exact database, commands and oracles must be frozen before timing. plan-review.md records independent admission of compiler/admission preflight and the remaining timing repairs.

## Results

| Observation | Result | Scope |
|---|---|---|
| C++ generator build | exit0 | Host build; no new kernel check |
| Original/transformed native fixture | both exit0 | Signed-input checksum, distinct selected/peer tables and volatile field; host fixture only |
| Matching input graph | pread64 calls vfs_read | e2-input-pread.ll |
| Automatic field propagation | matching source loads substituted | e2-matched-pread-assumption.log |
| Normal LLVM optimization | exit0;77.12s wall;5156752KiB maximum RSS | e2-matched-pread-opt.log; shared host |
| Generated syscall body | direct call to uc1_e2_shmem_file_read_iter | e2-optimized-pread.ll; vfs_read path inlined |
| BPF source compilation and admission | incomplete | No normal tier or kernel execution result |
| Performance against stock | not run | No gain, zero gain or reversal inferred |

The first development variant forced alwaysinline across helpers, grew to about8GiB RSS and was stopped. The final chain mode preserves source attributes and uses LLVM's ordinary cost model; the separate legacy force-inline option is unchanged. Earlier Os/GUESS frame-source probes are development evidence and are not publishable over the matching E4 image.

The source-compilation attempt was stopped after the node memory readback fell below the required heavy-job threshold. The extractor completed and its small units were recovered for one-worker lowering. The recovered durable continuation log now establishes a setup failure: the retained profile lacks source-control.so, so CompileResults initialization raises FileNotFoundError before lowering. This supersedes the earlier missing-receipt description; it is not a compiler/JIT refusal or a native fallback decision. UC1's one-worker Source attempt started around07:03, after the operator-reported06:17 and06:28 Python OOM victims. The continuing KVM export controller does not identify those victims; exact PID attribution remains unknown.

## Limits and conclusion

The committed compiler mechanism and durable text logs survived the container restart. The matched IR snapshot, optimized modules, extracted units and compiler binaries were only under /var/tmp and were lost. That snapshot should have been archived immediately; reproducing this input now needs source reconstruction. Canonical common-BPF archive and baseline images remain durable.

The operator's kernel-log evidence establishes that the Workspace was OOM-killed at07:13, terminating every job. The later EnvBuilder startup snapshot failure at /var/tmp/source-speed-256-c821/separate/15/assembly.bc is a separate Error/exit1 restart, not an alternative explanation for the07:13 OOM. No other lane's scratch or infrastructure configuration was modified by this lane. Wait for Coder agent startup before creating volatile work; future Source runs use the existing streamed driver and at most six workers, with the operator's separate available-memory prerequisite before overlapping rung1.

Generation is automatic from ordinary Linux IR, not a handwritten replacement body. The generated LLVM syscall reaches the private shmem callback, but final BPF native-import binding could still cut that path and must be inspected. No static admission, live assumption retirement, whole-AOT superiority or performance benefit follows. Specialization itself is not novel. Preserve the existing E4 policy result separately; resume the common frame exports/five pairs and matched E1 AOT arm, then complete E2 preflight and its stock comparison.
