# CR0/CR4 writes — 2026-10-12

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Full-width CR0/CR4 `MOV64cr`; preserve registers/flags and #GP dependencies | WK pending. Newly compiled: `native_write_cr0` (14 instructions), `native_write_cr4` (22) | Separate native/L1 KVM: 1,024 unchanged-word writes, 512 prefixed, zero differences/invariant failures; 118 verifier instructions, 303 JIT bytes |

All 120 eligible file bodies attempted together: 46 lifted / 47 aliases / 27 unavailable, five caller variants; no file-body gain. Only three affected originals used paired, identical-input WK recipes. Nine operand/descriptor and six trap controls pass; cold live-source family executable/event bytes equal the loaded frozen object.

Linux pinning/retry stays compiled. Both originals retain `asm_exc_general_protection` and `exc_general_protection`. `x86_64_start_kernel` still stops at CR3. Illegal words, #GP delivery and compiled exception-entry closure remain open. Original admission awaits WK.

Raw: `results/p-control-writes-20261012/` (compressed after publication); [key CSV](control-writes-20261012.csv). Linux 7.1.8 build #20 supplies the differential; fixture-free #21 loads freshly bound family code (303 JIT bytes, zero executed cases). Published substrate: `f6a84c955`; hashes/removal checks: `final-context.json`. Matching-configuration #21 is retained at `.build/p-control-writes/image`; WK's pending `e538a77cc` refresh is preserved. No second full run.

Failed preparation and corrected outcomes remain in raw logs: mixed headers, the wrong prefix expectation ([Intel specification](https://cdrdv2-public.intel.com/868141/253667-089-sdm-vol-2b.pdf)), interrupted build, stale tools and missing libbpf includes. Published reader fix `a57ae64b2` handles CR4's two records.

Coordinator: six U/V/SC controllers still have raw `Popen` plus idle guest loops (`guest-source-audit.json`; [prior audit](trap-record-transport-20261012.md)). P guests have 300-second limits, parent ownership and power-off/cleanup; none remain running. Canonical assets were read in place.
