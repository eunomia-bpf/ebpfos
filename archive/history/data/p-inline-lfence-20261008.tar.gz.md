# LFENCE: frozen compiler comparison and host preparation

Raw: `results/p-inline-lfence-20261008.tar.gz`. [Original observations](p-inline-lfence-20261008.tar.gz.key.csv); [Recovery 1](p-inline-lfence-20261008.tar.gz.recovery.001.csv), [Recovery 2](p-inline-lfence-20261008.tar.gz.recovery.002.csv), [Recovery 3](p-inline-lfence-20261008.tar.gz.recovery.003.csv), [Recovery 4](p-inline-lfence-20261008.tar.gz.recovery.004.csv), [Recovery 5](p-inline-lfence-20261008.tar.gz.recovery.005.csv), [Recovery 6](p-inline-lfence-20261008.tar.gz.recovery.006.csv), [Recovery 7](p-inline-lfence-20261008.tar.gz.recovery.007.csv), [Recovery 8](p-inline-lfence-20261008.tar.gz.recovery.008.csv), [Recovery 9](p-inline-lfence-20261008.tar.gz.recovery.009.csv) retain source-defined tables, saved commands/JSON, host logs, build diagnostics, and the prior analysis.

| Rule / record | Functions newly admitted | Differential test |
| --- | --- | --- |
| Frozen-source LFENCE binding | None established; every changed owner still has native assembly | This archive is a host comparison. [Separate KVM control](p-inline-lfence-frozen-kvm-20261008.tar.gz.md) records native/BPF pairs and stock control loads |

## Current result and open problems

The matched `whole-summary.json` records fewer native assembly sites in `__x64_sys_waitid`, `check_zeroed_user`, `copy_compat_iovec_from_user`, `copy_iovec_from_user`, `csum_and_copy_from_user`, `csum_and_copy_to_user`, `fault_in_readable`, `fault_in_writeable`, and `x64_setup_rt_frame`. No owner becomes assembly-free. This comparison does not establish a compiled Linux closure or stock admission. The earlier `unmatched-source-whole-summary.json` changes additional owners across unequal source states; those changes cannot be credited to LFENCE.

Saved `whole-commands.json` identifies the actual opt-18 pipeline, baseline/candidate plugins, canonical IR reference and separate `.build/p-lfence-kernel/vmlinux` BTF. `baseline-overlay.json` redirects two frozen baseline headers. LLVM reports 18.1.3. The [historical lane analysis](../2026-10-10-p-inline-asm-rounds.md) identifies the L1 kernel and separates family execution from this compiler comparison; the canonical image lacked its LFENCE descriptor. The separately archived paired control does not prove timing serialization or current Linux admission.

Host preparation first failed on missing `bpf/btf.h`, then a non-PIC libbpf relocation. A generator containing `main` was supplied as a pass plugin: opt rejected its missing plugin entry point, including in the nested failed family attempt. Frozen and verified host-control logs pass; the separately saved final/live controls fail the configured timestamp-alternative assertion. Keep their source/plugin cohorts distinct. The streamed kernel build records warnings and build stages, with no intact `error:` or make `Error` line; heavily interleaved diagnostic context is not a reliable ordered transcript.

Recovery preserves complete small root text and JSON, including owner maps and actual commands; larger JSON is split by key, without dropping array entries. Build warnings/stages retain exact unique lines, occurrence counts and first/last physical coordinates, rather than repeated/interleaved source context. Prior selected build context remains in the original CSV. Nested archive paths use `::`. Schema tables match historical `e3a8a9736`/`1f8543dc9`; root opcode rows retain the actual catalog's named columns and saved writer/consumer. Fixture IDs and proof labels establish no current-image identity or new proof.

This maintenance ran no compiler, verifier, guest, image round or fixture and copied no canonical IR/BTF/image. All-eBPF boot and BusyBox remain untested here.

## Retention

Raw removed after this analysis and every linked CSV were pushed (commit `5036beb0`). Historical raw paths identify the original run. The linked CSV preserves the selected observations and records retirement; no rerun is claimed.
