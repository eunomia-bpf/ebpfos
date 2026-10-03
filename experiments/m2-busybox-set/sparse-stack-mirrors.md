# Private diagnostic stack mirrors, 2026-10-03

The generic entry-root compiler rule now retries finite graphs whose dense
stack mirrors exceed the existing allowance. After the established dense
and opaque-leaf choices fail, an internal diagnostic target can qualify by
the union of accessed eight-byte words. Pointer uses must remain modeled;
returned aliases, pointer merges, integer casts, unknown calls and dynamic
GEPs do not qualify. The logical objects retain their original layout and
complete initialization from unknown map contents, including padding.

The target is then inlined with ordinary LLVM passes:
`always-inline,function(sroa,early-cse,instcombine,simplifycfg,dse,sroa,instcombine)`.
They remove unused padding and can remove unobserved writes into private
mirrors and their unused input loads. No source function is hand-written or
special-cased. The word estimate is only a compiler selection hint; the
stock verifier still checks the emitted frame and remaining instructions.
The 4096-byte map extent, 16-key allowance, 504-byte caller estimate and
verifier limits remain unchanged. No kernel or map-ownership change is made.

The matching set contains 993 BusyBox-executed functions from
`results/u-busybox-cmpxchg8-20261003/trace/executed-functions.tsv`, image SHA-256
`1ace4c65b32ad5b0f781524ec9af8dea70dc4d1945145c9669e1d0a3b28b172e`, and
linked IR `/tmp/u-busybox-ipi-20261003/cmpxchg8-vmlinux.o.0.4.opt.bc`.
Both arms use entry-root base `2f39d319`, caller context `0c03b248`, machine
imports `c434c50b`, ABI `8f6cd71e` and target inlining `90eb351a`.
Other F/P/U, pruning, root-map, arena runtime and KOperation table inputs are
frozen from the existing `3a0298ea` stack. These are the measured frozen
inputs, rather than subsequent shared-checkout compiler changes. Clang/LLVM
is 18.1.3; the matching guest is Linux 7.1.8 with the stock verifier and
unchanged 1,000,000-instruction complexity limit.

The existing conservative raw-closure preflight policy remains unchanged:
724 unmapped-x86 exclusions were reused, and the remaining 269 functions
were extracted once, supplying identical unit IR to both arms. This run
does not test whether early LLVM optimization could clear any of those
preflight exclusions. All emitted objects were loaded afresh.

| Full matching arm | BPF compiled | Stock-verifier admitted |
| --- | ---: | ---: |
| Existing private caller layouts | 232/993 | 77/993 |
| Sparse mirror selection + ordinary LLVM optimization | 232/993 | 78/993 |
| Paired change | +0 | +1 |

`set_tracefs_inode_owner` is the only new admission. No compiled object or
previous admission is lost. Its five-object graph has 1232 bytes of dense
mirrored extents; the accessed-word estimate is 64 bytes. The control fails
on a scalar pointer dereference. In the candidate, ordinary optimization
removes the ownership assignments into the private inode and the input
reads needed only by those unobserved assignments; the resulting entry's
43 processed BPF instructions are admitted. This is admission of the
diagnostic caller contract, not evidence that native inode ownership
updates execute correctly or that their memory operations are verified.

Three other roots use the new selection and remain rejected:
`set_task_max_allowed_capacity` still has a scalar-pointer dereference;
`task_fork_fair` and `rcu_watching_snap_save` encounter the existing
`map is exclusively owned by another BPF program` gate (`-EBUSY`). An initial
full-copy variant with SROA alone gained no admissions and encountered the
same gate; the final ordinary LLVM pipeline removes unused allocations
where possible. The ownership gate was not relaxed.

The previous matching result was 230 compiled / 77 admitted. Fresh shared
extraction now compiles `_raw_read_lock` and `uprobe_munmap` in both arms,
where the previous extraction stopped on inline assembly. Those two shared
codegen gains are outside the paired rule effect. The new rule contributes
**+0 compiled / +1 admitted**; the latest candidate census is **232/78**.

The seven-function pilot was **7 compiled / 3 admitted → 7 compiled /
4 admitted**, also adding only `set_tracefs_inode_owner`. Host regressions
check sparse and negative-prefix layouts, preservation of unknown scalar
loads and branches, map-extent boundaries, and conservative fallback for
returned aliases, external targets and dense memory copies. Existing
pointer-field, graph, graph-argument, pointer-select, opaque-leaf and scalar
callee tests pass. These are compiler diagnostics, not verifier proofs or
native-equivalence checks.

Raw paired results, frozen source variants, objects, recipes, manifests and
KVM serial output are under
`results/s-busybox-sparse-layout-20261003/optimized/full/`. The replay recipe
is `paired-shared.py`, using frozen `run-driver.py`; `paired-counts.json`
and `newly-admitted.tsv` record the complete census. Each arm uses three
real KVM guests with four vCPUs and 100/100/32 cases. All six guests reached
`F_GUEST_END`, reported four CPUs and QEMU exit 0. After the completed
census, the minimal image reports unsupported final `ioperm` and an init
panic; the harness returns 1 because it expects a different debug-exit code.
This is complete loader evidence, not successful guest shutdown or source
body execution.

The existing image, linked IR and plugin build directory are reused. No
kernel build directory or image copy was added. Completed assembly is
compressed in place; obsolete diagnostic extraction and duplicate finished
guest filesystem trees are removed, retaining initramfs archives and logs.

These counts are stock-verifier admissions of synthetic caller inputs for
BusyBox-executed source functions. They do not measure composed BusyBox
execution, native-object takeover or a reduction in `D_L`. Arena compat
provides isolation, not verification.
