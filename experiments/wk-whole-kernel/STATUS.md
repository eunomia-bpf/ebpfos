# Whole-image batch

The first full compilation covered all canonical **20,965 IR bodies**:
**13,623 emitted BPF code; 7,342 failed code generation**. Stock admission and
closure-complete counts are pending the KVM phase. Another 42 assembly/dispatch
bodies are separate dependencies (40 emitted); they do not enlarge the denominator.
All-eBPF boot/BusyBox remains untested.

One command: `python3 experiments/wk-whole-kernel/run.py --watch`.
It uses all cores, compresses per-function output under `results/wk-<UTC>/`,
and reruns when compiler sources change. The completed run replaces this page
with counts, the top 20 cause × M2-idiom clusters, three examples and owner lanes.

**Batch validation:** canonical four-vCPU KVM admits a global function with
BTF-typed nullable object access and source null check, rejects an access
beyond that BTF object, and rejects an unresolved ordinary callee. Host tests
cover alias edges, extraction membership and debug retention, first-error
attribution, bounded extraction ranges, and closure cycles with
missing/rejected/indirect dependencies. O2 also retains the real measurement
call to a pure void export. A hidden root loads alongside another global but
is withheld from admission: only the named root's stock prototype-success
message establishes independent verification. Raw:
`results/wk-global-root-controls-20261007/` (compressed guest output).
Extraction releases LLVM contexts between 512-function ranges; load preparation
discards unused debug inventories/declarations and uses complete leaf units directly.

**Stock interface limitation:** BTF prototypes alone cannot satisfy unresolved
calls in BPF_PROG_LOAD. Closed graphs load real compiled bodies through the
existing component linker; other compiled units receive real unresolved-symbol
load attempts, recorded as libbpf/link failures rather than stock-verifier
rejections. No callee is replaced with a native implementation or a stand-in
body. Unchecked plain BTF object-pointer dereferences also reject because the
stock global-function entry type is nullable; no nonnull tag is invented.

Closure-complete will use only this batch's per-function admissions and the
recorded call graph, with external bodies and open indirect edges blocking it.
Current full-run raw: `results/wk-20261007T223250Z/` (compressed compiler rows).
[Batch details](README.md).
