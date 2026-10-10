# Global address words: historical checks and retained schema holds

Raw: `results/v-global-address-words-20261009.tar.gz`.
[First CSV page](v-global-address-words-20261009.tar.gz.001.csv),
[second](v-global-address-words-20261009.tar.gz.002.csv) and
[third](v-global-address-words-20261009.tar.gz.003.csv) preserve commands,
source/binary identities, transformations, controls and failures.
[Original lane history](../2026-10-10-v-verifier-rounds.md) retains the earlier
narrative. This review ran no compiler or guest.

| Rule | Functions newly admitted | Differential test / saved result |
| --- | --- | --- |
| Global integer address-word reads and their source read graph | No stock-admission or closure increase measured; whole-image LLVM checks add 59 checked reads across 25 changed functions | Separate saved `v_read_global_word` KVM boots: 4,096 pairs, zero differences after state correction; the unbound-state comparison retains 2,048 differences. |

The initial driver pointer-tag rejection and duplicated-cell mismatch remain
historical failures. The successful scalar comparison does not demonstrate
execution of the core readers or all transformed Linux functions. Recorded
native and BPF differential images share digest `7ed994436eae`; LLVM reports
Ubuntu 18.1.3. Exact paths, full image/plugin identities and argument ranges
remain in the CSV. No current stock-image identity or BusyBox boot follows.

Core before/after compiler outputs are unchanged: `native_apic_mem_read`,
`apic_mem_wait_icr_idle`, `ip6_compressed_string` and `early_ioremap_pmd`
compile; `krealloc_node_align_noprof` retains unimplemented opcode 22 and
`gup_fast_fallback` retains output-register allocation failure for `{@cce}`.
Pointer-result ABI observations retain `tracefs_failed_creating`,
`unpack_to_rootfs`, `find_link` and `get_gate_vma` in the saved pack reports;
they are diagnostics, not admissions.

Source regressions cover 8/16/32/64-bit loads, signed words, volatile and
alignment observations, source signatures, inner tags, integer-address
casts/offsets/joins, masks/discriminators and narrow indices. Stores, atomic
reads, escapes, unknown calls, annotated/narrow address words and unrelated
tagged bases retain exclusions. Global cell loads, barriers and native code
remain unchanged; merged ODR reads and idempotence are recorded. Host
regression success does not grant pointer authority or stock admission.

## Retention

Raw retained for these unresolved table schemas:

- `compiler-source-after/tools/componentizer/migrate/rules.tsv`: no unambiguous named header; positional cells are preserved but column meanings need review.
- `compiler-source-after/tools/componentizer/whole_kernel/koperation-inputs-fixture/expected-ids.tsv`: the same named-header limitation; no meaning is inferred from IDs.

Prior reader-v9 text inspection and table-format-v2 extracts preserve source
coordinates and repeated-line counts, not repetition order. Artifact/ELF
classifications remain build diagnostics. Earlier bounded-reader history
remains in Git. Canonical IR/BTF/images, objects and source bytes were not
copied; this condensation changes no CSV observation or retention hold.
