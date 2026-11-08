# p-machine-typed-20261002.tar.gz

Reviewed 2026-10-10. Raw: `results/p-machine-typed-20261002.tar.gz`. Storage, availability and freed allocation are in the [index](INDEX.md).

This static host audit examined retained executable assembly sites in U's component candidates, P's matching in-Kbuild LLVM declarations and the same build's vmlinux BTF. It classified the sites as patchable tracepoint static-call trampolines and compared their declarations with the coarse ABI shapes of their initial iterator targets. The [committed experiment analysis](../retired-archive/experiments/p-planner/module-machine/typed-summary.md) records the invocation and its limits. No new guest, verifier load or compiled component execution occurred.

The [supplemental CSV](p-machine-typed-20261002.tar.gz.diagnostics.csv) preserves named counters, per-symbol declarations/BTF identities and per-site classifications. The [historical writer](https://github.com/eunomia-bpf/ebpfos/blob/cd0842b21/tools/componentizer/plan/module_machine_frontier.py) emits typed-counts.tsv as counter/value pairs. Its counters reproduce the symbol statuses and weighted site totals, and each symbol's site/direct-reference counters agree with sites.tsv. The recorded declaration strings agree with the coarse BTF ABI strings; pointer spelling alone does not establish pointer semantics. Original positional and header-audit extracts remain below; the named cells resolve the current hold.

An initial iterator's matching ABI does not make Linux's tracepoint target immutable or admitted. Target updates, enable/RCU context, pointer meanings and callable verification remain obligations; the audit marks no site ready as a KOperation. That conclusion remains consistent with today's compiled mutable-binding design. This historical static inventory is not current whole-image coverage or an execution claim, and no canonical inputs were copied.

Reader inspection version: 9.

Table format revision: 2.

Key-data format revision: 2.

CSV extracts: [p-machine-typed-20261002.tar.gz.001.csv](p-machine-typed-20261002.tar.gz.001.csv), [p-machine-typed-20261002.tar.gz.header-audit.csv](p-machine-typed-20261002.tar.gz.header-audit.csv), [p-machine-typed-20261002.tar.gz.diagnostics.csv](p-machine-typed-20261002.tar.gz.diagnostics.csv).
