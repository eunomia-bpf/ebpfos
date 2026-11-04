# Source bitfield closure, 2026-10-07

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

`tracefs_d_revalidate` from the canonical `2d3e88d9f` BusyBox cohort has
its complete Linux source closure compiled, admitted by the stock verifier
and running in four-vCPU KVM: **1,024 paired cases, zero differences**.
The native oracle executes the same original x86 source closure with the
same fixtures in a separate guest. This is one bitfield pilot; the required
second or third real function and general bitfield updates remained open
at this step. The later [event-reader test](TYPE-CLOSURE-EVENTS.md) adds two
configured-image readers outside the BusyBox trace, completing three
unsigned read pilots; updates and other extraction forms remain open.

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

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: `results/v-bitfield-source-closures-repeat`, [results/v-bitfield-source-closures-2d3e88d-20261007.tar.gz (record)](../../archive/history/data/v-bitfield-source-closures-2d3e88d-20261007.tar.gz.md), [results/v-bitfield-canonical-admission-2d3e88d-20261007.tar.gz (record)](../../archive/history/data/v-bitfield-canonical-admission-2d3e88d-20261007.tar.gz.md).

[Full technical record and rounds](../../archive/history/2026-10-10-v-verifier-rounds.md#type-closure-bitfields).
