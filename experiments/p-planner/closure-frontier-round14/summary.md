# Round 14 residual frontier

The saved 139-candidate round has **35 BPF ELFs, 0 guest verifier passes,
and 0 takeovers**. `closure_frontier.py` classified residual IR and `llc`
diagnostics in all 104 failed closures. Groups overlap; they are observed
blockers, not predicted gains. Raw per-component and exact-form rows are in
`results/p-kop-20261001/closure-frontier-round14/`.

| Observed group | Failed closures |
| --- | ---: |
| BUG trap asm | 73 |
| x86 register constraint | 56 |
| Pointer-valued 64-bit compare-exchange | 43 |
| BPF call ABI | 26 |
| Static branch asm | 26 |
| Full barrier | 18 |
| Other machine asm | 16 |
| Per-CPU access | 13 |
| Eight-bit atomic operation | 8 |

The exact-form index shows 150 BUG-trap sites in 72 closures, 115 static
branch sites in 26, and 43 pointer compare-exchange sites in one source unit
used by 43 closures. Current-task `%gs` reads disappeared after round 13;
remaining `%gs` forms access per-CPU state. Fifteen failed closures have only
one observed group: seven call ABI, three BUG trap, two byte atomic, two full
barrier, and one BUG metadata. The earlier generic full-barrier trial made
no whole-tree codegen gain, so its lowering remains inactive.

The real 4-vCPU round-14 KVM log shows 31 first missing external BTF
symbols. The new `extern-frontier.tsv` records each component's first
symbol; `extern-symbols.tsv` ranks them. `get_pid_task` and `complete` each
stop four components, `single_open` three, and `__mmdrop` and
`__tracepoint_inode_set_ctime_to_ts` two each. The first missing symbol is
only the loader's first stop; it does not describe all unresolved imports.
Another two ELFs contain unsupported extern sections. `bad_file_open` has
no unresolved extern but sits in untyped `.text`; the generated file route
currently has no `open` method, so a typed package cannot be inferred from
that object alone. One ELF has no recognized program. No verifier or
differential result follows from this diagnostic step. Arena compat
isolation is not verification.
