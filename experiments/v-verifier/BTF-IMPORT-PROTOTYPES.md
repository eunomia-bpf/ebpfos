# Native import prototype recovery and direct LLVM retry (2026-10-05)

The C++ BTF pass now restores native import declaration prototypes when they
are absent or contain erased pointer pointees or missing pointer type tags.
It matches the actual ELF symbol and checks the entire actual LLVM ABI against
the unique matching-image BTF function. Precise imports and all existing
definition prototypes remain intact. Unsupported declaration tags still
prevent import; no scalar is asserted to be a trusted pointer, no source
instruction changes, and no verifier or loader/checker changes are made.

The new regression simulates the compiler's generic scalar/`void *` fallback
with LLVM APIs. Three erased declarations recover their recursive native
pointees, const qualifier and pointer tag in actual LLVM-emitted BTF. With
one ABI mismatch, only the other two recover. Fully stripped prototypes also
recover, and an ordinary declaration with an omitted pointer tag recovers
that tag. A repeated pass changes no prototype/BTF; executable bytes remain
identical. The definition/frame regression also passes.

The earlier pointer-tag fixture attached the attribute after `*`, where Clang
silently ignored it. The fixture now attaches it to the pointee type and
asserts a real `BTF_KIND_TYPE_TAG` exists before testing recovery. This closes
a missing assertion in the earlier report's tag coverage. The correct placement
is described in [Clang's attribute reference](https://clang.llvm.org/docs/AttributeReference.html#btf-type-tag).
An initial annotation iterator hit LLVM's typed-array assertion; raw metadata
operand traversal fixes that failure and the tagged repeated-pass regression
now exercises it. Failed diagnostics are retained with the raw run.

## Same-input cut measurement

Inputs are the same 100 captured typed-entry IR modules for all 101 class (a)
roots of the pinned 1,031-function BusyBox cohort. The absent input remains
`proc_self_get_link`, whose preceding pipeline failed on a memory intrinsic.
This is a diagnostic retry on frozen IR, not a fresh unified product build.

The committed planner fix `dfb3b868` removes native `fentry-call` attributes
at LLVM IR retargeting. Applying that compiler to these exact modules removes
all 23 prior `FENTRY_CALL` object-writer failures: direct BPF object codegen
is now **100/100** in both control and candidate, versus 77 in the preceding
trial. No assembly or ELF rewrite is used. This compilation gain belongs to
the planner fix, not V's import recovery. Frozen source and header snapshots
of that commit were built in V's reused build directory.

| Variant after committed retargeting | Compiled | KVM admitted | (a) | (b) | (c) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Captured IR control | 100 | 0 | 21 | 37 | 42 |
| C++ BTF recovery including imports | 100 | 0 | 21 | 37 | 42 |

All 100 executable section comparisons agree, and every terminal decision
class agrees. There are no erased/missing eligible native import prototypes
in these modules, so the new import behavior changes zero cohort signatures.
The recovered value/access counts remain 572 pointer descriptions, 27 integer
descriptions, 416 field accesses and two container relations. The largest
79-root scalar-dereference cluster compiles **78**, admits **0**, and ends at
**14/32/32 (a)/(b)/(c)** plus the absent input. Layout descriptions alone do
not establish native pointer identity or authority.

One object's BTF differs (`shmem_fault`, 5894) under the descriptive pass,
as in the previous type/frame trials; its executable bytes and KVM decision
are unchanged. A final replay with the final candidate source produces
all 100 candidate object sections identically, including BTF. The binary
instruction/symbol audit finds **124 emitted functions, zero callx, zero R11
register uses, and zero invalid terminal exit/jump forms**. This is an emitted
form audit, not admission of a function rejected earlier by the loader.
The original 30 invalid-form roots' compiler-origin fixes remain recorded in
[the ABI report](ABI-TYPE-PROPAGATION.md).

An additional caller-context trial changed zero functions: eligible private
bodies were already local or inlined. Its three KVM batches also give
100 compiled, zero admitted, 21/37/42 classes. That ineffective pass was
removed from product code before committing. Its diagnostics are retained.

The control/candidate complete six four-vCPU KVM batches (three each), plus
three for the discarded no-op trial. Each case completes before
`F_GUEST_END`; the pinned exit helper's `ioperm` failure and init panic remain
in the wire log. The host monitor terminates the completed guest and records
the nonzero harness status. Loader/verifier logs are gzip transported and
decoded without truncation. One initial retarget invocation omitted the
required source table; the setup failure is retained and all final compiler
attempts include the canonical table.

Clang/LLVM 18.1.3, matching-image Linux 7.1.8 and frozen libbpf `cc0b1e61...`
are unchanged. Image SHA-256:
`7767923836531a11a5d2964facd290364dc481f74cbf6a5a9f821d36208d908f`.
Raw evidence: `results/v-btf-imports-20261005.tar.gz`; per-root decisions:
[comparison table](btf-import-prototypes-20261005.tsv).

No rejected object replaces the accumulated selection. No composed BusyBox
run or gain is claimed; arena scratch provides isolation, not verification.
The new unified product pipeline's end-to-end running/admitted result is
still unmeasured by M2. These retries are historical cut diagnostics.
**End counts: 100 compiled / 0 admitted; (a)/(b)/(c) 21/37/42, one absent
input. Frozen accumulated cut selection remains 892 compiled / 222 admitted;
(a)/(b)/(c) 101/57/512. V adds 0 composed functions.**
