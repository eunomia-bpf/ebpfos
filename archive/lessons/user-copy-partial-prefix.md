# A user-copy helper lost the native partial prefix and byte count

A stock helper can have different failure semantics from the Linux operation with a similar name. Equal Boolean errors do not preserve a partial result or uncopied-byte count.

## What happened

On 2026-10-10 [910a0618](https://github.com/eunomia-bpf/ebpfos/commit/910a0618) ran eight-byte copies across readable/PROT_NONE page boundaries in four-vCPU repository-test KVM. With one through seven readable bytes, native `copy_from_user` retained the prefix, zeroed the tail and returned the uncopied count. The compiled helper returned EFAULT and cleared all eight bytes: seven expected differences among 48 completed cases, even after native error normalization. Evidence: [the report](../../experiments/proto/archive/native-abi/syscall-user-memory/analysis.md), `results/px3-syscall-user-memory-20261010-03/`, complete verifier logs and output rows. These are helper/native controls, with zero original copy-closure or image-function admission credit.

## Root cause

The helper calls native copy_from_user but then clears the whole destination on any nonzero result and exposes an errno, rather than the native uncopied-byte count.

## Options and trade-offs

Using the helper is compact and stock-admissible where the source truly observes neither lost prefix nor count. Substituting it generally changes Linux behavior. Compiling the real copy/fault-recovery closure preserves arbitrary short-copy semantics with more compiler and assembly work; runtime fallback does not establish P3’s static goal. P4 requires exact partial writes and returns, while P6 cost remains unmeasured for that closure. No verifier weakening or new helper policy follows.

## Decision and rule location

[The user-copy idiom](../history/idioms/user-copies.md) and [design P4](../../docs/design.md) own partial-copy semantics. The prototype adds evidence rather than a product entry or blanket substitution.

## Notice it early

Test every readable prefix length and capture destination bytes plus native uncopied count before converting errors. A shared EFAULT result is insufficient.

## Related lessons

[fault semantics](fault-semantics.md), [exception table types](exception-table-types.md), [user memory residency and sleeping](user-memory-residency-and-sleeping.md).

The separate [bounded string lesson](user-string-termination-and-tail.md)
records [7e279586's October 10 entry control](https://github.com/eunomia-bpf/ebpfos/commit/7e279586c84e9f78c5a31e56bf312e434e86d349): failed string helpers repeat the lost-prefix issue, while successful tails and final-slot NUL ambiguity need their own byte/return contract. Whole-buffer equality on successful cases does not repair the failed-prefix mismatch. [153-case analysis and adjacent CSV](../../experiments/proto/archive/native-abi/syscall-user-strings/analysis.md).


The October19 [wire-service follow-up](../../experiments/rt-live/groups-bulk-20261019-01-analysis.md)
checks writable prefixes of1/2/3/31/32/33/1021/1022/1023 bytes, including faults
inside a32-bit GID. It compares the entire writable-prefix hash against separate
native Linux, rather than matching only EFAULT and complete IDs. The batch-copy
version uses scalar stores on unaligned destinations; its aligned short-copy
retry and a separate adaptive paired version pass these bounded checks in
all final windows. This extends fault evidence for the immutable getgroups
case; it does not establish arbitrary mapping-race or mutable-state equivalence.
