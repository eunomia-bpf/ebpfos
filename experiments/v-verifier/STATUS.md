# Canonical verifier-rejection audit, 2026-10-03

Input: the 993-function matching-image selection in
`results/m2-root-layout-20261003/merged/coverage.tsv` and the raw guest logs
named by each coverage row. `audit.py` extracts the named first missing BTF
symbol or the terminal stock-verifier diagnostic for each of the three
assigned rejection classes. Raw per-function rows and grouped counts are in
`results/v-verifier-canonical-20261003/`.
The guest reports Linux 7.1.8; the matching image SHA-256 is
`1ace4c65b32ad5b0f781524ec9af8dea70dc4d1945145c9669e1d0a3b28b172e`.
The compiler reports Ubuntu Clang/LLVM 18.1.3.

The 74 `unresolved_external_btf` rows have **68 first failures at `__SCT__`
static-call trampolines**, including three packed ABI names. The other six
first fail on `phys_base` (one), `hrtimer_dummy_timeout` (two),
`page_cache_pipe_buf_confirm`, `no_open`, and `noop_llseek`. The existing
dead-entry-pruning retry is included in the merged count. The trampoline
calls are live direct-call relocations in BPF output, so dropping them or
binding them permanently to their initial target would change native static
call behavior. U's section-convention pass owns the generic static-call-key
lowering. The six other imports need value-preserving bindings; the first
failure does not reveal later imports in a closure.

The 35 rows classified `verifier_pointer_type` do not share one terminal
diagnostic: six report unbounded map-pointer arithmetic, six report an
infinite loop, nine report writes to read-only pointers, two report an
untyped atomic-effect argument, and the rest cover pointer operations,
per-CPU argument types, stack reads and a sleepable effect under disabled
preemption. The 31 `verifier_invalid_access` rows have 28 scalar
dereferences and three out-of-range map accesses. These are terminal raw
diagnostics, not assumptions from nearby register state.

No compiler rule or verifier-admission change is claimed by this audit.
The existing 254 BPF / 97 verifier admissions / four composed KVM functions
remain the measured baseline. Arena compat isolation is not verification;
synthetic-entry admission is not live component execution.
