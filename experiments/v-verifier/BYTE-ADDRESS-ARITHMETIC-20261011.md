# Numeric address differences in bounded byte arguments

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Preserve byte extents through numeric address subtraction | Pending WK; `static_call_site_swap`, `swap_ex` are candidates | 8,192 separate native/eBPF KVM pairs; zero differences across six words |

Scoped compilation with frozen WK inputs and coherent baseline/candidate
plugins sizes both arguments: 0→8 bytes in `static_call_site_swap`, 0→12
in `swap_ex`. Executable bytes match. These are compiler results, not admissions.
The existing byte ABI retains complete footprint checks; numeric uses cannot
rebuild pointers or escape to unknown calls or qualified/pointer/atomic outputs.
Host controls pass 15 positive cases and 29 exclusions, retain logical types
and instructions, reject NULL/incompatible logical types and remain idempotent.
No pointer-provenance, field-write, per-CPU or verifier rules change.

Four-vCPU KVM execution covers 2,048 forward, 1,024 reversed and 5,120 aliased
pairs. The emitted global is independently safe; the full control processes
82 verifier instructions. Compiler: Ubuntu LLVM 18.1.3, BPF v3. The eBPF guest
uses the approved L1 image; native Linux boots separately. Exact image hashes,
verdicts and key data are in the [adjacent CSV](BYTE-ADDRESS-ARITHMETIC-20261011.csv).

Raw `results/v-byte-address-arithmetic-20261011/` is compressed in
`results/v-byte-address-arithmetic-20261011.tar.gz`: selected WK rows, compiler
sources/commands, host diagnostics and guest logs. The retained initial name
lookup loaded but executed zero eBPF cases; corrected emitted-name execution
is separate. A failed LLVM AtomicStore negative uses atomic XOR in the test only.
No whole-image round/load was launched. Acceptance awaits WK's containing run;
the historical V repairs remain admitted and `is_x86_event`'s nullable use
phase remains open, per the preceding WK readback.
