# Queued checked global-scalar image

Raw: `results/wk-native-global-scalar-20261013/`. [CSV extract](wk-native-global-scalar-20261013.csv).

This host readback queues SC's [checked global scalar handoff/CSV](../../archive/experiments/sc-static-calls/GLOBAL-SCALAR-20261013.md)
after the current eleven-import whole wave's completed audit. Image `11d33b167c3eff45a75a9aaeae7329227c53f093c60fb1d7ebb2984477d41ab2`,
kernel `607840eab`, frozen list, native inline template and matching libbpf are
read in place; no canonical IR/BTF/image is copied. Configuration matches the
canonical/current whole-run configuration. The controller keeps four CPUs,
4096 MiB, six preparation workers and unchanged verification limits.

The handoff prose said 31 imports. The actual frozen list and resolver list
match, each containing 32; the ELF set header is 32 and its extent is 264 bytes.
The additional `default_idle` was already declared and registered by P.
The corrected handoff also adds SC's five IPI bindings to the previously checked
26-entry queue. P's three later GS imports are outside this image and are not
credited. All prior registration declarations remain identical.

Readback of SC's complete `contracts-final`, `exception-final`, `originals-final`
and `sibling-final` KVM records reproduces 16 final scalar controls (four accept,
twelve reject). The original `apic_send_IPI_allbutself` has named global-body
success on the annotated form; its baseline rejects, and the sibling retains
its CPU-derived negative-offset refusal. These are SC's scoped load observations,
not new WK loads or full-run gains. Hardware execution, full closure and BusyBox
replacement remain unmeasured here. Initial SC diagnostics stay in
`results/sc-global-scalar-20261013/`; the later exception/sibling records supply
the final controls, preserving those earlier failures.

The first optional ELF-library import was unavailable. The retained stdlib
ELF reader instead checks the set header, extent and actual function symbols
against the frozen declarations. Raw contains compressed metadata, the script
and the small derived list; it retires only after this analysis and extract
are pushed. The atomic guest-refresh marker changes only the next boundary;
the running image `fb4facfe88af` stays fixed.
