# Native pointer-global BTF recovery, 2026-10-05

The C++ type pass recovers pointer-valued native externs from the matching
image's BTF VAR. On the frozen matching 12cafe cohort, both arms compile
**145/1,004** and the unchanged stock verifier accepts **22**, with rejection
classes **(a)/(b)/(c) 27/17/79**. A separate 29-function native-import
diagnostic gets past all original pointer-global type mismatches but accepts
**0/29**, classes **1/1/27**. V composed gain is **zero**.

## Observed loss and compiler rule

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

Source scopes, names, locations, alignment, declaration annotations and
expressions survive replacement. A real captured `free_fs_struct` module
also exposes a source extern whose compile unit is absent from
`llvm.dbg.cu`. Making its typed description reachable caused LLVM to discard
all debug info, including BTF. Recovery now retains that actual source CU
as a module root, preserving its original scope. The raw `cu-regression/`
contains the cited 480 KiB input, both plugin identities and a replay:
the earlier candidate produces `DICompileUnit not listed in llvm.dbg.cu`
when read back; the final candidate has no warning. The same defect in
`copy_fs_struct` and `put_files_struct` is checked by their complete final
builds and stock KVM loads. The temporary ABI-scope and file-scope trials
are abandoned; no ABI pass change is included.

The matching VAR facts also feed existing pointer-load and field analysis.
They describe layout, not ownership, allocation bounds or pointer trust.
There is no cast granting access to an unproved enclosing allocation.
No kernel code, checker, budgets, source/IR text generator or ELF rewriting
is changed. Python is used only for tests, orchestration and reporting.
No deleted Python generator is restored, copied or called.

## Matching-source paired evidence

The frozen 12cafe C++ recipe retains native-import authority checks. Its cut
provides 180 source units and stops 824 functions at unavailable imports.
Both arms have the same 17 codegen, 17 entry and one lowering failure.
The BTF pass is the only arm difference. Five objects change BTF; all
145 pairs have identical executable sections. All acceptance verdicts and
terminal diagnostics are unchanged.

The 29-function diagnostic is deliberately separate: C++ source cutting
retains native calls so that their VAR descriptions can reach the stock
checker. It omits the extraction authority filter, changes no load flags
or verifier permission, and is not an authorized composed cohort.

| Matching 12cafe variant | Compiled | Accepted | (a) | (b) | (c) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Authorized full control | 145 | 22 | 27 | 17 | 79 |
| Authorized full recovery | 145 | 22 | 27 | 17 | 79 |
| Pointer-global diagnostic control | 29 | 0 | 0 | 0 | 29 |
| Pointer-global diagnostic recovery | 29 | 0 | 1 | 1 | 27 |

All 29 diagnostic pairs have identical executable sections and changed BTF.
Their next failures are 20 denied native kfunc calls, five other/interleaved
verifier diagnostics (atomic operations, writes and recursion), a missing
next VAR `alloc_empty_file.old_max`, the unsupported variadic `panic` ABI,
one readonly write and one `inode` negative offset requiring the enclosing
allocation. None retains an original incompatible pointer-global error,
and none loses BTF. These are real remaining failures, not admissions.

Both variants use actual emitted objects in four-vCPU KVM, Linux 7.1.8,
Clang/LLVM 18.1.3 and the recorded static libbpf `cc0b1e61` build. Image:
`7a14e15f2ffdb83c5cb6269e3e93846a417c34c48796103d0cf4f04b75d4007f`.
Linked IR:
`0bee9d191fa78151bbcc5f7594058f8df4d7852d2d6185bc334f951ae9d0b5c9`.
The control type-pass source SHA-256 is
`e5c26261fecb13c9f3687fc2889015914c29c366dc4415c76bfead883034a328`.
Frozen compiler sources/plugins, recipe and final hashes are in the raw
archive. This cohort does not replace the original 1,031-function pin.

## Original pinned cohort

The original f696 C++ recipe is rebuilt from its 1,031 captured native-cut
source units with only the current type pass substituted. Its older entry
rule is retained because this image lacks the newer checked-context result
services. Removed Python generators are neither restored nor invoked;
the comparison is against the recorded full results. This original-pin
comparison includes intervening C++ type-pass fixes; the isolated paired
VAR-recovery comparison is the 12cafe experiment above. The captured cuts
are also retained in the earlier cited
`results/v-btf-parameter-20261005.tar.xz`; this run records all 1,031 input
hashes and does not duplicate those large inputs.

The final ordinary FENTRY KVM reload accepts **9/784**, unchanged from the
recorded last full result, with **(a)/(b)/(c) 24/17/734**. All 1,031
compiler-stage outcomes and all 784 acceptance verdicts agree with the
recorded table. The 711 pre-verifier BTF-resolution failures remain.
The original form audit covers **784 objects / 2,893 functions** and
confirms all **784 published entries end in exits**. Its image SHA-256 is
`7767923836531a11a5d2964facd290364dc481f74cbf6a5a9f821d36208d908f`;
linked IR SHA-256 is
`c9fc6ff4c7f16747e6702f3868b0323abf4232cf92c024538b35214229936fda`.

The initial reload accidentally requested the newer L1 component flag,
which f696 does not support. All 784 loads and zero admissions from that
unsupported-flag trial remain in the raw archive. The final reload uses
the recorded ordinary FENTRY flags, with no attach. This corrects the
measurement configuration, not the verifier.

Against the archived last full nine-admission producer, 357 objects change
bytes and 339 change BTF. Five executable layouts change: `complete_walk`,
`serial8250_default_handle_irq`, `serial8250_handle_irq_locked`,
`serial8250_modem_status`, `serial8250_start_tx`. These are exactly the five
large-closure variations already reproduced with the old rule in
[BTF-SOURCE-GLOBALS.md](BTF-SOURCE-GLOBALS.md); each still stops before
verification at missing `bpf_ebpfos_component_fault`. This is not a full
byte-identity claim. The isolated current-cohort pairs above do have
identical executable bytes.

The original 30 invalid instruction-form repairs remain at LLVM IR origins:
whole-LTO callback discovery before cutting, defined-call/static-stack
lowering and prologue alloca placement. Current full and diagnostic form
audits find no indirect callx, reserved R11 operands or invalid terminal
exit/jump forms. All published program entries end in actual exits;
private `.text` functions may jump back to their own return blocks. No final exit or instruction is patched into an ELF object.

## Tests, composition and retained evidence

The new [regression](../../tools/componentizer/test_btf_globals.py) constructs
lost extern descriptions with LLVM APIs and compares actual emitted BTF
against native VAR graphs through libbpf. The old committed pass fails
`global type differs from native VAR: native_pointer`; recovery passes.
The fixture checks qualifiers, source declaration annotations, nested type
tags, complete outer records, incomplete nested pointer targets, missing
descriptions, ambiguous VARs, incompatible scalar storage, untouched
component state, executable-byte equality and repeat-pass idempotence.
Existing type recovery, import/definition and eight source-record cases pass.
Host fixtures do not establish kernel admission or execution.

The final current candidate's 22 admitted objects are also offered to the
standard composer in real KVM. The guest ends with
`composition devices/manifest: No such file or directory` and
`COMPOSED_GUEST_EXIT 1`; the harness reports missing load verdicts.
No binding or composed function execution is measured. The pinned image
does not provide the composition prerequisites used by this harness.
Zero-bound native controls are not composed equality evidence. Arena
compatibility isolation is not verification.

Raw evidence: `results/v-btf-global-imports-20261005.tar.gz`
(297,966,459 bytes; SHA-256
`66747a37a657abf40d3d6169567951494bda7a024af29e5f412c921e24cbe39f`),
including final
objects, all compiler failures, frozen C++ producers, test results, complete
comparison, stock-load wire/decoded logs, form audits, composition failure
and explicitly cited CU regression IR. Completed trials are separately
compressed inside it, with verified content hashes. Unused owned build
directories and duplicate archives were removed before builds; one directory
per active variant was reused. Final compression is integrity/hash checked
before expanded evidence and owned intermediates are removed. The final
shared-disk reading is 77% used; no other lane's files were removed.

The [complete comparison](btf-global-imports-20261005.tsv) has 2,064 rows:
1,031 original, 1,004 frozen matching 12cafe and 29 diagnostic roots.
No newer repin is claimed.

**End counts: original 784 compiled / 9 accepted, (a)/(b)/(c) 24/17/734;
frozen matching 12cafe 145/22, classes 27/17/79; pointer-global diagnostic
29/0, classes 1/1/27. No new admission or composed gain.**
