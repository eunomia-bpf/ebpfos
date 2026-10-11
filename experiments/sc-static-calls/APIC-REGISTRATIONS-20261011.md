# APIC driver registration effects

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Recover linker-collected object-pointer tables from exact ELF boundaries and LLVM initializers; retain guarded cursor producers | Pending WK containing full run; APIC dispatch remains incomplete | Compiler boundaries and paired source checks; KVM/native pending |

Eleven affected canonical bodies are checked in place. Four probe/installer
loads regain `apic_physflat` as a source producer. This image has one APIC
section entry and separately installs `apic_noop`; read/write retain their
same two targets each, all BTF-compatible. No native bytes are imported.
Mutable/escaped tables, unknown indexes and unread bodies remain uncertain.
The source query is partial; its binding sets stay open. Completed WK still
reports unknown memory writes and unassociated updates; NULL boot-state
semantics also remain to be represented before APIC dispatch can be emitted.

P handoff: `native_apic_mem_read` uses a 32-bit memory-mapped read;
`native_apic_mem_write` selects MOV32/XCHG32 writes. No MSR driver is
registered in this image. Their KOperations remain P's compiler work.

[Key CSV](apic-registrations-20261011.csv). Raw frozen compiler inputs,
paired queries, repaired missing-body attempt and controls:
`results/sc-apic-registrations-20261011.tar.gz`. WK fingerprints the actual
source ELF for binding preparation; a changed-ELF cache control passes.
