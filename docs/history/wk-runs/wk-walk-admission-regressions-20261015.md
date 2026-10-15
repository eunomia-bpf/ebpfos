# Two walk-body admissions stop at a stronger callee contract

The completed BusyBox comparison `200028Z` → `221552Z` loses the own-body
admissions of `legitimize_links` and `terminate_walk`. Both remain compiled,
and neither was closure-complete before or after. The resulting scoped totals
are **704 compiled /91 own-body admitted /78 closure-complete**, a delta of
**0/−2/0**. [Every changed flag](wk-busybox-open-scope-20261014T221552Z-result/cohort-changes.csv)
and [four saved-object/log comparisons](wk-walk-admission-regressions-20261015.csv)
retain the named losses. This readback adds no compiler invocation, KVM load,
admission, original-entry execution or replacement-workload claim.

The actual four loaded ELFs are recovered by their existing P9 content hashes
and matched to the published physical-object audit. Both outer roots retain
`arg:nonnull` on a 240-byte `nameidata *`. Their generated `.bounded.step`
callees change argument zero from `arg:nonnull` to `arg:trusted`. The current
logs reject the call from a `bpf_loop` callback: the reloaded argument is
`mem(sz=240)`, and the callee requires `ptr_, trusted_ptr_, rcu_ptr_`.
`legitimize_links` stops at instruction 32 after 31 processed instructions;
`terminate_walk` stops at 31 after 30. These are named caller-body rejections,
and the generated step bodies are unchecked.

Previously both outer bodies were named safe, then their real step bodies
failed: `legitimize_links.bounded.step` dereferenced scalar R4 at 58 (105
processed instructions); `terminate_walk.bounded.step` failed the native
`drop_links` argument prototype at 47 (92 processed). Thus the unchanged
closure count does not establish absence of an interface regression. Keep
the stronger required check; V owns the caller/step interface triage with U
for native contract forwarding. A valid source-derived object input and
pointer-preserving callback transport remain to be established; reverting a
required contract or manufacturing trust would not repair the obligation.

The `legitimize_links` executable `.text` bytes are identical across the saved
objects. `terminate_walk` disassembly differs only in one immediate call ID
(`0x80c7` → `0x80d1`); BTF, debug and fixture storage also differ. Compiler,
native image/BTF, native definitions and authority protocol differ between
the runs. The changed step tag identifies the observed first-stop interface;
this comparison does not isolate a causal compiler commit or prove that
changing only that tag would admit either complete object.

Compressed readback: `results/wk-busybox-open-scope-20261014T221552Z/regression-readback/`:
`cached-object-types.json.gz`, `log-readback.json.gz`, four disassemblies and
two diffs. Original KVM verifier/libbpf/JSON triplets remain in the two runs'
`kvm/*.tar.gz`; the CSV names their exact archive members. Temporary recovered
ELFs under `.build/wk-whole-kernel/walk-regression-readback/` retire after this
analysis and CSV are pushed. The whole-image controller and newly launched
`003254Z` scoped controller continue independently with frozen inputs.

The batched publication initially refused default CRLF in this CSV and the
next-image handoff CSV before committing. LF normalization preserves all five
and 27 parsed records, respectively. `publication-crlf-refusal.txt.gz`, both
`.initial.gz` extracts and `publication-lf-repair.json.gz` in the readback
directory retain the failure and correction; no measured field changed.
