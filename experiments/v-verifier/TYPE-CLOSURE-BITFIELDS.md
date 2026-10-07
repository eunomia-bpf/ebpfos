# Source bitfield closure, 2026-10-07

`tracefs_d_revalidate` from the canonical `2d3e88d9f` BusyBox cohort has
its complete Linux source closure compiled, admitted by the stock verifier
and running in four-vCPU KVM: **1,024 paired cases, zero differences**.
The native oracle executes the same original x86 source closure with the
same fixtures in a separate guest. This is one bitfield pilot; the required
second or third real function and general bitfield updates remained open
at this step. The later [event-reader test](TYPE-CLOSURE-EVENTS.md) adds two
configured-image readers outside the BusyBox trace, completing three
unsigned read pilots; updates and other extraction forms remain open.

## Native verifier form and soundness

The complete compiled caller constructs a 192-byte `dentry` and an 88-byte
`eventfs_inode`, using the exact source BTF layouts. There is no constructor
export in this singleton source closure. The driver stores the live event
pointer or NULL in `dentry.d_fsdata`. That field is `void *` in C; the
stock verifier retains the actual stack-region provenance through the store,
load and direct BPF call. The original Linux body reads no inode/name/flags
argument, calls no function and imports no storage.

The source reads `eventfs_inode.is_freed`. Source BTF places this unsigned
one-bit member at bit 640 (byte 80), followed by `is_events` at bit 641 and
the 30-bit `nr_entries` at bit 642. The original IR loads a 32-bit storage
unit, ANDs it with one, then XORs with one. LLVM retains those semantics in
BPF. No guessed scalar-to-pointer conversion, cast helper, bitfield service,
source rewrite or verifier modification is needed for this private-region
subset. The input object's allocation, bounds and lifetime come from its
complete caller, not its BTF name.

The fixture varies NULL/non-NULL, both one-bit fields, zero/one/two counts,
the high count bit, maximum count and alternating/pseudorandom neighboring
bits. It also varies `ino` and the unused flags argument. Of 1,024 results,
768 are one and 256 are zero in both guests. Neighboring all-one and high-bit
storage patterns therefore do not turn the selected bit into a wider test.
Counts are metadata extraction fixtures, not populated live event directories.

The proof scope is an unsigned nonvolatile field read in a known private
region, on the configured little-endian x86/BPF layouts. It does not prove
RCU lifetime, concurrent event deletion, eventfs registration, signed or
spanning extraction, packed/unaligned accesses, volatile/atomic storage,
bitfield writes, union-pointer alternatives or a live tracefs subsystem.
The fixtures never expose a native kernel object to eBPF.

## Selection and dependency audit

`bitfield_sites.cpp` is a read-only LLVM/libbpf diagnostic, not a generator
or lowering. It reports integer loads whose source-BTF struct view contains
bitfields, using constant GEP offsets, function signatures and pointer-field
loads. A named LLVM record annotation after a `void *` load must match the
BTF record's size; this is a candidate annotation and supplies no authority.
The report excludes arrays, unions, dynamic offsets and unmatched records.
It does not infer which contained field is selected by the subsequent mask.
Candidate source instructions and their consumers are retained for review.

This scan finds **49 candidate functions / 116 load sites**, with two leaves:
`tracefs_d_revalidate` and `fpstate_reset`. The latter's complete source
closure rejects on external configuration storage (`fpu_user_cfg`);
configuration values are not invented. The next small MM initialization
candidate, `__tlb_gather_mmu`, imports the per-CPU `current_task` through
inline assembly and also contains a locked update. It is not a completed
pilot. No function body, branch or dependency is cut to admit either one.

That second audit exposed a generic extractor defect: inline assembly was
retained, but its operands were skipped during dependency traversal. The
C++ extractor now traverses those operands like other source instructions.
The regression rejects an external global used only as an assembly argument
and preserves initialized internal storage, verified by LLVM. The real MM
candidate now correctly rejects `current_task`. Re-extracting the successful
tracefs closure after the fix produces byte-identical bitcode; its executed
and canonically admitted object is unchanged. This fixes source-closure
accounting, not an assembly semantics or per-CPU lowering.

## Actual admission and execution

Source is Linux `2d3e88d9fb7725029ffa85e56a6374b204d77a57` and LLVM
18.1.3, from `/workspaces/canonical/20261006-2d3e88d9f/`. The C++ extraction
and MC pipeline retains the original root as a named direct BPF subprogram;
the final program has entry, fixture constructor and Linux root. The selected
source contains no assembly, direct callee or unresolved dependency.

Ordinary syscall test-run uses the retained Linux
`7.1.8-00303-g48cdc9785170` test image (GCC 13.3.0 / GNU ld 2.42); old project
options are unused. Both separate guests have four vCPUs and 3,072 MiB and
report status zero. The stock verifier processes **143 instructions** against
its unchanged 1,000,000 limit, maximum one state per instruction, ten total
and peak states. JIT output is **467 bytes / three subprograms**.

The exact same object also passes fresh stock admission on the canonical
image in four-vCPU KVM. Its BTF records name all three bodies, including the
real Linux root. M2's source/final/loaded-body and paired-output join passes.
The canonical image lacks syscall test-run support; execution evidence comes
from the separately identified test image, not the canonical image. These
are source-closure tests, not native substitution or an all-eBPF boot.

## Evidence and reproduction

```sh
python3 experiments/v-verifier/run-list-closures.py \
  --canonical /workspaces/canonical/20261006-2d3e88d9f \
  --fixture bitfields --retain-members \
  --results results/v-bitfield-source-closures-repeat \
  --image .build/kernel-x86_64/arch/x86/boot/bzImage
python3 experiments/v-verifier/test_closure_asm_storage.py \
  --tool .build/v-type-closures/closure-tool
```

Raw evidence is `results/v-bitfield-source-closures-2d3e88d-20261007.tar.gz`:
source/final graphs, original/lowered/final bitcode, object/disassembly,
source and fixture/tool snapshots, layouts, commands, both guest logs,
stock output, candidate scan and honest dependency rejection logs, and the
assembly-storage regression and identical-bitcode audit. Test-image bytes
and release verifier source remain in the earlier list archive; this archive
records the same image's configuration and identities.

Object SHA256:
`fc795b063c91b1f80167a8ef4dca22b89c9dd0bf11a67cfe3c243076b2c66168`.
Fresh canonical admission and body accounting are in
`results/v-bitfield-canonical-admission-2d3e88d-20261007.tar.gz`.
[Combined outcomes](type-closure-outcomes.json) record caller limits.

The source archive has 67 checked payloads, 21,508,433 compressed bytes,
SHA256 `4065198cfb3b2f6d8e6b24f605016a56cdf9ec5a27e4639c0057da59725954fa`.
The canonical archive has 13 checked payloads, 2,474,286 compressed bytes,
SHA256 `39d063b7cf333dcf61c0bb5b5584f9d25e824b2aa01e443925e14651da9335d2`.

**End counts: 1 compiled / 1 accepted / 1 running; classes (a)/(b)/(c)
0/0/0 in the selected pilot; 1,024 paired cases / zero differences.**
The lane now has seven distinct accepted/running roots and 5,888 paired
cases. Rejected selection candidates are not counted as admitted closures.
