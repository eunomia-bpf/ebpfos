# Core assembly hubs

All three remain uncompiled. Blocking counts overlap; they are WK's current
ranking, not admission gains. MC decodes the kernel's exception records and
register constraints; no function-name rule is used.

| Generic rule required | Functions newly admitted | Differential test |
| --- | --- | --- |
| `MOV64rm` with Linux exception type 20: preserve word-load zero padding and recovery register state (`sized_strscpy`, 8,699 closures blocked) | 0; fault result/context contract still missing | Not executed: lowering unavailable |
| `MOV8/16/32/64rm` with exception type 3: bind the register result and recovery successor (`copy_from_kernel_nofault`, 8,681 blocked); also has a GS load | 0; fault result/context contract still missing | Not executed: lowering unavailable |
| GS `MOV32rm` with typed CPU storage (`_prb_read_valid`, 8,677 blocked) | 0; U owns GS semantics | U's differential tests |

WK now diagnoses these requirements before BPF code generation instead of
sending x86 constraints to LLVM 18's backend (which crashed on the byte
`callbr`). This diagnostic lifts no function. **62 host MC controls and 37 WK
report controls pass**. Normal WK pipeline replay on all three real bodies
preserves their unavailable effects. Raw instructions, prior backend failures,
current MC diagnostics and compiler sources:
`results/p-core-hubs-20261009.tar.gz`. No execution or admission gain is claimed.
