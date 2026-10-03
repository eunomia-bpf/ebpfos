# Opaque leaves in diagnostic caller graphs

The matching 993-function BusyBox set has **221 BPF compiled / 74
stock-verifier admitted functions** in this measured configuration. The
same-IR pair is **221/73 → 221/74 (+0 compiled / +1 admitted)**, adding
`can_vma_merge_right` with identical compiled IDs and no lost admissions.
All six real four-vCPU KVM guests complete their loader census. These are
synthetic-entry admissions, not compiled BusyBox execution or native object
bindings; `D_L` is unchanged.

| Paired arm | Compiled / 993 | Stock admitted / 993 |
| --- | ---: | ---: |
| Existing graph construction | 221 | 73 |
| Opaque-leaf fallback | 221 | 74 |
| This rule | 0 | +1 |

## Generic compiler rule

Pointer type and memory-access failures are the largest independently
movable verifier classes in this pipeline: the control has 40 pointer-type
and 36 invalid-access first failures. Larger unmapped-form and external-BTF
classes require separate import work. Existing graphs allocate a checked
child pointer for every loaded pointer field, including leaves whose
contents have no inferred accesses. Opaque leaves consume keys even when
the source only compares their bits. A complete graph can therefore exceed
the existing key or caller-stack allowance and fall back to an incomplete
shallow layout.

The root pass preserves every graph that already fits. If construction
fails or exceeds the existing stack allowance, it retries while omitting
child maps for leaves with zero inferred extent and no child fields. Their
bits stay unknown in copied map data; accessed children retain typed
lookups and stack spills. A temporary leaf can be inspected at the object
limit and discarded before assigning a map key. Real key exhaustion,
unknown extents and oversized typed objects still fall back. This neither
raises verifier budgets nor changes source function bodies or branches.

For `can_vma_merge_right`, the old shallow root was 88 bytes with three
fields. The retry constructs the complete 128-byte root with four fields
and five objects, using 128 caller-stack bytes. The stock verifier accepts
the original rotation/merge checks and direct callee. There are no
function-name cases. Three other roots receive changed layouts without
new admissions: `vfs_statx_path`, `post_init_entity_util_avg` and
`do_output_char`.

This inference does not establish native identity, aliasing, lifetime or
synchronization. Unmodeled aliases and external pointer contracts remain
unresolved; the actual stock-verifier checks are retained. Arena compat
isolation is not verification.

## Counts, inputs and evidence

Raw results: `results/s-busybox-opaque-leaves-20261003/`, including paired
coverage, `paired-counts.json`, `newly-admitted.tsv`, six guest logs and
load archives. Every full guest records 100, 100 or 21 completed cases,
`F_GUEST_END`, four CPUs, QEMU exit 0 and the matching image hash. The
focused pair was **11/8 → 11/9**.

The reused image is `.build/s-busybox-counter-fields/bzImage`, SHA-256
`1ace4c65b32ad5b0f781524ec9af8dea70dc4d1945145c9669e1d0a3b28b172e`.
The 993 names are from
`results/u-busybox-cmpxchg8-20261003/trace/executed-functions.tsv`; matching
linked IR remains outside results at
`/tmp/u-busybox-ipi-20261003/cmpxchg8-vmlinux.o.0.4.opt.bc`.
Compilation is Ubuntu Clang/LLVM 18.1.3; the guest uses Linux 7.1.8's stock
verifier with unchanged limits and the existing L1 substrate. No kernel
build or image copy was made.

Both arms use the committed graph rules through `dcdef73d`, including
constant pointer selects and bounded array slots, plus return-keyed caller
context (`0c03b248`). Their control already retains all 71 admissions from
P's context result and adds the separately measured pointer-select and
array admissions. The fallback's causal change is only +0/+1. F/P/U,
imports and tables remain frozen from `3a0298ea`, with the counter-field
machine plugin (`c434c50b`) and wide-product ABI plugin (`8f6cd71e`). IRQ-pair
lowering is off; root maps remain 4096 bytes ×16 entries. One extraction
feeds identical unit IR for all 269 preflight-cleared roots to both arms;
the 724 unchanged preflight stops are reused.

The saved root sources and `paired-shared.py` retain the measured pass
configuration. Conditional-root selection (`3dcf2267`, committed during this
run) and target-inlining trials are excluded from the measured pair; their
integration with this rule passes host regressions, without an additional
combined KVM count claim. Shared extraction/codegen churn relative to P's 221-object result
loses `get_fs_type` and gains `_raw_read_lock`, both nonadmissions; it is not
credited to the fallback.

Host regressions cover preserved fitting graphs, opaque leaves at exhausted
keys, real nested children, genuinely insufficient keys, scalar-only wide
objects and oversized typed objects. Every source body stays unchanged.
Existing committed graph, pointer-select, field and required-input tests
pass. A preceding partial-constant inference trial passed host checks but
its focused KVM pair was **12/9 → 12/9**; that rule was removed. Its raw
evidence is `results/s-busybox-partial-context-20261003/`.

Completed assembly is compressed, unit IR and unused trial plugins are
deleted, and unpacked guest inputs are removed after preserving archives.
The minimal guest panics at unsupported final `ioperm` after the census;
QEMU exits 0 and the wrapper returns 1 because it expects debug-exit status
1. These are completed loader results, not shutdown or body-execution claims.
