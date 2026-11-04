# BusyBox pointer requirements and missing lock bindings

WK's latest completed open-boundary run leaves **26 U ownership failures**,
the largest current U group. The complete source screen finds **17 formal
argument cases, six stored or CPU pointer cases, two callback containers and
one merged list pointer**. [Every selected root and operand](data.csv) is
recorded. This is a source diagnosis of existing KVM verdicts: **zero new
admissions**, no new KVM calls and no execution claim.

The previous 31-function bucket combined different causes. In WK's 093522Z
run it comprised 20 ownership failures and 11 lock-binding failures. The
112157Z run has 26 ownership failures and 11 lock-binding failures. These
counts use WK's normalized causes; missing native exports are not pointer
lifetime rejections. Compiler, image and native definition changed between
runs, so the increase is not an isolated compiler-rule regression. WK reports
no own-body admission loss in the newer same-root comparison.

| Source of rejected pointer | Roots | Remaining obligation |
| --- | ---: | --- |
| Function argument or its embedded member | 17 | Every real caller must supply the required typed, live object; a stronger global precondition alone supplies no caller |
| Stored pointer or CPU object address | 6 | Preserve the stored object's lifetime or the CPU area's native argument capability |
| Callback member converted to its enclosing object | 2 | Check the enclosing type, offset and live queued callback context |
| Merged list traversal | 1 | Preserve the linked object's lifetime through each reload and traversal return |

`free_fs_struct` passes its two embedded `path` objects at offsets 24 and 40
to `path_put`. The existing native forwarding rule describes a first embedded
member, so these calls need a further enclosing argument requirement. That
would still leave the later `fs_cachep` reload used by `kmem_cache_free`; it
would not establish admission with WK's byte-buffer caller. This screen adds
neither that stronger precondition nor a trusted cache-pointer assumption.

`perf_event_init_task` obtains a context from `perf_pin_task_context`, then
loads its tree links and merges them with `rb_next` results before subtracting
48 to reach the containing event. The rejected argument of
`__ebpfos_native_live_inherit_task_group` is that containing event, not the
original context argument. A NULL check refines its address; it does not
establish the reloaded event's lifetime. The diagnostic follows the two merges
and records the traversal cycle explicitly rather than leaving the entire
operand unresolved.

The six storage cases are `flush_thread`, `unshare_fd`, `irq_exit_rcu`,
`invoke_rcu_core`, `mlock_drain_local` and `perf_event_task_tick`. The first
four use task or CPU pointer reloads; the last two also pass original CPU-area
member addresses. Multiple matching calls are retained, including the ordinary
task reload in the tick function. The two callbacks are `____fput` and
`delayed_put_pid`; their offsets are -120 and -112. No integer address, field
reload, source NULL test or byte buffer is promoted to a trusted object.

## Separate binding failures

All **11 lock-binding roots** are also listed in the CSV. Ten stop before
verification with libbpf reporting
`__ebpfos_native_abi___mutex_unlock_slowpath` not found; `pidfs_add_pid` reports
`__ebpfos_native_live___ebpfos_native_unit_54498b246558_rht_unlock` not found.
The earlier text interpreted these as absent image exports. The later
[complete paired name-resolution check](../../../archive/experiments/u-imports/literal-native-imports-20261014/analysis.md)
corrects that diagnosis: both literal ELF/BTF symbols are present, but
libbpf's type-flavor suffix rule shortens the lookup names. Final compiler
name emission clears all 11 lookups and exposes later verifier failures;
new admissions remain zero. The CSV retains the original messages and WK
binding-cause category, distinct from the 26 pointer requirements.

## Evidence

The recorded verdicts come from WK's
[112157Z analysis and extracts](../../../archive/history/wk-runs/wk-busybox-open-scope-20261014T112157Z-result/analysis.md).
That run used compiler `53fbc6b67172ac8e21c537fae2f75a5472bf964f`, actual image
`a73b8f5c94b9819d3da3e0698602fac1a2858e66584306434685fed5c43e40c6`,
and native definition
`bde6d8417b4d2c096eecf60623cf7a6ce1ea363553c7ff27116c3f6cd9bf5f46`.
Raw selected verdicts, exact source operands, restored-prefix hashes and
command results are compressed under `results/u-ownership-group-20261014/`.
The earlier 20-root 093522Z screen remains there separately; the CSV uses the
newer complete 26-root screen.

[restore.py](restore.py) reads only the selected run's cache manifest and
restores its 26 derived prefixes before type lowering. It does not run a
whole-image batch or copy canonical IR, BTF or images. One prefix was recorded
under `source-units` rather than `loads`; accepting both recorded locations
completed recovery after the initial 25/26 preparation stop.
[source_origins.cpp](source_origins.cpp) is a read-only LLVM diagnostic; it
records all matching sites of the rejected native call, follows pointer
origins through PHIs and selections, and reports cycles or its depth limit
without treating either as a proof. [report.py](report.py) checks the complete
selection, input hashes and counts and produces the 37-row extract. This is
not a new product compiler rule, differential experiment or admission run.

Both allocator stops remain open. In the latest WK run,
`pcpu_next_md_free_region` rejects a **scalar memory access** (V's current
cause); `pcpu_chunk_refresh_hint` is **not checked because a dependency stops
first** (SC's current cause). The older matching U checks rejected nullable
metadata arithmetic: standalone scan 63/60 processed, and the real scan under
refresh 877432 processed. Those older receipts do not replace the latest
verdicts. Neither function newly admits in this step.

**Safety annotations added: 0; production total: 1.** No kernel semantics,
verifier budgets, native declarations or KOperations change.
