# Native struct-pointer types across global BPF calls, 2026-10-05

The C++ BTF pass now preserves named native struct-pointer parameters across
generated global export calls with the stock `arg:untrusted` declaration tag.
In the paired KVM load, this adds **one admission**, `vruntime_eligible`:
**150 compiled / 7 accepted**, versus 150 / 6 without the call-type rule.
No composed execution was measured.

## Observed loss and compiler rule

The stock tracing context supplies a typed `sched_entity` pointer, but the
generated global export's plain pointer prototype becomes `PTR_TO_MEM` in
stock global-call checking. The caller then attempts a 256-byte generic
memory access and fails at its embedded `load_weight`, before verification
reaches the source body. The ordinary BTF struct prototype alone does not
preserve that native pointer kind across the global call.

The compiler now attaches `arg:untrusted` to the generated parameter's normal
LLVM debug annotation. LLVM emits a standard BTF DECL_TAG. The stock checker
resolves the native struct type and checks the caller and body against that
untrusted pointer contract. It grants no pointer trust, ownership, allocation
proof or write permission. The source body, executable sections, checker and
limits are unchanged.

Eligibility requires a generated native-ABI export with its matching stock
fentry admission root, a unique native BTF function, the actual LLVM ABI, and
a complete matching source/native parameter graph. Existing argument
contracts are preserved. Unknown/void, incompatible and anonymous pointees
are skipped. An intermediate tag on `__file_ref_put`'s anonymous record
exposed a stock native-type resolution failure; the final rule skips that
case and retains its preceding rejection. Normal source definitions are not
rewritten from a guessed type.

The rule runs automatically in `ebpfos-btf-types`, which the prepared recipe
already invokes after dispatch and before private ABI packing. A separate
`ebpfos-btf-call-types` pass applies only these call descriptions. The final
post-dispatch phase annotates **54 parameters in 41 modules**; **45 tags in
34 emitted objects** survive codegen. Those 34 objects change BTF; every
executable section remains identical to the preceding prototype-only run.
Fifteen terminal diagnostics change, including six additional readonly
rejections. There are no lost admissions.

## Paired captured cut

All 1,031 canonical roots are attempted using the same 188 captured source
units and native ABI dictionary as the preceding scalar-slot experiment.
The frozen cut was produced with RAW_TRACEPOINT import authority; this run
uses the typed-export TRACING admission carrier and lets the stock checker
reject any unavailable or denied import. It is not a fresh TRACING authority
cut or a composed BusyBox census.

| Variant | Compiled | Accepted | (a) | (b) | (c) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Recovery off | 150 | 6 | 86 | 4 | 54 |
| Prototype recovery | 150 | 6 | 86 | 4 | 54 |
| Call-type rule, intermediate | 150 | 7 | 77 | 10 | 56 |
| Final named-record rule | 150 | **7** | **77** | **10** | **56** |

All four builds have the same first compiler stages: 843 extract, 14 entry
and 24 codegen failures. The [full table](btf-call-types-20261005.tsv) keeps
those earlier exclusions separate from verifier rejections. Of the class (a)
rows in the originally requested `cut-decision-table.tsv`, this captured cut
builds 18; 57 stop at extraction, three at entry and one at codegen.

Prototype recovery alone changes BTF in nine of the 150 objects, with no
verdict changes. It restores 98 import prototypes before entry generation
and 40 after dispatch. This broader carrier reaches types that the earlier
13-object scalar adapter excluded, while keeping the same captured inputs
and lowering plugins.

The accepted functions are `__accumulate_pelt_segments`, `arch_cpu_idle_exit`,
`fault_in_kernel_space`, `irq_fpu_usable`, `ksoftirqd_should_run`,
`rcu_is_cpu_rrupt_from_idle` and `vruntime_eligible`. The historical diagnostic
892/222 census is not augmented by this result.

## Verification and evidence

Five host pipeline tests pass. They check actual emitted import BTF, the
export's parameter tag/component index, repeated-pass idempotence, unchanged
executable bytes, rejection of incompatible/erased graphs, and omission of
anonymous-record tags. The libbpf object-open assertion catches a real call
relocation failure that LLVM IR verification and BTF parsing missed. Existing
native BTF, import and eight source-record graph cases also pass.

The reporting parser now preserves the causal diagnostic immediately before
the stock `Caller passes invalid args` summary; six diagnostic tests pass.
The same parser is applied to all four arms. Previously that summary obscured
112 control failures as generic class (c). Raw messages and the original
parsed results are retained; verifier behavior is unchanged.

Compiler snapshots: base passes `f2e5abd4`, orchestration `f0c2ba5e`, publisher
`7e2fd63b` plus R's existing three-line `.text` placement fix (source SHA-256
`0140119ecb6d04e61f11febb3d971f6cd4ab20e521e43f0d1f963b0eeb3ce9dd`).
That shared publisher edit is used as a recorded input and is not staged by
V. A preliminary 13-object load with the committed publisher fails to open
all 13 objects; its source, objects and two guest batches are retained.

The four complete arms each load 150 objects in four real four-vCPU KVM
batches: **600 loads**, with every case and guest-end marker present. Accepted
cases contain a real program FD. The final audit covers **150 objects / 551
function symbols**, with zero callx, R11 operands or invalid terminal forms.
The original 30 form repairs remain at their LLVM IR origins.

LLVM/Clang 18.1.3; pinned stock Linux 7.1.8; guest libbpf archive
`cc0b1e6193ebd417cffc19c90b13c06d55b861afb22e3b16da89e791e9f2288b`.
Matching image SHA-256:
`7767923836531a11a5d2964facd290364dc481f74cbf6a5a9f821d36208d908f`.
The unchanged C loader performs ordinary libbpf loads with no L1 component
flags. Harnesses return 1 because the pinned exit helper fails `ioperm` and
QEMU returns 0; their raw statuses and console output are retained.

Raw inputs, compiler snapshots, recipes, objects, reports, tests and guest
output: `results/v-btf-export-20261005.tar.gz`. No removed generator was
restored or invoked; all 82 deleted Python paths remain absent. Disposable
work is removed after archiving.

**End counts: captured typed-export cut 150 compiled / 7 accepted;
rejection classes (a)/(b)/(c) 77/10/56. V composed gain: 0; composed
execution remains unmeasured in this run.**
