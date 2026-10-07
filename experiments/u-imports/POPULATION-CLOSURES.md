# Original population accounting closure — 2026-10-07

**Four compiled / four stock-admitted / four running**, with **1,024 paired
cases and zero differences** in separate four-vCPU native/BPF KVM guests.
The exact object also passes a fresh load on the saved canonical stock image.

`pcpu_chunk_populated` → `__bitmap_set` and `pcpu_chunk_depopulated` →
`__bitmap_clear` form the complete original direct-call closure. Both callers
are M2's small field/global-write deficits. Two bookkeeping bodies are new;
the bitmap bodies repeat in this distinct caller context.

## Form and soundness

Existing C++ component linking follows LLVM operands to retain the actual
`pcpu_reserved_chunk`, `pcpu_nr_populated` and `pcpu_nr_empty_pop_pages`
definitions and initializers. Without these definitions, the compiler refuses
the source globals with `global write has no exact source storage contract`;
there is no external address or fallback. The field-contract analysis records
**twelve original writes**: four chunk-member, four global, and four symbolic
bitmap stores. It grants neither ownership nor bounds from the declaration.
`llvm-diff-18` reports no instruction differences between extracted source
and its prepared component. Source calling conventions/visibility are
normalized consistently in both arms; source algorithms remain unchanged.

The source BTF chunk occupies 128 bytes; its zero-length `populated` tail begins
at 120. The caller supplies 160 bytes, so four bitmap words occupy 120–151.
The stock verifier follows this actual allocation through the unchanged
subprogram calls, including full-word loops, tail masks and zero-length paths.
No fabricated tail extent or permissions are added. Stock map allocation
bounds do not establish isolation between every C subobject in that map.

No product generator, source/IR text rewrite, per-function lowering,
native kfunc registration, argument helper, code substitution, staged object
copy or kernel change is introduced. C++ produces code; Python only orchestrates
and reports the pilot. The transitional removal remains delivered in
`a2df0567`; its [inventory](../../docs/history/2026-10-06-transitional-removal.md)
and clean kernel pin remain unchanged.

## Tested protocol and limits

The fixture owns one unpublished extended chunk and linked private globals.
One selection starts with zero population bits/counts, populates then
depopulates a range. The other starts with 256 population bits/counts,
depopulates then populates. Initial global totals include the chunk's
contribution. Both ordinary and isolated branches execute, **512 cases each**;
isolated updates leave the global empty-page total unchanged.

Inputs cover 128 starting offsets, 65 lengths (0–63 or 129), eight zero-length
ranges, 760 word crossings and four ranges ending exactly at bit 256. Each
paired record includes the intermediate four bitmap words/two chunk
counts/two globals, every final 160 storage byte, three guards, final globals
and inputs. Both operation orders restore their initial bitmap and counters.
All output-layout checks, guards and independently checked counter identities
pass. The first harness attempt omitted the loader's 40-word output flag;
the object loaded but the harness stopped before execution. That attempt is
preserved, the flag is corrected, and actual/expected output sizes now have a
diagnostic. The earlier inconsistent counter-initialization fixture is also
retained as a control; final credit uses bitmap-consistent counters only.

The chunk is unreserved: the original NULL `pcpu_reserved_chunk` initializer
stays, so its equality branch is not exercised. Other record pointers remain
NULL and are not dereferenced by these source bodies. Real page allocation,
page population, lock ownership, concurrent shared counters and arbitrary
chunk sizes are unproved. Configured source lockdep assertions are absent
from these bodies, which proves no synchronization. This bookkeeping fixture
does not construct or operate a complete Linux per-CPU allocation subsystem.

Canonical admission: **3,808 analyzed instructions**, unchanged 1,000,000
limit; states **13/157/82** (max per instruction / total / peak).
**Five JIT subprograms / 1,550 bytes**, with all four source FUNC BTF records
actually loaded. No undefined object symbols. **93 write-contract host
controls** and **284 current M2 host tests** pass. All 26 producer/artifact
identity hashes match the files used. Host diagnostics are not admissions.

## Measurement and reproduction

Completed U scoped source bodies move **54→56 compiled/admitted/running
(+2 each)**; private writes/consumers **50→52**. Two queue-body diagnostics
remain included in U's scoped count, not independent image-root credits.
The latest independently published M2 headline is **75/21,462**; new U
arithmetic and accounting source proofs await its evidence join. No traced
credit is inferred. Complete subsystem/switching admissions remain 0, and
all-eBPF boot/BusyBox is untested.

Input: saved canonical `20261006-2d3e88d9f` LLVM18.1.3 IR/raw BTF/config/image;
the overwritten `vmlinux` ELF is not used. Execution bed: clean upstream
Linux 7.1.8 `e5604910b9cd2999d749654d202118fa727c1c83` with NET test-run support.
Stock verifier source SHA256 remains
`54413fe458bf1b579af78b76415fb27935aab82f41e4c794847dce63da1bb8b1`.
Raw commands, identities, tables, compiler refusals, controls and complete
guest output: `results/u-population-closures-20261007.tar.gz`.
Original source/prepared oracle/final IR/object and actual producers remain
under `.build/u-population-closures/`. Archive: **62 byte-checked files / 1,613,264 payload bytes**,
SHA256 `1e2a7d21d646cbe222cd0b8a05d662d2e88d1afa8bbf620ce4a864f7c4ca824d`.
Final object SHA256
`6c28ca2b7bcaba4f81c9eca80e2155575b2c3ed2ac4297bce679ccd54a27b916`.
Pruned **179,652,552 duplicate/intermediate build bytes**. All archived members
were byte-checked before deleting the expanded run; removed Python producers
remain **0/82**. The native oracle uses retained prepared `closure.bc`.

```sh
python3 experiments/u-imports/run-write-closures.py \
  --pilot population \
  --canonical /workspaces/canonical/20261006-2d3e88d9f \
  --image .build/u-endstate-kernel/arch/x86/boot/bzImage \
  --admission-image /workspaces/canonical/20261006-2d3e88d9f/image.bzImage \
  --source-linker .build/u-population-closures/component-link \
  --build .build/u-population-closures \
  --results results/u-population-closures-20261007
```

Build that linker from current `tools/componentizer/component_link/link.cpp`
and `tools/ownership/btf_model.cpp` with LLVM18 and saved libbpf C API/library.
