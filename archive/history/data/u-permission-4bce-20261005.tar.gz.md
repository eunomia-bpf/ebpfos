# u-permission-4bce-20261005.tar.gz

Recorded 2026-10-10 from `results/u-permission-4bce-20261005.tar.gz`. Run date 2026-10-05 (name); workstream U; stored allocation 122,880 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-u-imports-rounds.md](../../../docs/history/2026-10-10-u-imports-rounds.md):

> For the archived 997-function 4bce source cohort, the C++ cut produced 4,861
> candidate names. Its canonical Clang image selected 27 non-sleeping typed
> tracing imports. A separate GCC kernel build based on the subsequent
> `12cafedb2` kernel revision exposed only six of those from its own BTF;
> the C++ tool emitted a six-entry include from that image and its Kbuild
> completed without unresolved BTF IDs. In a four-vCPU KVM load, an ordinary
> FENTRY call to generated scalar import `__accumulate_pelt_segments` was
> denied (`-EACCES`), and the component call was admitted. The different
> image BTF inventories are recorded separately; the GCC image is not the
> canonical matching image.
>
> Raw diagnostic TSVs and kernel build: `results/u-permission-5ed-20261005/`
> and `results/u-permission-4bce-20261005/`. Raw guest logs and image hashes:
> `results/u-tracing-nonsleep-20261005/` and
> `results/u-tracing-generated-20261005/`.
>
> **Matching-source unified result:** on the frozen 12cafe 1,004-root cohort,
> the generated table matched the built image's BTF on the first comparison
> (27 entries). The four-vCPU KVM round built **145**, admitted and substituted
> **22**, and ran **18** clean functions: 6,177 compiled calls, 17 fallbacks,
> identical workload output and no divergence. Native permission is the first
> barrier for **3**, and typed container offset for **21**. The dominant first
> barrier is now **824 unavailable native imports at extraction**; those roots
> never reach a verifier load. The three remaining permission names are
> `bpf_ebpfos_effect_tsc` (two roots) and `vdso_fault` (one). Raw full round:
> `re [context excerpt ends]

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `u-permission-4bce-20261005/canonical-authority.tsv`: rows=4861
- `u-permission-4bce-20261005/canonical-authority.tsv`: counts.status.mutable_pointer_needs_effect=4098
- `u-permission-4bce-20261005/canonical-authority.tsv`: counts.status.pointer_needs_size_or_type=91
- `u-permission-4bce-20261005/kernel-authority.tsv`: outcomes[4859].status=missing_pointer_tags
- `u-permission-4bce-20261005/kernel-authority.tsv`: outcomes[4860].status=missing_pointer_tags
- `u-permission-4bce-20261005/kernel-build.log`: Kernel: arch/x86/boot/bzImage is ready  (#18)

The extract contains 19,502 observation/field/table rows from 2 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 10 regular files and read 5 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [u-permission-4bce-20261005.tar.gz.001.csv](u-permission-4bce-20261005.tar.gz.001.csv), [u-permission-4bce-20261005.tar.gz.002.csv](u-permission-4bce-20261005.tar.gz.002.csv), [u-permission-4bce-20261005.tar.gz.003.csv](u-permission-4bce-20261005.tar.gz.003.csv).
