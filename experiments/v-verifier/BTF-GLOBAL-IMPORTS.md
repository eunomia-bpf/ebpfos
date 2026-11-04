# Native pointer-global BTF recovery, 2026-10-05

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

The C++ type pass recovers pointer-valued native externs from the matching
image's BTF VAR. On the frozen matching 12cafe cohort, both arms compile
**145/1,004** and the unchanged stock verifier accepts **22**, with rejection
classes **(a)/(b)/(c) 27/17/79**. A separate 29-function native-import
diagnostic gets past all original pointer-global type mismatches but accepts
**0/29**, classes **1/1/27**. V composed gain is **zero**.

The runtime-pointer lowering introduces `.ksyms` extern declarations with
pointer storage and a `void *` debug fallback. LLVM faithfully emits that
fallback into BTF. Stock libbpf rejects its mismatch with native VARs such
as `__names_cache`, slab-cache pointers and `cdev_map` before verification.
This is lost source type information, distinct from a scalar value without
native pointer authority.

The generic rule in [btf_type_pass.cpp](../../tools/componentizer/btf_type_pass.cpp)
requires an external declaration in `.ksyms`, a unique actual native VAR,
native pointer type and matching LLVM storage ABI/address space. It imports
ordinary LLVM debug types through libbpf's C API. Precise source descriptions
are retained. Scalar storage, component-owned definitions, ambiguous VARs
and unsupported VAR declaration tags are skipped.

Full native graph recovery is attempted first. Where an unsupported
annotation deep in an unrelated pointee prevents that import, the existing
declaration importer preserves the complete outer record and stops at
stored pointers with ordinary incomplete nested records. It retains field
offsets, qualifiers and supported explicit tags; it never emits a complete
nested record after dropping its unsupported member annotation. Repeated
recovery checks that imported graph against the same native VAR.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: [results/v-btf-parameter-20261005.tar.xz](../../results/v-btf-parameter-20261005.tar.xz), [results/v-btf-global-imports-20261005.tar.gz](../../results/v-btf-global-imports-20261005.tar.gz).

[Full technical record and rounds](../../archive/history/2026-10-10-v-verifier-rounds.md#btf-global-imports).
