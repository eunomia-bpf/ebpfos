# Core assembly hubs

All three remain uncompiled. Blocking counts overlap; they are WK's current
ranking, not admission gains. MC decodes the kernel's exception records and
register constraints; no function-name rule is used.

| Generic rule required | Functions newly admitted | Differential test |
| --- | --- | --- |
| Valued `asm goto`: return source registers and successor separately; register `SETcc` preserves other bytes and flags | 0; prerequisite for type-3 recovery. Matched image replay changes zero sites/functions; all three hubs still fail | 64 host controls; 1,024 separate native/eBPF KVM pairs, zero differences; canonical stock admission. `results/p-valued-goto-20261009.tar.gz`, `results/p-valued-goto-kvm-setcc-20261009.tar.gz` |
| `MOV64rm` with Linux exception type 20: preserve word-load zero padding and recovery register state (`sized_strscpy`, 8,699 closures blocked) | 0; fault result/context contract still missing | Not executed: lowering unavailable |
| `MOV8/16/32/64rm` with exception type 3: bind the register result and recovery successor (`copy_from_kernel_nofault`, 8,681 blocked); also has a GS load | 0; fault result/context contract still missing | Not executed: lowering unavailable |
| GS `MOV32rm` with typed CPU storage (`_prb_read_valid`, 8,677 blocked) | 0; U owns GS semantics | U's differential tests |

WK now diagnoses these requirements before BPF code generation instead of
sending x86 constraints to LLVM 18's backend (which crashed on the byte
`callbr`). This diagnostic lifts no function. **62 host MC controls and 37 WK
report controls pass**. Normal WK pipeline replay on all three real bodies
preserves their unavailable effects. Raw instructions, prior backend failures,
current MC diagnostics and compiler sources:
`results/p-core-hubs-20261009.tar.gz`. That diagnostic step lifts no hub.

The 120-row file batch remains 29 lifted, 47 C-body alias obligations and
44 unavailable. The valued-branch test uses explicit `SETC` register output:
the initial native Clang flag-output variant did not materialize outputs on
taken edges; its mismatch is retained. Fault recovery has not been executed.
