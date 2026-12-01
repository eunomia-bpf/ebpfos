# A section dump rewrote the input ELF container

The [RT independent-export run](../../experiments/rt-live/export-symbol-analysis.md)
used `llvm-objcopy-18 --dump-section .BTF=out input` as a read. Without a distinct
output ELF, the tool can rewrite input in place. Cleanup then correctly refused
to remove a presumed duplicate: RT's old vmlinux was eight bytes shorter than
SCH's retained copy. This was a diagnostic side effect, not new kernel code.

A reproduction on a scratch copy of the actual74,406,072-byte native ELF
produces74,406,064 bytes. All section contents, allocated addresses, BTF and
decoded symbols remain equal; the boot images are byte-identical. An already
normalized active BPF object happens to remain byte-identical, so one unchanged
small fixture does not establish that the command is read-only. Explicitly
supplying a separate output ELF keeps both actual inputs unchanged and extracts
the same section bytes. [Four controls](../experiments/rt-live/export-symbol-data/section-readback.csv).
Raw: `results/rt-export-symbol-20261016-01/{container-rewrite.json.gz,section-readback.json.gz,readonly-diagnostics.zip}`.

Use a reader or a distinct output ELF for diagnostic extraction. The corrected
recipes preserve the originally executed scripts separately. Keep a failed
comparison visible; do not delete a differing input merely because its name
matches. This host correction changes no verified program, loaded graph,
call-path instruction, execution count or timing claim. The differing old RT
image stays retained. Existing canonical-source handling lives in
[canonical inputs](canonical-inputs-tmp.md), with repository ownership rules in
[CONTRIBUTING.md](../../CONTRIBUTING.md).

The 2026-10-27 [timekeeping execution extraction](../archive/experiments/rt-linking/timekeeping-bindings-20261027/analysis.md) repeated this trap on a native version object. A `.text` dump without an output object changed its hash while preserving its 135,536-byte size. The collector stopped on its before/after comparison. The originally executed `.ko` stayed byte-identical, and the original `.o` was restored from the pre-execution raw build archive. With a distinct scratch output object, both input objects remain unchanged and their 17-byte text sections are identical. `results/rt-timekeeping-bindings-20261027-10/collection-first-failure.json` and the original/corrected collectors preserve the diagnostic failure; [collection CSV](../archive/experiments/rt-linking/timekeeping-bindings-20261027/collection.csv) separates it from KVM execution.
