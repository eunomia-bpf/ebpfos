# SMAP can reject an access before exception-table lookup

An x86 exception-table entry does not make every numeric address recoverable. A source access protocol includes the address class and machine entry flags; a fault can terminate before its usual instruction fixup is considered.

## What happened

On 2026-10-10 [56d13791](https://github.com/eunomia-bpf/ebpfos/commit/56d13791) recorded the failed and corrected controls below. The running image was dirty Linux `7.1.8-00269-gb809cfaaf37b` #63 in four-vCPU KVM; components used Clang 18.1.3/BPF v3. The [committed extract](../../../experiments/proto/archive/native-abi/untrusted-btf-faults/measurements.csv) marks run 01 as incomplete.

The [untrusted BTF fault prototype](../../../experiments/proto/archive/native-abi/untrusted-btf-faults/analysis.md)
first included NULL alongside native kernel guard-page addresses. In real
KVM, its native `EX_TYPE_UACCESS` MOV oopsed at `native_load+0xf` on address
zero. The two compiled programs had admitted, but their NULL input was never
reached. Raw failure: `results/px3-untrusted-btf-faults-20261010-01/`.

The same control mistake recurred during C6 on 2026-10-29. The native
reference's NULL access oopsed despite a record pointing to the faulting
instruction; the lookup diagnostic confirmed that record. Those failed
controls remain in `results/asmjit/runtime-04/` through `runtime-06/`.
Replacing NULL with the unmapped guard after a kernel `vmalloc` allocation
let both native and JIT code take their ordinary type-1 fixup and return
`-EFAULT` in `results/asmjit/runtime-07/`. That run completed the comparisons
and exports, but its immediate module unload was busy; it is not evidence
of clean teardown. The C6 report records the later lifecycle controls.

## Root cause

The x86 `do_user_addr_fault` path checks SMAP for supervisor access to the
user address range with AC clear and calls `page_fault_oops` directly. This
path precedes ordinary `kernelmode_fixup_or_oops` exception-table lookup.
An exception record alone therefore does not promise recovery for every
numeric address; the instruction's address class and entry flags matter.
The module's MOV had AC clear, as shown by its saved EFLAGS.

The [inspected x86 fault path](../../../kernel/arch/x86/mm/fault.c) explains the native oops. The final kernel-range control confirmed a genuinely unmapped `vmalloc`
guard and seven crossing reads. Native type-3 recovery retained the
initialized value with fault flag 1, while compiled untrusted BTF reads
returned zero. All 1,280 compiled calls completed in run 02. This does not
measure compiled NULL behavior or justify enabling user access around
arbitrary loads.

## Options and trade-offs

Restricting this diagnostic to confirmed kernel-range faults allowed comparison of the stated kernel-load contracts while retaining the failed NULL run. Treating an exception record as universal recovery would misdescribe the native source. Enabling user access around arbitrary loads would alter machine state and authority, with safety and semantic obligations absent from this fixture. Using Linux's matching user-access primitive is appropriate when it is the original source operation, but its protocol and continuation must then be compiled faithfully. These choices require address/flag analysis, keep stock acceptance unchanged and imply no performance result.

## Decision and rule location

For P4 in [design.md](../../design.md), preserve the source access protocol,
address classification and exception continuation together. Use Linux's
matching user/kernel access primitive when that is the source operation.
Extending one successful kernel-address fixup to NULL would change its
contract. The original P4 diagnostic changed no product verifier, JIT or KOperation.

## Notice it early

Record the faulting instruction, address class and saved flags before assuming that an exception-table record ran. Confirm that the reference completed before comparing compiled results, and retain admissions whose execution was never reached. Include true kernel guard/crossing addresses separately from NULL or user-range inputs; the two raw runs above demonstrate why that distinction matters.

## Related lessons

[Source fault semantics](../../../archive/lessons/fault-semantics.md), [exception-table types](../../../archive/lessons/exception-table-types.md), [signed-load dump modes](../../../archive/lessons/signed-probe-dump-modes.md), [guest failure attribution](../../../archive/lessons/interleaved-serial-records.md).
