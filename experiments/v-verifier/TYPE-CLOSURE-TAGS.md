# Tagged mapping reader experiment, 2026-10-07

Selected source roots are `folio_anon_vma` and `folio_mapping`, two leaves in
the canonical `2d3e88d9f` configured image. Neither is BusyBox-traced. Both
original bodies compile, with no imported storage, assembly, direct callee
or unresolved indirect call. This experiment has **zero admitted/running
source functions**; it does not establish a completed tagged-pointer pilot.
The separately executed native oracle completes 64 fixture cases. No paired
eBPF execution count or differential success is claimed for the readers.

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

Unsupported bases, masks, widths, address spaces or storage producer
relations remain unchanged. In particular, the pass does not infer low bits
of a pointer loaded from `folio.mapping` from the containing struct's BTF
name or alignment. The surviving source masks therefore remain an explicit
admission obligation. The extra call's performance is unmeasured; there is
no broad rollout or assertion that the entire tagged idiom is handled.

Compiler units compare **63 host cases / 567 scalar results, zero
differences**, including negative GEP indices and typed element scaling.
Two local masks and one encoder are recovered; one tag addition is
materialized. Six unsupported controls remain unchanged: unknown or
insufficient base alignment, a non-tag mask, an unknown loaded pointer,
unknown encoder alignment and an unbounded encoder tag. Reapplying the pass
changes nothing. These are host compiler tests, not kernel closure proofs.

## Observed stock boundaries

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

The current scalar-only candidate materializes both fixture tag additions;
the original source masks remain unrecovered. Its complete object still
rejects at the same source mask, now instruction 87: **190 processed
instructions, maximum four states per instruction, 17 total / 16 peak
states**, unchanged 1,000,000 limit. The log preserves the mapping's
`map_value` kind and bounded zero-to-three offset through the stack field
and direct Linux call. Both native logs have the same 64 outputs (four
non-NULL anonymous identities and two non-NULL file identities). There is
no BPF reader output to compare because load failed.

This is the missing relation: the source word carries a pointer capability,
but the compiler must carry its scalar tag facts across storage and private
calls too. A BTF cast cannot legalize the pointer mask. Reaching-store/alias
analysis and a verified owner/private-call representation must preserve the
same encoded bytes, nullable alternatives and lifetime. An arbitrary
scalar-to-pointer cast, runtime validation or native fallback is no remedy.

## Execution identity, evidence and reproduction

Every reader experiment uses real four-vCPU KVM with separate native and
BPF guests, 3,072 MiB each. Source is Linux
`2d3e88d9fb7725029ffa85e56a6374b204d77a57`, LLVM 18.1.3. The execution bed
is separately identified Linux `7.1.8-00303-g48cdc9785170`, GCC 13.3.0 /
GNU ld 2.42, image SHA256
`7ed994436eaea0a6cc4859b5eb10d71cccf3710da2972cf20d7b70f3b094821b`.
The actual stock verifier source SHA256 is
`54413fe458bf1b579af78b76415fb27935aab82f41e4c794847dce63da1bb8b1`.
Limits and checker are unchanged. Native guests report status zero; BPF
load rejections report status one. These are ordinary syscall closure-load
tests, not native substitution or an all-eBPF boot.

Compressed untracked raw evidence, with every listed payload checked:

| Archive under `results/` | Checked payloads | Bytes | SHA256 |
| --- | ---: | ---: | --- |
| `v-tagged-or-control-2d3e88d-20261007.tar.gz` | 52 | 26,132,801 | `45d163c5a384750f6a2518677ec272b5e4dcfa0e46f87106604939a6d4db2b7a` |
| `v-tagged-offset-recovery-2d3e88d-20261007.tar.gz` | 65 | 30,742,966 | `ef46070576bc1f4503ad358f371a90cd2fbfdd5d2b1179a8535139d2a1d1cc5c` |
| `v-tagged-stack-addition-2d3e88d-20261007.tar.gz` | 66 | 30,755,657 | `52e886b1b2d82ef1aba89034acbb5e0647d7cd8b9d05113acda9202503b5323b` |
| `v-tagged-map-or-control-2d3e88d-20261007.tar.gz` | 49 | 26,108,259 | `0bc499edf3a645cfd88915a3f17455ad93ad83801dd269efa798b91b0aee5e1f` |
| `v-tagged-map-recovery-2d3e88d-20261007.tar.gz` | 73 | 30,810,665 | `15225fe33c2233ad48fd7490996119d60ad7ce36747bfe1f46d19ce290cb81d6` |

The final archive retains the current C++ prototype and plugin, source and
final graphs/IR, exact BTF layouts, object/disassembly, original source and
fixture snapshots, all commands, unit controls, both guest logs, raw stock
rejection and image/config/compiler identities. Earlier archives retain the
unmodified baseline and failed form experiments; they are not admission
results. Expanded directories and unused build intermediates are removed.
Only one lane build directory is retained.

```sh
python3 tools/componentizer/idioms/test_pointer_low_bits.py \
  --results results/v-tagged-units-repeat
python3 experiments/v-verifier/run-list-closures.py \
  --canonical /workspaces/canonical/20261006-2d3e88d9f \
  --fixture tagged --retain-members --pointer-low-bits \
  --results results/v-tagged-readers-repeat \
  --image .build/kernel-x86_64/arch/x86/boot/bzImage
```

Successful source-closure counts remain **nine configured-image roots,
seven BusyBox-traced roots, 22,272 paired cases**. Tagged-pointer completed
pilots remain **0 admitted / 0 running**. Each selected reader object has
one measured class-(a) stock type rejection, classes (b)/(c) zero; no
independently measured per-root rejection verdict or whole-cohort recount
is inferred from that object-level result.
