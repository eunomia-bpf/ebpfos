# Caller-context GEP layouts after machine lowering, 2026-10-03

This closes S's pending compiler work before returning to composed execution
performance. The generic entry-root rule resolves GEP offsets from actual
constant caller integers, including callee arguments and constant expressions.
Ordinary LLVM integer simplification also recognizes `unknown & 0`. Unknown
map contents are not assumed constant; source GEPs, memory operations and
branches remain intact. Overflow, map extent, map key and stack allowances
remain unchanged, as do stock verifier semantics and budgets.

With `--root-after-lowering`, the runner first preserves basic checked map
bindings before x86 lowering, then constructs pointer graphs afterward.
Recognized machine memory operations have become LLVM loads, stores and
atomics at that point. A second entry-root pass reuses the checked parent
lookup instead of creating it again. This preserves roots whose memory
operand P later represents with opaque assembly. If codegen fails, the
runner retries the established early-root ordering and preserves the first
attempt's logs in `lowered-root-attempt/`. The ordering option is off by
default so callers pinning older root plugins keep their existing pipeline.

The real four-vCPU KVM pilot is **6 compiled / 4 admitted → 6 compiled /
6 admitted**. It adds `__put_unused_fd` and `file_close_fd_locked`; controls
`pid_child_should_wake`, `_raw_read_unlock`, `rcu_segcblist_accelerate` and
`inode_init_owner` retain admission. Both new entries use the existing
synthetic fd 0 caller contract and retain unknown fdtable contents. This is
not admission for every native fd or execution of native file ownership.

The full matching paired census is **235 compiled in both arms, 88→90 stock
admitted (+0/+2)**, adding only those two fd functions. No object or admission
is lost. All objects are freshly loaded in six four-vCPU KVM guests, with
100/100/35 cases per arm. Every guest reaches `F_GUEST_END`; the minimal
image's final unsupported `ioperm` and init panic are not successful shutdown.
The parser uses the existing conservative serial-interruption recovery; raw
serial output remains intact. Kernel clock watchdog/RCU output can interleave
with loader text, so complete positive program/load/return records are still
required. These are load admissions, not execution of the source body.

The latest M2 selected set, `results/m2-root-layout-20261003/merged/`, was
**254 compiled / 97 admitted** on the same image and linked IR. Both fd
functions were compiled and rejected there. Adding only newly admitted
candidate rows to that selected set yields **254 compiled / 99 admitted
(+0/+2)**. The complete selected table, reused object links, prior table and
counts are in `results/s-busybox-constant-gep-20261003/selected/`. This combines
individually verified objects from multiple generic compiler configurations;
the combined 254-object set has not been batch reloaded or run composed.
The paired 235-object pipeline is an isolated control for the rule, not a
replacement for M2's broader pipeline. Relative to S's prior 237/88 pair,
both arms share three codegen losses (`___task_rq_lock`, `_raw_read_lock`,
`get_fs_type`) and one gain (`uprobe_munmap`), outside the paired effect. All 88 earlier admissions remain in this final pair.

Raw evidence is under
`results/s-busybox-constant-gep-20261003/enrich-full/`; the replay recipe is
`paired-shared.py`, with frozen source variants and `run-driver.py`.
The control uses entry-root `3ef31045`; the candidate adds the generic rule
and the staged binding above. Both use the same once-extracted unit IR,
entry O2, caller context `0c03b248`, machine imports `c434c50b`, ABI `8f6cd71e`
and target inlining `90eb351a`. F/P/U, pruning, arena runtime, root map and
KOperation table are frozen from the existing `3a0298ea` stack. Unrelated
cttz and dynamic-memset retries are disabled.

The 993 names come from
`results/u-busybox-cmpxchg8-20261003/trace/executed-functions.tsv`, linked IR
`/tmp/u-busybox-ipi-20261003/cmpxchg8-vmlinux.o.0.4.opt.bc`, and reused image
`.build/s-busybox-counter-fields/bzImage` with SHA-256
`1ace4c65b32ad5b0f781524ec9af8dea70dc4d1945145c9669e1d0a3b28b172e`.
The unchanged preflight policy excludes 724 unmapped-x86 closures; the
remaining 269 are compiled in both arms. Ubuntu Clang/LLVM is 18.1.3 and the
matching guest is Linux 7.1.8 with the stock 1,000,000-instruction limit.

Initial diagnostics are retained: a scalar current-task helper companion
cleared a pointer-bit rejection but exposed an unbounded mutex retry loop,
giving no admission gain, so that prototype was discarded. Moving root
binding entirely after lowering lost `_raw_read_unlock`; preserving its
basic binding before lowering fixes that regression. The first late-layout
trial also lost two codegen results to unsupported assembly; generic
codegen fallback retains the earlier ordering when necessary. No verifier
restriction or map ownership gate was relaxed.

`test_constant_gep.py` checks actual integer caller context, narrow and
negative indices, integer identities, unknown inputs and map bytes, offset
overflow, map limits, reuse of existing parent lookups, and preservation of
source GEPs and volatile reads. Existing pointer-field, graph, graph-argument,
pointer-select, opaque-leaf, scalar-callee, sparse-mirror and loop-index host
regressions pass. Host checks are compiler diagnostics, not verifier proofs.

The existing image, IR and plugin build directory are reused. No kernel
build directory or large image copy is added. Disposable IR and discarded
plugins are removed; completed assembly is compressed and finished duplicate
rootfs trees removed, retaining raw logs and initramfs archives.

All counts are synthetic caller admissions of BusyBox-executed source
functions, not live takeover, composed execution, or a `D_L` improvement.
Arena compatibility provides isolation, not verification.
