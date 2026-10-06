# Native pointer joins, 2026-10-06

`7c3965fe` extends the experimental C++ LLVM/libbpf pointer-field consumer
through proven PHI/select joins. The fresh paired 6531 census remains
**790 built / 22 accepted**, classes **126/43/599** in both arms.
**Zero new functions move past load or run composed.** The new rule finds
no additional eligible values in the actual scalar target set; the default
compiler recipe is unchanged.

## Compiler rule

The existing consumer follows a pointer loaded from an exact native BTF
field, then types only a subsequent read address with stock `bpf_rdonly_cast`.
It previously stopped at a PHI or select even when every incoming value had
the same native pointee. The new rule propagates address descriptions through
joins only when all incoming descriptions agree. It traces joined pointer
fields only when every incoming origin has the same complete record ID at
offset zero. Nested pointer-field reads can use the recovered description.

Unknown/null incoming values, conflicting record IDs, joins of interior
pointers and recursive joins remain unresolved. Full-width pointer/integer
conversions remain supported; narrowing, variable offsets, atomic loads and
unsupported tags remain excluded. The cast is inserted immediately before
the eligible read and retains its original address. Raw PHI/select values,
source null comparisons, stores and returned values are not replaced.
There is no pointer trust, writable authority, kernel/checker/limit change,
source-kernel rewrite or ELF post-processing.

Host checks pass for PHI, select, integer-carried and chained joins; original
null guards; unknown, conflicting, offset and recursive joins; an LLVM API
constructed null join; existing native layout and helper ABI/tag exclusions;
atomic preservation; idempotence; unchanged executable bytes in excluded
cases; and **2,000 native differential inputs**. A source null selection that
Clang eliminates is checked as the resulting ordinary field read; the
separate explicit null-join fixture tests rejection of an actual joined null.
The test-only x86 comparison renames definitions through LLVM, leaving the
shared external native data/helper bindings intact. These are host diagnostics,
not execution evidence for newly admitted kernel functions.

```
python3 experiments/v-verifier/test_native_pointer_reads.py \
  --plugin .build/v-container-6531/native-pointer-reads.so
```

## Measurement

The target is all **84 scalar first failures** remaining after the enclosing
read trial, in the completed **1,006-root 6531 cohort**. It differs from the
coordinator's earlier 110 container / 67 scalar snapshot. The previous
container work is reported in [enclosing reads](BTF-ENCLOSING-READS.md);
the current container first-failure count remains 37.

The protected recipe is `db39f5fc` plus `8de8e4de` callable linkage and the
experimental enclosing-read pass. The control appends the existing native
pointer-field consumer; the candidate appends its join-aware version in the
same pre-entry position. Both use identical source units and all other
plugins/configuration. Eight previously retained source units overlap this
target; seven fresh extractions matched byte for byte. The retained `1320`
unit is used in both arms because its fresh bitcode differed; that difference
was not characterized. No source or IR text is rewritten.

Both arms freshly compile **84/84**. The other **922 build outcomes** are
explicitly reused, including **706 verbatim emitted objects** reconstructed
and hash-checked against the prior archive. This is a complete fresh paired
load, not a fresh full-cohort compilation. Both guests load all **790** exact
objects and produce complete verdict tables.

Both consumers rewrite **44 reads in 12 target roots**, with zero additional
reads from joins. Every one of the 84 paired objects is **byte-identical**,
including BTF and executable sections. There are no paired verdict or raw
diagnostic differences. Each target remains class (a), scalar dereference:
**0/84 accepted, zero first scalar errors cleared**. Relative to the prior
enclosing trial, three raw scalar messages change the rejected register
(`shmem_file_splice_read`, `thread_group_cputime`, `update_vsyscall`), with
unchanged classes and admissions. This supplies no evidence that joins cause
the current first scalar failures.

Real KVM composition loads/binds **22**, exercises/runs **21 clean providers**,
performs **4,839 compiled calls / zero fallbacks**, and produces successful
BusyBox output equal to native. All admitted objects are unchanged reused
objects; none of the 84 target programs runs. `tracefs_d_revalidate` is not
exercised. The extra exercised provider relative to the prior 20-function run
has unchanged code and earns no compiler gain.

LLVM **18.1.3**, stock Linux **7.1.8**, matching runtime
`/workspaces/canonical/20261006-6531fb1b5/unified-db39f5fc/`.
Image SHA-256:
`f248441b52a08157a1e35a3b71d771d5e106ed5cc3c0fa2a0db0ed0f7a1277f4`.
All three guests hold the shared KVM lock, use four vCPUs / 2 GiB, complete
`F_GUEST_END`, exit zero and need no console recovery. Four compiler workers
are used. Whole-IR preparation/extraction holds the kernel-build lock;
there is no kernel build or LTO link.

Both read-only form audits cover **790 objects / 2,639 functions / 790
published exits / 50 KOperation sidecars**, with zero indirect-call forms,
reserved-register operands or invalid terminals. Actual native fatal FUNC
ID 33152 is registered with flags 131072 (`KF_NORETURN`). Original 30-form
repairs remain at their LLVM IR origins; see [ABI/form report](ABI-TYPE-PROPAGATION.md).

## Evidence

Raw: `results/v-pointer-merges-6531-20261006.tar.gz`, with paired objects,
compiler snapshots, exact recipes, source-unit hashes, host logs, raw wire
and decoded stock/composed guests, native flags, form audits and orchestration.
The explicitly cited retained `cited-ir/1320.bc` is the only large IR sample;
full linked IR and kernel images stay canonical. Reused objects come from
`results/v-container-6531-20261006.tar.gz`, overlaid with its 120 candidates
and then the 47 candidates in `results/v-enclosing-6531-20261006.tar.gz`.
No deleted Python generator is restored or called. Python is used only for
orchestration, reports and tests. Completed owned output directories are
removed after archive content/hash and gzip verification. The
[complete table](btf-pointer-merges-6531-20261006.tsv) labels fresh/reused rows.

Archive: **31,593,210 bytes / 8,095 content-checked files**, SHA-256
`31dbb9a9ca6862e01b9e23bc3c300faef0a5bc663ad673488f2dca38ee74626c`.
The 84 identical paired objects are stored once and reused for both arms.

**End counts: 22 accepted / 790 built; classes 126/43/599;
21 clean composed; V admission/composed gain 0.**
