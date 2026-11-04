# Admitted-provider binding after the native cut (2026-10-04)

The first cut round admitted 140/1,031 BusyBox-executed functions. Its
binding table has 370 native-import edges to those admitted providers across
293 roots, plus ten missing-BTF fallback edges to admitted providers across
ten roots. The generic second pass reads that round's coverage and copies an
admitted callee's definition into its caller unit. The stock verifier checks
the combined BPF program again. Callees without an admitted provider keep
the native import or the missing-BTF compiled fallback. The whole-closure
mode remains available.

This is static provider composition in the emitted BPF object. It does not
call between independently loaded component programs. `bindings.tsv` records
the provider and native decisions; `native_calls` records emitted native
dispatch sites. Runtime `D_L` still requires composed BusyBox execution and
reading the native-call counter map.

The exact-image four-root probe used `chacha_block_generic`,
`delayed_put_pid`, `__update_load_avg_cfs_rq` and `vfs_read`. All four made
BPF objects. `chacha_block_generic` moved from verifier failure to admission
when its admitted `chacha_permute` provider was copied; its native callsite
count fell from one to zero. The other three still failed after binding.
Raw probe: `results/u-closure-20261004/provider-probe/` (guest exit 0 and
begin/end markers).

Provider expansion can also make a caller fail codegen or verification. The
selector records both raw variants and chooses a provider object only after
that object passes the stock verifier. Otherwise it retains a previously
admitted native-cut object. This is an observed need: `__common_interrupt`
compiled before provider binding and failed codegen after one provider was
copied. The selector's `bindings.tsv` names the chosen object per root.

The full 1,031-function second pass used the same pinned image, IR, feature
vector, lowering table and source as the first cut. All nine four-vCPU KVM
batch guests exited successfully with matching begin/end markers. The raw
provider variant compiled 832 BPF objects and admitted 160 on the stock
verifier. It made 435 `compiled_export` bindings across 302 roots and left
3,125 static native dispatch sites in its compiled objects. The 23-object
codegen regression against the first cut is why the per-root selection is
needed.

Selecting the better verified object per root from the first cut and provider
round gives **866 compiled / 160 admitted**. This is **+11 compiled / +20
admitted** against the first cut's 855/140, or +601/+59 against the matching
full M2 standard result of 265/101. The selected compiled objects contain
3,414 static native dispatch sites; admitted objects contain 341. For the
previously admitted 140 roots, these sites fell from 266 to 240. The twenty
new admissions account for 101 sites. These are static callsite counts,
not observed workload calls or a measured `D_L`.

Raw first cut: `results/u-closure-20261004/canonical-cut/`.
Raw provider pass: `results/u-closure-20261004/canonical-provider/`.
Selected coverage and per-root bindings:
`results/u-closure-20261004/selected/`. The new twenty admissions have 37
first-cut import edges into 32 other roots, so another dependency round may
move the count.

The third pass reevaluated the 33 roots whose bindings could change after
the twenty new admissions. The same pinned image loaded the 31 new BPF
objects in one four-vCPU KVM batch. Ten passed the stock verifier; the
per-root selector retained earlier passing objects where needed. Merging
these results into all 1,031 roots gives **867 compiled / 166 admitted**:
**+1/+6** against the prior selected result, or **+602/+65** against the
matching full M2 standard result (265/101). Newly admitted providers are
`copy_files`, `copy_fs`, `crng_fast_key_erasure`, `d_alloc`,
`d_alloc_parallel` and `prepend`. Raw guest and cases:
`results/u-closure-20261004/canonical-provider-round3/`; merged coverage,
binding decisions and object paths:
`results/u-closure-20261004/selected-round3/`. These selected objects have
3,548 static native sites in compiled objects and 403 in admitted objects.
The six new providers have candidate bindings in six roots for a fourth
round. Runtime `D_L` remains unmeasured.

The fourth pass reevaluated those six roots in one four-vCPU KVM batch:
four BPF objects and one stock-verifier admission. The new admitted
provider was `__lookup_slow`. The selected cohort became **867 compiled /
167 admitted**, a **0/+1** change from round three. Its 867 compiled objects
had 3,579 static native dispatch sites, and the 167 admitted objects had
425. Raw: `results/u-closure-20261004/canonical-provider-round4/` and
`selected-round4/`.

The fifth pass reevaluated the only newly affected root, `lookup_slow`, in
one four-vCPU KVM batch. Its BPF object failed the stock verifier, so the
selected result stayed **867/167**. No further provider edge was activated;
the generated `round6-functions.txt` is empty. Raw:
`results/u-closure-20261004/canonical-provider-round5/` and
`selected-round5/`. The final selected compiled objects have 3,600 static
native dispatch sites, including a different unadmitted `lookup_slow`
variant; admitted objects retain 425. Against the exact-image M2 standard
result of 265/101, the fixed-point cut gains **602 compiled and 66 stock
verifier admissions**. Each selected row gives the source object and static
native sites. These are verifier load results, not BusyBox execution or a
measured runtime `D_L`.

The selector can now take prior split binding tables and write the next
function frontier from newly admitted providers. The safe missing-BTF
fallback remains compiled in its caller. This includes LTO-suffixed static
symbols whose unsuffixed BTF name could identify a different native
address; name stripping would not establish a valid native binding.
