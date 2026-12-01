# A raw BTF fixture did not tell libbpf its pointer width

Raw BTF does not carry an architecture pointer width directly. A hand-built fixture can lack the fundamental type information libbpf uses to infer it, even on a 64-bit host.

## What happened

On 2026-10-10 [ee0b236f](https://github.com/eunomia-bpf/ebpfos/commit/ee0b236f) records the SC raw-BTF control failing its pointer-size comparison. Libbpf returned zero with only a custom integer name and eight after adding an eight-byte fundamental `unsigned long`. Evidence: `results/sc-array-index-effects-20261010.tar.gz`, `unknown-pointer-width.json`, `known-pointer-width.json`, `pointer-width-failure.log`, `pointer-width.cpp`. [Configured libbpf code](../../kernel/tools/lib/bpf/btf.c) documents `btf__pointer_size` inference. The host stayed 64-bit; no KVM or product acceptance change was involved.

The earlier 2026-10-05 [M3 pointer-array interior record](../history/toolchain-before-end-state/retired-takeover/experiments/m3-components/README.md) used `field-ownership --elf <matching-image>` because raw BTF omitted pointer width. It kept width unknown without ELF, rather than guessing from the build host or neighboring fields. Qualifiers, typedefs and pointer arrays then used the actual input ABI. `maple_range_64.meta` overlapped the tail of `slot`; its candidate owner was removed without changing layout hashes, scalar inputs or admission counts. ELF32/ELF64 controls covered overlap, adjacency and unknown size. Raw: `results/m3-pointer-overlap-20261005/`. This is an earlier real-input example of the same missing-width fact. Prefer actual ELF ABI for product analysis; adding a fundamental integer to a hand-built diagnostic fixture serves a different input scope. Neither width source proves ownership or changes stock semantics.

## Root cause

The fixture’s metadata did not supply the type spelling/size needed by that inference. Host width was not a substitute for the input BTF’s ABI.

## Options and trade-offs

Guessing the host width would conceal mismatched input ABIs. Providing a faithful fundamental type or an explicit width where the real format/API supports it costs small fixture effort. Preserving an unknown-width failure is safer than silently accepting it. This supports P2/P4’s exact metadata, leaves stock verification unchanged, and has no measured runtime cost.

## Decision and rule location

The SC fixture metadata was corrected; the product comparison was unchanged. [Design Compilation](../../docs/design.md) owns matching input layouts and [CONTRIBUTING.md](../../CONTRIBUTING.md) owns real producer identities.

## Notice it early

Query pointer width from the actual input BTF before interpreting pointer fields; test unknown metadata independently from a known eight-byte control.

## Related lessons

The October 12 [IDTR binding controls/CSV](../../experiments/p-asm-files/idtr-20261012.md)
repeat this trap: an eight-byte integer named `word` leaves libbpf's width
unknown and ImageTypes refuses the fixture. Naming that diagnostic fundamental
type `unsigned long` repairs inference; all 31 ABI/layout controls pass. Raw:
`results/p-idtr-20261012/binding-controls.log` and `binding-controls-final.log`.
The product still reads the actual image BTF.

[btf storage extent](btf-storage-extent.md), [debug type recovery](debug-type-recovery.md), [measurement identity drift](measurement-identity-drift.md).

## Scalar-only raw BTF recurrence, 2026-10-13

The [boolean frame controls/CSV](../../experiments/p-asm-files/native-call-declarations-20261013.md)
initially stop at “BTF and LLVM pointer storage sizes differ”: the detached
small metadata lacks a fundamental long type needed for width inference.
Embedding the same producer BTF with `pahole -J` in its actual 64-bit ELF
repairs the diagnostic input. The product layout check is unchanged;
`results/p-native-call-declarations-20261013/boolean-before.log.gz` retains
the failure, with final source objects and five controls beside it.

The [extern declaration controls/CSV](../../experiments/p-asm-files/native-extern-debug-20261013.md)
repeat the same scalar-only detached-BTF trap. The final fixture uses `pahole
-J` to embed its metadata in its actual ELF64, rather than guessing a host
width; product layout checks remain unchanged. Failed first evidence and all
13 passing declaration controls are compressed in
`results/p-native-extern-debug-20261013/controls-first.log.gz` and
`controls.log.gz`.


## Guarded record migration, 2026-10-14

The [exec-container migration analysis](../archive/experiments/rt-component-runtime/binprm-layout-analysis.md)
repeats the unknown-width trap in the C++ migration planner. Its prior
pointer-free mode constructs `BtfModel` with no pointer ABI. Applying that
model to `linux_binprm` makes `vma` have unknown extent `-1`; the nested
preflight refuses before emitting C or running KVM. The complete failure and
field-specific host retry remain in `results/rt-binprm-layout-20261014-02/`.
The explicit null-pointer policy now supplies each input ELF's actual pointer
width through `elfPointerSize`, rather than using the host width or guessing
from adjacent fields. Non-null references still refuse before target stores;
known width alone grants no reference-copy or rebasing authority. The final
KVM migration additionally tests a real pointer into the retained buffer and
observes both objects unchanged on refusal.

## Array storage control recurrence, 2026-10-14

The [SC array storage controls/CSV](../archive/experiments/sc-static-calls/ARRAY-STORAGE-20261014.md)
repeat the raw-BTF inference trap: serializing a custom `word` integer loses
the in-memory pointer-size setting, and ImageTypes refuses on reread. The
fixture now declares fundamental `unsigned long`; all 13 final controls pass
without changing the product comparison. The first failure and both small
metadata files remain in `results/sc-array-storage-20261014/evidence.tar.gz`.

The October18 [P entry-pointee controls/CSVs](../experiments/p-asm-files/entry-pointee-20261018/analysis.md) repeats unknown pointer width with raw integer word. Fundamental unsigned long8 fixes only the diagnostic BTF;the DI fundamental spelling and complete root layout must also match. The failed raw-width/integer-name/layout controls remain compressed under results/p-entry-pointee-20261018/;19 final controls pass without changing product layout checks.


The October19 [scalar-pointee controls/CSVs](../experiments/p-asm-files/scalar-pointees-20261019/analysis.md) repeats the detached-BTF trap when the new fixture contains only32-bit custom word types. ImageTypes rejects unknown pointer storage width before any KVM. Adding fundamental unsigned long8 to the diagnostic BTF fixes serialization/reread;all55 controls pass. The product still requires the actual input width and exact source/native layout. Failed output remains in raw initial-expanded-controls.json.gz.

The [U selector-width controls](../archive/experiments/u-imports/helper-closure-20261026/analysis.md) repeat the raw fixture trap: btf__set_pointer_size changes only the in-memory handle and a custom word does not preserve an inferable ABI after serialization. ImageTypes correctly aborts on reread. Adding the fixture's actual eight-byte fundamental long unsigned int repairs only that input; fifteen final controls pass and the real image-width check remains intact. The failed commands and original raw BTF remain under results/u-helper-closure-20261026/width-controls/.
