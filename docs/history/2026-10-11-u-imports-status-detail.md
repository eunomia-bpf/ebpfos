# U effect-compiler rules: status detail before condensation

Moved off `experiments/u-imports/STATUS.md` on 2026-10-11 so that page
keeps the current result, rule table, open problems and links. Relative
links below (`*.md`, `*.csv`) resolve inside `experiments/u-imports/`.

## Round detail

`tk_xtime_add` now admits and is closure-complete; the existing 256/256 source
differential satisfies acceptance for that body. SHA compilation is restored
(2,800 instructions), but its named body is unmeasured after the entry limit.
All eight tracked bodies compile; packet callers remain blocked by bindings.
The newer completed run retains twelve original U admissions/closures and both
per-CPU offset rejections. V's two tracked named bodies now admit;
`calculate_node_totalpages` still has a later callee loop rejection.

Later WK timing comparison `103220Z` deliberately replays the prior loop plugin:
+5 admissions overall, -1 closure (`tk_xtime_add` rejects infinite loop).
The [artifact check/CSV](subtraction-loops-20261010.md) confirms the replacement
lacks the subtraction pass; the admitted-run artifact and current source retain
it. Completed frozen-input replay `155611Z` reproduces the same old-plugin
loss at instruction 35 (six admission gains, one loss; 25.34 minutes).
Saved plugin hashes match the previously checked artifacts; completed current-source
`162136Z` restores the admitted-run plugin and has no admission/closure losses.
This replay loss does not require changing the current rule. No independent
batch, compiler change or new U KVM run was launched.

## Scope and extracts (verbatim before condensation)

Original loop/store repairs remain committed; the [current 14-name checkpoint/CSV](wk-regression-checkpoint-20261010.md) finds twelve still admitted in completed WK and two offset-bound rejections (`init_cea_offsets`, `nr_processes`). Completed WK `073245Z` retains the twelve admissions/closures and both offset rejections. Previous [53 losses](wk-001808-losses.csv) remain historical; current WK restores the copy store and `map_lsapic_id`. Its three new admission losses: `btf_resolve_size` / `calculate_node_totalpages` unmeasured after entry limits, and `inat_get_avx_attribute` rejected for immutable-table map bounds (V). SHA's new stack compilation loss is repaired in the scoped source control. CPU memory remains unresolved; arrays alter addresses. Copy ABI repair must precede memcpy expansion.

Saved IR for both remaining U regressions already emits all eight offset-table loads at constant slots, then uses the scalar CPU-area delta with a per-CPU template address. [Address extract](wk-percpu-regression-addresses-20261010.csv): the unresolved obligation is original-area pointer provenance; it depends on the held memory-model decision. No new compiler rule or admission is claimed.

Packet integration: WK trial `033216` retained old packet SHA `c9720afb`; it does not test the repair. Scoped replay with `035509`’s recipe and rebuilt SHA `32997c40` emits both (384/80-byte stack). [Two-row diagnostic extract](packet-wk-integration-20261010.csv); commands/identities/logs: `results/u-packet-wk-integration-20261010.tar.gz`, retained `summary.json`. Completed WK independently confirms **221/1,061 emitted instructions**; unresolved `__trace_define_field` / `arch_irq_stat_cpu` prevent named-body verification. Subtraction/SHA rules postdate that frozen round; completed `073245Z` admits subtraction and restores SHA compilation, with SHA named-body admission unmeasured after the entry limit.

Parser omitted !read_ok; fix: 49 host tests, no admission change. CSV retains empty/recovered messages. Of 106 opcode failures, 104 RETURNADDR (`opcode: 22`) lack descriptors; two also fail ABI. WK needs its own fresh current-pin image; U's rejected diagnostic #34 must not be used. Frozen passes/BTF emit `stop_one_cpu`, `__kmalloc_cache_noprof`, `__kmalloc_cache_node_noprof`. No representation/native substitute/full run.

[Control extract](control-results-20261010.csv), [priority extract](current-task-priority-20261010.csv), each <18 KB: canonical -524 test-run failure/later five valid-task outputs retained. Raw archives/control recipes, initial BTF/serial failures and incomplete init_rt_rq execution remain in [full history](../../docs/history/2026-10-10-u-imports-rounds.md#completed-loss-scope-report-before-condensation). Those prior raw summaries remain retained. The rejected typed-store build is removed after its evidence is pushed.

[Cleanup audit](../../results/docs-cleanup-u-completed-loss-scope-report-20261010.tar.gz); [CSV](cleanup-u-completed-loss-scope-report.csv).
