# Protected direct CALL recovery

| Rule | Functions newly admitted | Differential test |
|---|---:|---|
| Keep type-3 CALL recovery and real compiled callee; project unobserved register results and prove shared RSP identity | 0 originals measured; WK pending | 1,024 native/eBPF pairs, zero differences; 17 load-only controls and 8 host controls pass |

Raw: `results/p-protected-call-20261012/` (retained as `results/p-protected-call-20261012.tar.gz`); [key CSV](protected-call-20261012.csv). Native Linux 7.1.8 #10 runs separately from private L1 Linux 7.1.8 #11. Compiler/image/config hashes, commands, failed attempts and summary recovery are retained. Canonical IR/BTF/images were read in place.

The annotation preserves stock CALL discovery, argument/stack checking and relocation. Stock MAY_GOTO checks both outcomes; ordinary jumps preserve shared recovery blocks. Native emission attaches exact Linux type 3 to the real CALL. Cycles reject using stock SCC data because the annotation emits no timed-loop escape. Budgets and abstract verifier analyses are unchanged. Private-stack, tail-call-reachable and call-thunk modes remain refused.

The family driver admits at 73 processed instructions / 265 JIT bytes with two real compiled callees. Load-only controls reject skipped pointer initialization, skipped IRQ cleanup, bypassed annotations, malformed recovery and cyclic annotations; ordinary timed MAY loops still admit. Actual native CALL faults remain untested. The runner's final summary initially missed the new family key; the corrected summary rechecks retained pairs without another guest.

The scoped original `_copy_from_user` and its 41-instruction `rep_movs_alternative` now reach BPF code generation through WK's normal optimizer stages, with one protected CALL rebound and no unresolved assembly call. The original fixup/count CFG and configured non-FSRM/non-ERMS alternative remain. Its checked user-address consumer is still open: primitive `MEM_USER` is not a storable `PTR_TO_BTF_ID` record field, and `__ign` skips checks. No user-pointer dereference or prefix-losing helper substitution is admitted. WK alone measures original admission and closure gain; no separate whole-image batch ran.
