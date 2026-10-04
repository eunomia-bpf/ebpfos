# Dead RIP-relative LEA (2026-10-04)

After U's native-callee cut, the first unmapped x86 form in `fpu_clone` and
`fpu_flush_thread` is `LEA64r` (`lea 0(%rip), $0`). In the matching linked IR,
both results have only debug users. P now parses the template through LLVM's
X86 MC parser and removes the call only when the opcode and RIP-relative
addressing match and every result use is droppable. A live result, volatile
asm, other displacement, or unsupported constraint remains inline asm.

The native fixture forces the original RIP-relative instruction to execute,
and an object disassembly check confirms it. Its surrounding observable result
matched the lifted native function on 100,000 seeded inputs;
the lifted fixture emitted BPF ELF. The full scalar MC and MUL64 regression
suites passed. A real `fpu_clone` extraction with debug users changed by one
call and retained no RIP-relative LEA. Raw tests:
`results/p-asm-lifter-20261004/dead-lea/`.

The MC probe newly accepts only form 288 (`LEA64r`, eight whole-image sites).
With the previous P forms held fixed, matching-image cut preflight falls
**92→90** blocked selected roots; `fpu_clone` and `fpu_flush_thread` clear.
`fpu__clear_user_states` also has the LEA but remains blocked by other forms.
In the full cut pipeline, both cleared roots reach an independent broken PHI
in `root.bc` before U's machine pass and before P; their compiler outcome
remains a failure. The raw `work/1355/u_machine.log` and
`work/1364/u_machine.log` show the exact verifier-of-IR diagnostic.
U's runtime-patched dentry shift and Q's refill/entropy effects remain the
named hub dependencies. The preflight gain is a compiler candidate, not a
verifier admission.

The remaining non-section cut residue counts reachable sites and nonexclusive
selected roots. Full raw table:
`results/p-asm-lifter-20261004/dead-lea/unlifted-opcodes.tsv`.

| Unlifted opcode | Sites | Affected BusyBox roots |
| --- | ---: | ---: |
| `STI` | 59 | 43 |
| `CLI` | 51 | 44 |
| `PUSHF64` | 44 | 38 |
| `POP64r` | 44 | 38 |
| `CALL64pcrel32` | 9 | 3 |
| `MOV32rs` | 4 | 2 |

The complete matching-image cut rerun produced **861/1,031 BPF objects and
140 stock-verifier admissions** in nine real KVM guest batches, versus
855/1,031 and 140 in U's earlier cut baseline. The six added objects are
`__sysvec_call_function_single`, `__sysvec_apic_timer_interrupt`,
`update_process_times`, `hrtimer_run_queues`, `do_mmap`, and `d_set_mounted`;
none contains the newly lifted LEA. The LEA rule itself moves the measured
compiled/admitted counts by **+0/+0** because its two cleared preflight
roots fail at the earlier PHI error. This run includes previously landed P
forms and concurrent cut changes, so its total +6 objects are not assigned
to this LEA rule. Raw coverage, guest logs, and the driver log are under
`results/p-asm-lifter-20261004/dead-lea/canonical-cut/` and
`results/p-asm-lifter-20261004/dead-lea/canonical-cut-driver.log`.
