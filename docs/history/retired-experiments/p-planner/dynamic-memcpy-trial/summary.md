# Runtime-length memcpy lowering trial

The fixed round-16 139-candidate loop has three first codegen stops labeled
`builtin_memcpy`: the two debugfs string file tables and `brd`. Their saved
bound LLVM IR contains four runtime-length `llvm.memcpy` calls in total.
An optional LLVM pass expanded each non-volatile runtime-length call into
an ordinary byte-copy loop. `opt -verify` accepted all three transformed
modules with LLVM 18.1.3, and the original `memcpy` backend error disappeared.

The BPF backend still emitted **0/3 new ELFs**. [trial.tsv](trial.tsv)
records the next diagnostics: both debugfs closures hit x86 BUG/WARN asm,
one also has an x86 register constraint; `brd` hits runtime `memset` and
BUG/WARN asm. These are overlapping generic frontiers. The copy-loop pass
was removed after the trial because whole-tree pass coverage did not rise.
No guest verifier or differential execution was attempted, since no new
object was produced. Raw transformed IR and logs are under
`results/p-kop-20261002/dynamic-memcpy-trial/`.

The 26 first `bpf_call_abi` stops remain a separate boundary problem:
the prior generic inlining trial identified 21 six-argument directory
actors and one trace callback that are indirect, with four direct-call
cases exposing other backend failures. A typed callback/handle contract is
needed before treating those calls as executable eBPF. This trial adds no
handle service or ABI rule. Arena compat isolation is not verification.

The fixed 139-candidate baseline remains **35 codegen, 0 verifier,
0 takeover** from round 16; it was not rerun. Next is to classify the
BUG/WARN assembly by recoverable versus terminal semantics before proposing
a KOperation, and to define the shared VFS actor handle interface.
