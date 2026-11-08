# Per-root compiled provider targets (2026-10-04)

The cut splitter can now take an `id, callee` target table alongside the
previously admitted provider coverage. It copies only those admitted provider
bodies into each retry root, leaving unrelated native calls as imports. The
ordinary all-provider mode remains available. Target names must occur in the
same-image admitted coverage; each combined BPF program still goes through
the stock verifier. `provider_frontier.py` generates targets from first denied
native imports and, when given two load rounds plus raw cut bindings, from
newly admitted provider edges. `select_provider.py` retains the prior object
unless the new program is admitted or newly compiles.

On the pinned 1,031-function cut, the previous four-vCPU KVM result was
**869 compiled / 205 admitted**, with 105 native permission, zero exclusive
map, and zero KOperation first barriers. The map-lease round admitted 15 new
provider functions. Its binding edges plus the first denied imports selected
28 roots; 19 emitted BPF and none was admitted in the focused four-vCPU guest.
Three roots newly compiled: `uprobe_copy_process`, `memdup_user`, and
`proc_pid_readlink`. The first six-root retry also admitted zero. Most new
provider bodies expose another BTF extern or data relocation; `fc_mount`
still fails P lowering on an atomic instruction even with just its denied
provider copied. All three new objects stop at the packed
`__SCT__tp_func_kmalloc` extern before verifier admission. The selected
cohort's **872 compiled / 205 admitted** result was confirmed by all nine
four-vCPU KVM guest batches (exit 0 with complete case markers). Compared
with 869 / 205 before this step, that is **+3 compiled / +0 admitted**.
The selected full run has **105 native permission**, **0 exclusive map**,
and **0 KOperation** first barriers, unchanged from the paired prior run.
The 205 admitted objects retain 902 static native dispatch sites. Runtime
`D_L` and composed BusyBox execution were not rerun; the latest separate
route remains 23 substituted / 20 exercised.

Raw compiler objects, selected bindings, focused guest cases, and full guest
cases: `results/u-provider-lease-20261004/`. The matching kernel image is
`.build/u-cut-kfunc-f696-priority-image.bzImage` (SHA-256
`c6bd1e7993ab1808310c0ecbf0e6808dc64b66d1489ab461e1a00e4508f39eb8`);
the loader uses the frozen lease-release libbpf archive recorded in
`results/u-map-lease-20261004/run-info.txt`. Synthetic-entry admission is
not composed BusyBox execution; arena compatibility provides isolation,
not verification.
