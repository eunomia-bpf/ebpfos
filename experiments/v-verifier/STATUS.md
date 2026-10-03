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

## Indexed per-CPU null edge and pointer-type rejections

The machine-import pass turns an indexed per-CPU address into helper 153 and
adds a null branch before using the pointer. That compiler-generated branch
returned immediately even when a source `preempt_disable()` had executed.
For `set_next_task_idle`, the stock verifier reported `BPF_EXIT instruction in
main prog cannot be used inside bpf_preempt_disable-ed region` on that edge.
The generic rule now computes the matched preemption depth through the source
control-flow graph. If every path to the generated branch has the same known
depth, the null edge calls `bpf_preempt_enable()` that many times before
returning. Ambiguous depths retain the old output; valid helper results still
follow the source path. The one-function KVM trial is in
`results/v-preempt-null-one-20261003/`.

A full 999-function rerun with the same pinned compiler, image, IR, and M2
retry is in `results/v-preempt-balance-999-20261003/`. It compiled **260**
and admitted **101**, unchanged from the native-reference baseline. The
pointer-type first failures moved **35 to 34**; invalid-access first failures
moved **30 to 31**. `set_next_task_idle` alone changed class: after the
balanced null edge, verification reaches a scalar dereference of a pointer
loaded from per-CPU compatibility storage. No other per-function compiler or
verifier outcome changed. The measured gain in admitted functions is **0**;
the previously measured four composed BusyBox functions are unchanged.

The remaining invalid-access cases include pointers loaded from copied data
maps that become verifier scalars, and null synthetic entry arguments whose
native typed roots are unavailable. A generic fix needs a value-preserving,
typed component binding for those edges. Reading arbitrary scalar addresses
through a probe helper or casting them to a BTF type would conceal the missing
pointer proof and is not an accepted verifier fix.

## Invalid-access follow-up

The current merged 999-function run has **31** invalid-access first failures:
27 scalar dereferences and four bounded-map offset failures, extracted from
raw guest logs by `audit.py` into
`results/v-preempt-balance-999-20261003/audit/`. For example,
`recalc_sigpending_tsk` loads `t->signal` from a 4096-byte compatibility map
at offset 1488; the verifier correctly treats the loaded bits as a scalar and
rejects the following dereference at offset 80. The source pointer graph has
an external call escape and a 1552-byte root, so its current finite stack
mirror cannot supply that native pointer identity. `lookup_constant` has an
unbounded string traversal and an unbound string argument; it also fails after
a typed fentry trial (`results/v-lookup-fentry-one-20261003/`).

`mod_node_page_state` first accesses a real field at offset 4160, beyond the
4096-byte diagnostic map. An experiment with an 8192-byte map
(`results/v-pgdat-root8192-one-20261003/`) cleared that bounds error but
then failed because a loaded per-CPU pointer was scalar; it admitted **0/1**.
`get_task_pid` with a typed fentry argument cleared its initial scalar access
but then failed on a native `struct pid` refcount write that the verifier
correctly permits only as a read
(`results/v-taskpid-fentry-one-20261003/`, **0/1**). No verifier budget or
semantic rule was changed. The measured movement from these invalid-access
trials is **0 compiled and 0 admitted**; no invalid-access compiler rule is
landed. A live typed pointer binding and a corresponding policy-free write
operation would need to be established before these source operations could
run as composed components.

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
