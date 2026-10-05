# ABI source-type propagation and metadata repair, 2026-10-05

The complete pinned cut census remains **1,031 functions / 892 compiled /
222 admitted**, with **(a)/(b)/(c) 101/57/512**. The fresh nine-batch,
four-vCPU KVM reload changes zero selected-object verdicts. V adds **zero
source-bearing admissions and zero composed functions**. The 222 admissions
include 115 source-bearing diagnostic entries and 107 probes; they do not
establish execution with full native arguments. Arena isolation is not
verification of kernel-object accesses.

## Source types through compiler-generated frames

`02cf78d1` changes the C++ defined-call ABI pass. Whole-value parameter debug
locations identify surviving arguments after dead-argument elimination; an
unambiguous, unmodified source signature is the fallback. Generated argument
frames carry those source types at the actual LLVM frame offsets, including
pointer members. Aggregate-result packing places its result pointer after
the actual surviving arguments. Missing, conflicting, fragmented or
width-coerced descriptions remain unspecified. The pass supplies metadata,
not pointer authority, and leaves source operations intact.

All 101 class (a) roots were rebuilt in controlled typed-entry trials.
Each of three successive frame-metadata variants compiles **100 / admits 0**,
with **21 (a), 37 (b), 42 (c), one codegen failure** and zero terminal changes.
The largest cluster, 79 scalar-dereference roots, becomes **78 compiled /
0 admitted; 14 (a), 32 (b), 32 (c), one codegen failure**. The codegen residue
is `proc_self_get_link`'s unsupported memset/backend path.

The final variant restores the six-field, 40-byte frame of
`shmem_get_folio_gfp` after argument pruning and aggregate-result lowering.
Only `shmem_fault`'s object BTF differs from the control; all 100 executable
sections are identical. Source field types cannot alone establish the live
kernel provenance or ownership required at the remaining scalar, container,
per-CPU and output-pointer boundaries. No scalar-to-trusted-pointer cast or
runtime fallback was added.

## Keep metadata while repairing emitted ABI descriptions

`08be9d61` fixes recursive metadata cloning in the C++ ABI debug pass:
function scope repair maps local scopes, inline locations, variables and
labels, retaining original compile units, source types and SSA debug values.
The old pass crashes on the captured `task_work_run` module and drops debug
information in a small fixture with a function-local static, recursive types
and an inlined local. The new regression detects both discarded debug
information and lost argument SSA descriptions structurally through LLVM.

`21d8a954` additionally remaps loop attachments, including self-referential
metadata tuples. Four real cohort modules exposed old function scopes
through these loop locations. The loop regression fails before the fix and
passes afterward.

After the coordinator removed product Python generators, the scope trial
uses **opt and llc only**, with the existing C++ static-frame pass. It does
not normalize or rewrite assembly or ELF. All **182 captured modules** pass
LLVM verification without crashes or discarded debug information. Direct
BPF emission succeeds for **163**; the other **19** report LLVM 18's
`Not supported instr: <MCInst 26>`. All 163 successful outputs retain identical
executable sections. Final exact-object KVM results are **163 compiled / 0 admitted;
21 (a), 40 (b), 102 (c), 19 codegen failures**. Every compiled case has a
complete terminal result after the output-transport retries. Within the 100
captured type roots: **88 compiled / 0 admitted; 18 (a), 31 (b), 39 (c),
12 codegen failures**. Within the 82 captured form roots: **75 compiled /
0 admitted; 3 (a), 9 (b), 63 (c), seven codegen failures**. These are a
separate direct-backend trial, not a selected-cohort gain. The
[per-root scope results](abi-debug-scope-retry-20261005.tsv) retain the final
terminal errors. That backend residue is reported, rather than repaired
with the removed assembly text rewriting path.

The compiler tests no longer import removed product helpers or edit IR text.
They use C preprocessing for fixture variants and symbol names, LLVM APIs for
IR inspection, and a read-only ELF/BTF test reader. Both frame comparisons
pass 100,000 native differential inputs, and the tests inspect actual emitted
BTF offsets, pointer members, pruned signatures and conservative fallbacks.
No deleted product generator was restored.

## Emitted instruction forms

The earlier original 30-root repair remains at its LLVM origins: whole-LTO
callback discovery before cutting and defined-call/static-stack lowering.
It generated 30 well-formed objects and zero admissions, as recorded in
STATUS.md. No terminal exit is appended after codegen.

An expanded retry of the 88 form failures in the frozen selection compiles
**82**. Read-only ELF instruction/function audits cover **547 functions**:
zero callx instructions, zero executable R11 uses, and zero invalid final
exit/jump forms. Six roots still fail codegen: `perf_event_mmap`
(memcpy/memset), `new_slab` (branch range), and `anon_pipe_read`,
`splice_direct_to_actor`, `iter_file_splice_write`, `serial8250_tx_chars`
(stack limit). All 82 compiled objects have completed KVM decisions: **0 admitted;
3 (a), 9 (b), 70 (c)**. The [per-root form results](form-origin-retry-20261005.tsv)
retain their next barriers. The original selected objects remain unchanged.

## Inputs and raw evidence

Pinned inputs: `/workspaces/canonical/20261004-f696333e3/`;
Clang/LLVM 18.1.3; matching-image Linux 7.1.8 stock checker;
image SHA-256 `7767923836531a11a5d2964facd290364dc481f74cbf6a5a9f821d36208d908f`;
linked-IR SHA-256 `c9fc6ff4c7f16747e6702f3868b0323abf4232cf92c024538b35214229936fda`;
frozen libbpf SHA-256 `cc0b1e6193ebd417cffc19c90b13c06d55b861afb22e3b16da89e791e9f2288b`.
The frame/form builds retain compiler/provider snapshots from `655944a7`
with the subsequent generic ABI and stack fixes. The scope comparison starts
from their actual final LLVM modules; it is not a rebuild through the newly
ported unified compiler.

Raw source/plugin snapshots, differential results, object comparisons,
compiler failures, coverage and KVM logs are retained under
`results/v-form-origin-20261005.tar.gz`. Early verbose guests hit the 4 MiB
log buffer or the case timeout while printing libbpf tables. Those failures
remain recorded. Exact objects are retried with log level 1 and libbpf DEBUG
printing disabled; WARN/ERROR and verifier output remain. Later guests save
complete loader output on the guest filesystem, transfer it compressed, and
decode it before parsing; both wire and decoded logs remain. Six corrupted transport blocks were
flagged and replayed; the replay retains kernel printk separately through
dmesg and has no decoding failures. No undecided timeout or corrupt log is
included as a terminal rejection. This changes
output transport only. Completed guests are stopped after `F_GUEST_END`;
the full census retains its earlier post-marker exit-helper failure and init
panic. The interrupted generator-dependent scope trial is archived without
an admission claim. No checker semantics, flags or limits changed.
