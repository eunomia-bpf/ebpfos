# Optimization attributes are not checked pointer contracts

The native-forwarding rule still used LLVM's `nonnull` parameter attribute to
select a trusted, non-null global interface for a conditional call. This
disagreed with the existing [source nullability rule](../../../../experiments/u-imports/field-source-nonnull-20261012.md):
optimization attributes are not checked source facts. The attribute alone no
longer triggers that selection. Unconditional native consumers, mandatory
source accesses and guarded nullable forwarding retain their existing paths.
This repairs contract inference, without adding a NULL check, changing source
instructions, weakening a native prototype or granting a pointer lifetime.

The host counterexample is a conditional native consumer with only an LLVM
optimization `nonnull` attribute and no mandatory source access. Before,
the actual emitted BTF has an `arg:trusted` tag; after, it does not. The old
compiler fails the corrected control; the candidate passes all **47 controls**,
with 23 described arguments rather than 24. This is a metadata counterexample,
not a claim that an unsafe BPF program admitted or ran. Existing source-guard,
member, escape, qualifier and complete-layout controls remain, and positive
function bodies compare unchanged.

The full **20-function ownership group** from WK144219 gains **0 own bodies
and 0 complete loads**, with **0 losses** in one paired KVM run. All 20 ELFs
and all field-authority tables are byte-identical across this correction.
The [CSV](data.csv) records all 40 verdicts and 2,048 complete differential
records. Scope, source inputs and exact pre-type recipes are the same as the
[preceding guarded-object check](../../../../experiments/u-imports/guarded-object-inputs-20261014/analysis.md).
No newer completed WK scope or U-attributed admission loss was published when
this check began. The largest U group remains these 20 ownership failures.
Formal callers, stored pointer lifetimes and callback container lifetimes
remain obligations; stronger metadata supplies none of them. The separate
literal-NULL `free_uid` caller in that preceding check reaches the native
spinlock scalar-only nesting restriction, while its byte-map caller cannot
satisfy the trusted object contract.

The corrected compiler produces a byte-identical guarded-object representative
ELF. Its source NULL branch, current-task input, original priority read and
native owner call retain their earlier descriptions. Fresh, separate BPF and
native Linux KVM runs compare **2,048/2,048 complete records**: 1,024 NULL
returns, 512 priority reads and 512 native calls. The named independent
`guarded_owner` body is safe; its complete load processes 49 instructions,
with unchanged limits. This is representative execution, not execution or
admission of the 20 original bodies. Invalid caller controls in the preceding
study remain load-only; they are not re-executed here.

Raw compressed evidence: **`results/u-checked-nullability-inputs-20261014/`**.
`controls-before.gz` retains the failing old-compiler assertion;
`controls-after.gz` retains the passing suite; `scope-*` retains named level-2
receipts and serial output for one 4-CPU, 4096-MiB KVM; `fixture-native-*` and
`fixture-after-*` retain two separate 4-CPU, 1024-MiB execution guests.
`identity.json.gz`, `compiler-controls.tar.gz` and `derived-products.tar.gz`
retain actual binaries/source snapshots, commands and derived units. Matching
L1 image/BTF remain `c481874c98abc3bd365fe9127c825ab6fd5abfba7b9a40f6f1226c5addda618b`
/ `3685344d118b69e3f7d322fb32b11f8aac8c5f373292519fd1823f8bd56b3a7d`
(checker `215e4ffe8`); separate native image remains
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
Both typing arms use the same frozen earlier U compiler sources; only this
header differs. Other typing stages and the loader remain WK144219 tools.
No canonical IR, BTF or image was copied; no whole-image batch ran.

Reproduce using the preceding study's selected pre-type units, copy those
twenty derived prefixes into this study's build directory, build the candidate
LLVM18 type plugin and retain `054b52f4c`'s plugin as `before.so`. Run
`prepare.py`, `scope.py`, `fixture.py build`, `fixture.py native`,
`fixture.py after`, then `report.py`. The fixture sources and executors are
unchanged and linked from the preceding study. Exact argv and compiler source
snapshots are retained in the raw records. WK acceptance is pending; queued
compiler `583f59017` predates both argument-rule corrections.

`pcpu_next_md_free_region` still stops on scalar memory access;
`pcpu_chunk_refresh_hint` still stops on the native argument pointee
restriction. Neither allocator is newly admitted here. Manual annotations
added **0**, cumulative production total **1**. No kernel, native registration,
KOperation or verifier-budget change.
