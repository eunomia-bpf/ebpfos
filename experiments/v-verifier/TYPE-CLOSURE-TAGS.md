# Tagged mapping reader experiment, 2026-10-07

`folio_anon_vma` and `folio_mapping` now have complete typed closure proofs:
**2 admitted / 2 running, 64 paired cases, zero differences**, in separate
four-vCPU KVM guests. Both original source bodies are retained and executed,
with no native import or unresolved callee. The exact object also passes
stock admission on the canonical image with all six BTF function records.
These are configured-image leaves **outside the BusyBox trace**; traced
coverage increases by zero. Shared tagged publication is not proved.

## Source form and fixtures

`kernel/mm/util.c` preserves the actual source algorithms. The anonymous
reader checks `(mapping & 3) == 1`, subtracts one and returns the selected
pointer. The file-mapping reader tests the source slab discriminator, then
returns the mapping only when its two low bits are zero. Swap is disabled in
this source configuration; no swap callee is silently omitted.

Exact source BTF describes a 256-byte folio, 88-byte anonymous mapping and
152-byte file mapping. The eBPF driver constructs the whole folio and writes
its actual mapping field. Initially the targets were private stack objects;
the final fixture uses typed persistent objects in ordinary BPF data-map
storage. The native driver uses real static objects separately. These are
test-owned objects, not imports from a running Linux subsystem. Both source
closures are readers, so there is no owner-construction export to call.

Each reader receives all four tag values, a live target or a zero base, and
four high-byte page-type profiles, including both slab outcomes. Results
compare NULL or fixture target identity; unexpected non-NULL identity is a
separate result. No unrelated physical addresses or shortened digests are
compared. Reserved flag combinations and zero-base encodings are format
diagnostics, not claims about a live producer's published folios. The test
does not establish allocation, publication, reclamation or concurrent MM
lifetime. Source branches and field layouts remain unchanged.

## Generic compiler prototype and soundness

The optional C++ LLVM pass is
[`pointer_low_bits.cpp`](../../tools/componentizer/idioms/pointer_low_bits.cpp),
invoked only with the closure harness's `--pointer-low-bits` pilot option.
The optional `ebpfos-private-tag-facts` module pass, implemented in
[`private_tag_facts.h`](../../tools/componentizer/idioms/private_tag_facts.h),
is selected with `--private-tag-facts`. Both remain experimental.
It uses existing LLVM facts rather than function names or source/IR text:

- For base alignment `A` and scalar tag `0 <= t < A`, base OR tag equals
  base plus the same byte offset. An integral, full-width IR encoding can
  retain its real pointer capability through a GEP.
- For a proper low-bit mask `M < A`, `(base+offset) & M` equals `offset & M`.
  The scalar expression retains GEP scaling, signed index extension,
  constant offsets and modular index-width arithmetic. Pointer bounds and
  lifetime still come from the original allocation and caller.
- BPF's backend can select bitwise OR for an aligned pointer addition. The
  prototype materializes the bounded scalar index through a compiled
  private BPF subprogram whose entire body returns its scalar argument.
  The caller then performs the actual pointer addition. The stock verifier
  follows the exact scalar range and pointer bounds through every body;
  there is no opaque trusted operation or native dependency. No pointer is
  passed to, or returned by, this extra subprogram.

The private-call pass recovers the remaining discriminator relation without
changing encoded fields or asserting new pointer authority. A source leaf
must be private and read-only, use one ordinary pointer load at a constant
argument-relative offset, and inspect the same proper low-bit mask. Every
callee use must be a supported direct call. Every caller must supply an
uncaptured alloca whose field has the same reaching pointer store on every
predecessor path. Unknown aliases, overlapping writes, volatile/atomic
accesses, divergent stores and cycles reject recovery. No function names or
source/IR text are matched.

The store's value must have known scalar low bits: aligned base plus GEP
offset; an integral encoded word; or select/acyclic-PHI alternatives that all
have such facts. The pass emits the equivalent scalar tag at the caller and
appends an unsigned 64-bit argument to the private source leaf. It replaces
only the low-bit projection. The actual pointer load, discriminator branches,
subtraction and pointer result remain source instructions. BTF retains the
original pointer prototype plus the real scalar argument. Public functions,
unknown/address-taken callers, musttail calls, operand bundles and an already
full five-register argument ABI are excluded.

Soundness follows from the unchanged reaching word and the callee's inability
to mutate it: the scalar argument equals the source mask on every supported
execution. Alignment zeros the base tag bits; GEP arithmetic preserves index
width, signed extension, scaling and modular offsets. The nonescaping private
object has no concurrent publisher. Source encoded bytes and pointer kind,
allocation bounds, NULL/immediate alternatives and lifetime are retained.
The stock verifier checks the complete direct-call graph. This is a private
compiled ABI change, not an L1 decoder or runtime admission check.

For `folio_mapping`, the reaching store precedes the slab-profile branches;
all predecessor paths lead back to that same store, and only the disjoint
page-type field can change. An initial same-block rule recovers only
`folio_anon_vma` and the combined object still rejects at the other source
mask. The CFG rule recovers both actual reader sites at offset 24, mask 3.
Unknown storage and public or shared encoded-pointer protocols remain
unsupported. Publication, reference acquisition, reclamation, arbitrary
scalar-to-pointer authority and pointer dereference exports are not proved.
Performance of the extra scalar call/argument is unmeasured; no broad rollout
or claim that the whole tagged idiom is handled is made.

Compiler units compare **63 host cases / 567 scalar results, zero
differences**, including negative GEP indices and typed element scaling.
Two local masks and one encoder are recovered; one tag addition is
materialized. Six unsupported controls remain unchanged: unknown or
insufficient base alignment, a non-tag mask, an unknown loaded pointer,
unknown encoder alignment and an unbounded encoder tag. Reapplying the pass
changes nothing. These are host compiler tests, not kernel closure proofs.
The private-call units add **254 host cases / 762 scalar results, zero
differences**: select, PHI and CFG reaching-store inputs, including negative
offsets and zero-base alternatives. Twelve unsupported reader controls stay
unrecovered (public, captured, volatile, atomic, overlapping store, unknown
producer, alias uncertainty, divergent stores, mixed known/unknown callers,
cycles, operand bundles and full BPF argument ABI). Reapplication is inert.

## Earlier stock boundaries

The stack-backed control stops at a producer's emitted pointer OR:

```text
14: (4f) r2 |= r3
R2 bitwise operator |= on pointer prohibited
processed 12 insns (limit 1000000)
```

The first local IR recovery changes no real site: the problematic OR appears
during instruction selection, and the readers' loaded-pointer masks lack
producer facts. A discarded prototype returned the computed pointer from
an extra compiled subprogram. Stock admission followed its addition but
rejected `cannot return stack pointer to the caller`. That pointer-returning
prototype is retained only in a historical result archive; the current
pass uses the scalar-only subprogram.

With persistent typed targets, the baseline reaches the actual file-mapping
reader. The verifier retains its data-map pointer through the caller's
folio stack slot, then rejects the source mask:

```text
80: (79) r0 = *(u64 *)(r1 +24)
82: (57) r1 &= 3
R1 bitwise operator &= on pointer prohibited
processed 218 insns (limit 1000000)
```

The earlier scalar-only candidate materialized both fixture tag additions;
the original source masks remained unrecovered. Its complete object
rejected at the same source mask, now instruction 87: **190 processed
instructions, maximum four states per instruction, 17 total / 16 peak
states**, unchanged 1,000,000 limit. The log preserves the mapping's
`map_value` kind and bounded zero-to-three offset through the stack field
and direct Linux call. Both native logs have the same 64 outputs (four
non-NULL anonymous identities and two non-NULL file identities). There is
no BPF reader output to compare because load failed.

## Typed admission and the observed BTF failure

The first cross-call CFG candidate produced 64 matching outputs, but libbpf
had discarded rejected optional BTF before loading it. A fresh canonical
body census reported `missing function info count=0`. **That execution is
not counted as a typed closure proof.** Retained raw summaries in its early
archive describe bytecode admission; the function-record audit supersedes
that interpretation. This was caught before the step was committed.

A separate diagnostic preserves the exact BTF rejection:

```text
[14] FUNC __ebpfos_pointer_offset_index type_id=12 Invalid arg#1
CLOSURE_MISSING_BTF btf_id=0 function_records=0
```

The scalar index helper's parameter lacked a retained debug description.
The C++ pass now creates the real named parameter at helper IR generation;
the new private tag argument is also explicitly retained. The final source
object has **byte-identical `.text` and `syscall` sections** to the rejected
BTF control; only type/debug metadata is corrected. No ELF or bytecode
rewriting is used. The runner now rejects a load lacking `btf_id` or function
records, and uses separate BTF/program log buffers so a BTF failure cannot
be overwritten by the later program log. These checks catch this observed
measurement bug; verifier rules are unchanged.

The final object loads with BTF and all six compiled bodies: entry,
`anon_fixture`, `mapping_fixture`, scalar index helper, and both original
source readers. Its stock verifier processes **317 instructions**, maximum
three states per instruction, **28 total / 28 peak states**, unchanged
1,000,000 limit. The JIT reports 891 bytes. Both separate four-vCPU guests
complete: **64 matched outputs**, four non-NULL anonymous identities and
two file identities; no unexpected identity is returned. These bounded
fixture cases are not a proof of live MM publication or concurrent lifetime.

## Canonical load and selected-source identity join succeeded

The exact object also loads with all six function records in four-vCPU KVM
on the pinned canonical image: **317 processed instructions, 28 total / peak
states**, JIT 867 bytes. Execution comparisons above use the separately
identified test bed; no canonical-image test-run claim is made.

The initial join rejected the changed shared `vmlinux`: expected ELF SHA256
`c422a0f6e274487378442e809df3cb4e5798f1f3aa2ceddaa4edd4840e9b6b9b`,
observed `ebbb08d17f531b88dcb3432e55c9f4615a7faeac5b2505a75af45717b15fb29b`.
Its `.BTF` also differs from the saved raw BTF. That failure remains archived;
the changed ELF is not re-pinned and is not treated as the full source identity.

M2 added a selected-source recheck in `fb886038`. It rebuilds the archived
C++ LLVM/libbpf extractor, extracts the same roots from the pinned original
IR, and regenerates the same closure and fixture declarations from pinned
raw BTF. This lane reproduced that audit: **closure bitcode, source graph and
complete type header match byte for byte**. IR, image, config and raw BTF
retain their recorded hashes. The recheck establishes exactly the selected
source bodies and declarations; it makes no claim about unrelated changed
ELF contents. Stock verifier semantics and limits remain unchanged.

The successful audit joins both tagged readers. All **11 V configured-image
roots are now identity-joined**, including seven BusyBox-traced roots. The
tagged pair adds zero traced coverage. This audit reuses the exact object and
separate four-vCPU execution evidence above; **no new KVM run** is claimed.
Its source snapshots, commands, rebuilt projections and outcome are saved in
`results/v-tagged-source-join-20261007.tar.gz` (16 checked payloads,
20,661,915 bytes; SHA256
`7671df12b318691981bdad3fb2a15b5001ae8b0620a449ee2b8169493e1101dd`).

## Execution identity, evidence and reproduction

Every reader experiment uses real four-vCPU KVM with separate native and
BPF guests, 3,072 MiB each. Source is Linux
`2d3e88d9fb7725029ffa85e56a6374b204d77a57`, LLVM 18.1.3. The execution bed
is separately identified Linux `7.1.8-00303-g48cdc9785170`, GCC 13.3.0 /
GNU ld 2.42, image SHA256
`7ed994436eaea0a6cc4859b5eb10d71cccf3710da2972cf20d7b70f3b094821b`.
The actual stock verifier source SHA256 is
`54413fe458bf1b579af78b76415fb27935aab82f41e4c794847dce63da1bb8b1`.
Limits and checker are unchanged. Native and final BPF guests report status
zero; earlier rejections and missing-BTF audits report status one. These are
ordinary syscall closure tests, not an all-eBPF boot.

Compressed untracked raw evidence, with every listed payload checked:

| Archive under `results/` | Checked payloads | Bytes | SHA256 |
| --- | ---: | ---: | --- |
| `v-tagged-or-control-2d3e88d-20261007.tar.gz` | 52 | 26,132,801 | `45d163c5a384750f6a2518677ec272b5e4dcfa0e46f87106604939a6d4db2b7a` |
| `v-tagged-offset-recovery-2d3e88d-20261007.tar.gz` | 65 | 30,742,966 | `ef46070576bc1f4503ad358f371a90cd2fbfdd5d2b1179a8535139d2a1d1cc5c` |
| `v-tagged-stack-addition-2d3e88d-20261007.tar.gz` | 66 | 30,755,657 | `52e886b1b2d82ef1aba89034acbb5e0647d7cd8b9d05113acda9202503b5323b` |
| `v-tagged-map-or-control-2d3e88d-20261007.tar.gz` | 49 | 26,108,259 | `0bc499edf3a645cfd88915a3f17455ad93ad83801dd269efa798b91b0aee5e1f` |
| `v-tagged-map-recovery-2d3e88d-20261007.tar.gz` | 73 | 30,810,665 | `15225fe33c2233ad48fd7490996119d60ad7ce36747bfe1f46d19ce290cb81d6` |

| `v-tagged-private-facts-2d3e88d-20261007.tar.gz` | 61 | 35,424,072 | `0666b701a70a433fccffeea1ca4ac7011d0219917a841ffda82945b442607047` |
| `v-tagged-private-cfg-2d3e88d-20261007.tar.gz` | 95 | 40,050,390 | `7af07016acc316b1dd98c5e8d10c8b12cf5492c4fb632b5de1f43ac605bca325` |
| `v-tagged-btf-control-admission-2d3e88d-20261007.tar.gz` | 9 | 2,473,744 | `49f323a4ac6304970fd4d77344212a1ce8153d4c5eb95581b0e3eace38919b51` |
| `v-tagged-typed-private-2d3e88d-20261007.tar.gz` | 61 | 35,420,519 | `627ece5bc6ba3d062dfd78e96348bbf1ab0513a83672cfbd232d696825b5b4c0` |
| `v-tagged-btf-diagnostic-2d3e88d-20261007.tar.gz` | 61 | 35,424,148 | `aa55268b123d250a4377590cc0fe5793505fad2ef61eb114ca74e4ea6e13fe09` |
| `v-tagged-complete-btf-2d3e88d-20261007.tar.gz` | 94 | 35,435,035 | `aaa46fbf82e04f997781377d3af98aeff5de8aef73acd96b2030ce0e8d374e1b` |
| `v-tagged-canonical-admission-2d3e88d-20261007.tar.gz` | 17 | 7,087,402 | `6f75382d1af2be613d8d6d73c526be393b4123c29cfbb6e10a88f3b1216e98b6` |

The final complete-BTF archive retains the successful C++ pass/plugin,
source/final graphs and IR, exact BTF layouts/prototype report, object and
disassembly, source/fixture snapshots, both compiler unit suites, all commands,
separate guest logs, raw stock admission and image/config/compiler identities.
The exact object SHA256 is
`029503bb1549e4598ce63a22353528b940a068eeef96f674b978c1eb4f96cd40`.
Earlier archives are controls or discarded forms: specifically, the private-CFG
archive's bytecode execution lacks retained BTF and is not a typed proof;
the typed-private/diagnostic runs correctly stop before execution. The
canonical audit of that control is retained separately. Expanded directories
and unused build intermediates are removed; one lane build directory remains.

```sh
python3 tools/componentizer/idioms/test_pointer_low_bits.py \
  --results results/v-tagged-units-repeat
python3 tools/componentizer/idioms/test_private_tag_facts.py \
  --results results/v-tagged-private-units-repeat
python3 experiments/v-verifier/run-list-closures.py \
  --canonical /workspaces/canonical/20261006-2d3e88d9f \
  --fixture tagged --retain-members --pointer-low-bits --private-tag-facts \
  --results results/v-tagged-readers-repeat \
  --image .build/kernel-x86_64/arch/x86/boot/bzImage
```

Successful type source-closure totals are now **11 identity-joined configured-image roots,
seven BusyBox-traced roots, 22,336 paired cases**. Tagged-pointer pilots
are **2 admitted / 2 running**, scoped to private read-only aligned producers.
**Final selected-pilot classes (a)/(b)/(c): 0/0/0.** The earlier same-block
combined object had one measured class-(a) rejection. No full BusyBox-cohort
recount or traced gain is inferred from these configured-image pilots.
