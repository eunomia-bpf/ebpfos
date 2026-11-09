# Automatic private pread chain: current compilation and admission

## Question and setup

Can the compiler generate and load a private pread chain from unmodified Linux
function bodies under the recorded file-operations assumption? Does that path
beat stock Linux on a long-lived tmpfs descriptor? This report completes source
compilation and real admission; workload timing and publication remain next.

Job 216 ran compiler code at main 6202ce7b97 in the persistent isolation tree
/workspaces/store/trees/edit-loop-native. Its pipeline checkout pinned kernel
882409f43, while the consumed Native image and matching linked-ir.preopt.bc
were retained from job172 at cb8296aabf (recorded kernel df6f45e48b). The job
did not rebuild Native to the pipeline checkout pin. Those retained products
supply the measured code, data layout, BTF and guest kernel.
The ordinary configuration optimizes for size and uses Clang18 full LTO. This
cohort replaces the lost historical input; historical stock/O2 measurements do
not supply its baseline. No full-image compilation was required by this job.

The existing version-object compiler substitutes file.f_op at byte8 with the
original shmem_file_operations, under the selected pread scope's promise.
The existing dependency walker discovers the private closure, including callback
values referenced through data. LLVM owns inlining and optimization. Shared data
names and entry ABI remain. The existing Source-unit make stages, census,
verifier-first loader, trusted retry and upstream JIT produce the final objects.
No handwritten kernel path, member list, check, hash or deletion was added.

## Results

| Arm | Source compilation | Real KVM tier | Ordinary verifier first diagnostic | Root JIT bytes |
|---|---|---|---|---:|
| Generic private chain | compiled | trusted | unreachable insn 75647, -EINVAL | 4672 |
| Specialized private chain | compiled | trusted | unreachable insn 77390, -EINVAL | 28576 |

Both loads report load_error=0. Ordinary verification rejects both; successful
trusted loading establishes feasibility at that tier, not static verification.
The existing selected/peer/volatile host fixture passes, with both recorded field
substitutions applied. It is a compiler control, separate from guest execution.

The optimized specialized vfs_read calls shmem_file_read_iter directly. Final
compiler source-origin metadata places both vfs_read and shmem_file_read_iter
inside the emitted syscall body. The generic syscall contains vfs_read but not
the private shmem callback. Thus source-to-BPF packaging retains the intended
private hot-chain specialization; the next workload must establish execution,
byte/error results and scoped publication/restoration. Metadata is not dynamic
execution evidence. The loader exports 708 and714 private bodies respectively;
these are this experiment's programs, not whole-image coverage figures.

Job213 failed at the host C++ build because LLVM18 removed the legacy cleanup
factories. Shared fix00eb05447a switched to LLVM's module pass manager; job216
reused it. Job216 completed the control in5s and source/admission in1623s. These
are setup costs, not workload performance. admission.csv retains the small
extract, and source.py report --tree TREE recomputes it from the raw loader
outputs and existing compiler source-origin records.

## Evidence, limits and next result

Raw: TREE/raw/steps-special-retry-20261109 and TREE/raw/specialization.
Reusable products: TREE/inputs/usecases/specialization. Queue receipt:
/workspaces/store/queue/job-216/trials/1794242746190578783/receipt.json.
The stock image from the earlier cohort is unavailable here. The matched stock
baseline, alternating boots, retired instructions, I/Os, cache/TLB events and
peer cost remain unmeasured. No speedup or ratio follows from these loads.

Run status: valid compilation/admission preflight. Tested performance hypothesis:
inconclusive. Research role: dependency for the decisive stock comparison.
Continue on the existing Native image at the actual trusted tier, with owner
restoration before the filesystem assumption changes, then measure the separate
file and process scopes. Retain every reversal and unsupported PMU event.

## First live preflight and Native input drift

Job219 at5e919bc5b3 booted both arms and retained byte-checked original reads
before and after the attempted publication. Both selected commands returned1;
publication was never attempted. The live loader reports -ENOENT for the
kernel symbol .str.4.28209. These are failed preflights, not timed specialized
reads. preflight.csv retains the two failures. Raw output remains under
TREE/raw/specialization/preflight/{generic,specialized}/guest.

The shared Native image and preoptimization input had changed at17:20 during
job217; the retained specialized program was packaged at17:12 and its generated
source dated16:48. The symbol is absent from the current Native symbol table.
Job216's earlier successful admission and this later live failure therefore
belong to different Native inputs. Their timings and tiers are not pooled.

Fix008a511537 makes live preflight depend on current prepared source, Native BTF
and callable-symbol facts. Per-arm packages are make targets; unchanged generated
bitcode retains its time. The controller propagates the existing selected-command
exit code instead of reporting the guest transport's completion as success. New
preflights keep separate dated raw directories. Job222 retries this path through
the existing queue and tree lock; its result is pending. This repair adds no
compiler, verifier or kernel runtime guard.
