# Affine loop indices in diagnostic layouts, 2026-10-03

The generic entry-root rule now bounds a positive, signed-nonwrapping affine
loop index using LLVM ScalarEvolution's initial and exact final values.
Their range is intersected with the existing context-free SCEV range. The
GEP must be inside the recurrence's loop, which must have a single exiting
block. This retains correlations lost by the ordinary range without changing
the source GEP, loop, branch or memory operation. Unknown or empty ranges,
out-of-bounds indices and access sets above the existing eight-slot allowance
keep the established fallback. Map extents, keys, stack allowances and stock
verifier limits are unchanged; no kernel change is made.

The targeted blocker class was scalar-pointer dereference failures: 28
functions in the previous paired census. A finite-integer-expression trial
changed none of their layouts and was discarded. The endpoint rule changes
only `rcu_segcblist_accelerate` among all 269 freshly attempted roots in this
full pair. Its loop starts at 2 or 3 and ends at 3, while the ordinary SCEV
range also included 4, outside the four-element array. The new finite layout
has a 120-byte parent, four pointer fields, eight objects and a 144-byte
caller-stack estimate. Complete unknown map contents initialize the mirrors;
child pointers come from checked lookups. In the control a loaded pointer is
scalar and its dereference fails. The candidate passes the stock verifier
with 243 processed instructions and 16 total states.

The set is the same 993 BusyBox-executed functions from
`results/u-busybox-cmpxchg8-20261003/trace/executed-functions.tsv`, image SHA-256
`1ace4c65b32ad5b0f781524ec9af8dea70dc4d1945145c9669e1d0a3b28b172e`, and
linked IR `/tmp/u-busybox-ipi-20261003/cmpxchg8-vmlinux.o.0.4.opt.bc`.
Both arms freeze root base `8dfd30c0`, context `0c03b248`, machine imports
`c434c50b`, ABI `8f6cd71e`, and target inlining `90eb351a`. The F/P/U,
pruning, map, arena and operation-table inputs remain from the existing
`3a0298ea` experiment stack. Both additionally use the committed standard
entry O2 rule (`8291905f`, defaulted in `174d7f7d`), with its codegen fallback;
the orchestration source is frozen at `8dfd30c0`. Clang/LLVM is Ubuntu 18.1.3
and the guest is Linux 7.1.8 with the stock verifier and unchanged
1,000,000-instruction complexity limit.

The existing conservative raw-closure preflight policy is unchanged. Its
724 unmapped-x86 exclusions were reused; the other 269 functions were split
once and identical unit IR was supplied to both arms. Every emitted object
was freshly loaded on the matching image.

| Full matching arm | BPF compiled | Stock-verifier admitted |
| --- | ---: | ---: |
| Existing layouts + standard entry O2 | 237/993 | 87/993 |
| Loop endpoint layout + standard entry O2 | 237/993 | 88/993 |
| Paired rule change | +0 | +1 |

`rcu_segcblist_accelerate` is the only new admission. No compiled object or
admission is lost. All 78 admissions from the preceding S census remain.
That preceding result was 232 compiled / 78 admitted without entry O2. Both
new arms share six codegen gains (`___task_rq_lock`, `kick_process`,
`ktime_get_with_offset`, `ktime_get`, `vfs_getattr_nosec`, `get_fs_type`) and
one loss (`uprobe_munmap`, inline assembly). These shared differences and
the O2 admissions are outside the new rule's **+0 compiled / +1 admitted**
effect. The seven-function pilot was **7/4 → 7/5**, with the same sole gain.

The initial full table appeared to lose `inode_init_owner`. Both objects are
byte-identical and both raw logs show `PROGRAM ... PASS`, `LOAD_RESULT 0`
and case return 0. A complete kernel RCU-stall stack dump interrupted the
candidate's return record between `__unit__clo` and `sure 0`. The frozen
reader now rejoins that observed diagnostic within a case, requiring the
positive program status, zero load result and exact reconstructed case
return. Re-parsing changes only that false failure; original tables and
serial logs are retained. Parser checks cover every split point and reject
failed program or load status. This correction is in the frozen replay
reader, not the concurrently edited shared runner.

Host regressions check correlated endpoints, narrower slot selection in a
larger array, unknown and multiple exits, out-of-bounds starts, and wide
access sets. They check that target instructions, including volatile reads
and loops, remain intact at the root pass. Existing pointer, graph, argument,
select, opaque-leaf, scalar-callee and sparse-mirror regressions also pass.
These are compiler diagnostics, not native-equivalence or verifier proofs.

Raw coverage, objects, frozen sources, recipes and complete KVM serial logs
are in `results/s-busybox-loop-indices-20261003/full/`, including
`paired-counts.json`, `newly-admitted.tsv`, `parser-repair.txt`,
`coverage-original-parser.tsv` in each arm, and replay `paired-shared.py`.
The six real four-vCPU guests load 100/100/37 objects per arm. All reach
`F_GUEST_END`, report four CPUs and QEMU exit 0. One guest reports the RCU
stall above. After the census the minimal image reports unsupported final
`ioperm` and an init panic; the harness returns 1 because it expects another
debug-exit code. These are completed loader runs, not successful guest
shutdown or execution of the source bodies.

The existing image, linked IR and plugin build directory are reused. No
kernel build directory or image copy was added. Completed assembly is
compressed in place; obsolete diagnostic extraction and duplicate finished
guest filesystems are removed while retaining initramfs archives and logs.

This measures stock-verifier admission of synthetic caller inputs for
BusyBox-executed source functions. It establishes neither native object
ownership nor live composed BusyBox execution or a reduction in `D_L`.
Arena compat provides isolation, not verification.
