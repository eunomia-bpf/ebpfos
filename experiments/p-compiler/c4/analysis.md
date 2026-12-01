C4 is complete for the x86 INTEGER and MEMORY C value ABI. The production
compiler uses the modified upstream LLVM 18.1.3 BPF target. Six native register
arguments, stack arguments, by-value records, two occupied result registers and
caller-owned hidden result buffers retain the original x86 layout. The x86 JIT
uses that layout directly; entry links bind independently verified globals at
native symbols. There is no executable argument adapter, dispatcher or added
call-path check. The native BTF encoder is upstream dwarves v1.31 with the
shared native-ABI, linkage-name and static-storage patches.

Pointer record arguments retain their nonnull, span, address-space and access
contracts. Global pointer results in registers and large buffers require
checked permanent native read-only storage at every return, including results
initialized by constant copies. A native kfunc or field-typed callx prototype
gives pointer result fields nullable untrusted types, with no acquired
ownership, write authority or stable lifetime. Their fault-handled reads use
option A; indirect calls also use C. They cannot satisfy a stronger permanent
read-only global-result contract. The final [per-function CSV](native-record-functions.csv)
records seven admitted A programs and seven A+C programs; five nullable,
read-only-write and lifetime-escape controls reject for the intended reasons.

The final native-result KVM run executes 7,168 comparisons with zero errors;
the existing integer aggregate regression executes another 4,096 on the same
image. Earlier large-buffer KVM execution passes 6,144 comparisons through six
independent globals and six original-symbol entry links, including three
pointer fields and hidden results; twelve invalid contracts reject. There are
zero static caller-context member fallbacks in that fixture. Record-argument
execution also retains independent global contracts. Other completed C4 runs
cover source argument twelve, register/stack count pairs, caller stack spills,
packed results and native entry restoration. The [workstream CSV](../results.csv)
retains every phase and failure, including the repaired missing x86 SIB byte
for immediate outgoing-stack stores. Final `make test` passes 1,607 host tests
and 346 compiler tests, with ten skipped and 201 unsupported cases, in 684.83
and 135.67 seconds respectively.

The final code is kernel `7eecebfa4ee9dbcae3d6605f2f102233f41f417b`, parent
`aefc484e01e3e346006929d4a6e1bcf97c361674`. [Configuration](native-record-config.json)
records the actual image: the preserved d3ac1da5 source plus the listed P
patches, excluding concurrent WK changes; it is not claimed to be an execution
of every later merged kernel edit. [Integer regression configuration](native-record-regression-config.json)
and the earlier phase configurations retain their compiler and image identities.
Reusable inputs remain under `/workspaces/ebpfos-p-inputs/c4/`; raw output under
`results/p-c4/` may be retired after this analysis and extracts are pushed.
These are focused ABI executions, not a Linux-source whole-image admission
gain or whole-image count of static verification. WK owns the milestone census.
SSE values, ambiguous pointer overlays and other unsupported contracts remain
whole native functions; C5 requires the refreshed failure ranking before the
next generic class is selected.
