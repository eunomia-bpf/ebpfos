# SMAP can reject an access before exception-table lookup

The [untrusted BTF fault prototype](../../experiments/proto/untrusted-btf-faults/README.md)
first included NULL alongside native kernel guard-page addresses. In real
KVM, its native `EX_TYPE_UACCESS` MOV oopsed at `native_load+0xf` on address
zero. The two compiled programs had admitted, but their NULL input was never
reached. Raw failure: `results/px3-untrusted-btf-faults-20261010-01/`.

The x86 `do_user_addr_fault` path checks SMAP for supervisor access to the
user address range with AC clear and calls `page_fault_oops` directly. This
path precedes ordinary `kernelmode_fixup_or_oops` exception-table lookup.
An exception record alone therefore does not promise recovery for every
numeric address; the instruction's address class and entry flags matter.
The module's MOV had AC clear, as shown by its saved EFLAGS.

The final kernel-range control confirmed a genuinely unmapped `vmalloc`
guard and seven crossing reads. Native type-3 recovery retained the
initialized value with fault flag 1, while compiled untrusted BTF reads
returned zero. All 1,280 compiled calls completed in run 02. This does not
measure compiled NULL behavior or justify enabling user access around
arbitrary loads.

For P4 in [design.md](../design.md), preserve the source access protocol,
address classification and exception continuation together. Use Linux's
matching user/kernel access primitive when that is the source operation.
Extending one successful kernel-address fixup to NULL would change its
contract. No product verifier, JIT or KOperation was changed here.
