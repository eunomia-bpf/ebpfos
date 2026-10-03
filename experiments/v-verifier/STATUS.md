# Verifier rejection lane, 2026-10-03

## Native function references on the current 999-function cohort

The current matching-image cohort is
`experiments/m2-busybox-set/canonical-executed.tsv` (999 functions). Its frozen
IR SHA-256 is `6711fdb806cada815cbcc36441cfd07128a445c75a3a8328a47993f7d574b726`;
the guest image SHA-256 is
`65dcb7cd92d23fc92fd259ba1cb888f390c5dded187fde2adc1e973afc388d80`.
The compiler and driver are pinned to `c713839afe03e70862c33df6f2a7b6d8cb1daf1e`,
with Ubuntu Clang/LLVM 18.1.3 and Linux 7.1.8's stock verifier in real
four-vCPU KVM batches. M2's frozen bound pairs, KOperation IDs, and lowering
table were reused.

The splitter previously emitted an address-referenced source function as a
declaration without its prototype debug type. For a native function with a
matching FUNC BTF entry, the BPF relocation then had no usable typed symbol.
The generic rule retains the source prototype as a `.ksyms` declaration for
functions reached by an instruction address operand but not copied into the
BPF call closure. It also emits referenced globals and closure bodies in
source order, so cloning order does not depend on `DenseSet` layout. No
verifier code or limit changed.

Paired full-set KVM runs, with the same splitter and compiler snapshots except
for an experiment-only on/off switch for the native reference rule, gave:

| Run | Ordinary BPF / admitted | With M2 dead-entry retry | Missing-BTF residue |
| --- | ---: | ---: | ---: |
| Rule off | 259 / 94 | 259 / 100 | 76 |
| Rule on | 260 / 95 | **260 / 101** | **75** |

Raw output is in `results/v-native-ref-control999-20261003/` and
`results/v-native-ref-candidate999-20261003/`, including `btf-retry/`,
`btf-merged/coverage.tsv`, and guest logs. `__hrtimer_setup` is the one new
admission: libbpf resolves `hrtimer_dummy_timeout` to matching-image FUNC BTF
ID 36401 and the stock verifier admits the BPF program. The source-order
change caused LLVM 18.1.3's BPF debug emitter to crash on `down_read_trylock`
in the rule-off control; with the rule on it compiles but fails pointer-type
verification. The published M2 baseline was 260 / 100, so the landed rule's
measured movement is **+0 compiled, +1 admitted** versus that baseline.
The 75 remaining missing-BTF failures include live static-call symbols that
need update-preserving binding; I owns indirect calls. Verifier admission is
not live composed execution, and arena compat isolation is not verification.

## Historical 993-function audit

Input: the older 993-function selection in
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
