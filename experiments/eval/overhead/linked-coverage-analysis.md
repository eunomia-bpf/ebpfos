# Execution evidence without another timing study

All 64 fixed commands pass: eight BusyBox, eight round-robin worker, eight
pipe/syscall and eight accounting commands per boot. Each workload's complete
output matches across native and compiled boots. Both boots have removable
entry counters:339 native programs and 678 compiled programs. They add work
and can induce additional lock calls. These runs establish execution and
bounded outcomes, not an uninstrumented end-to-end or per-call price.
[Command outcomes](linked-coverage-jobs.csv).

The unchanged C++ evaluation controller automatically emits timestamps;
they remain raw. This reader does not extract new duration samples or cost
ratios, and no new timing study is claimed. Earlier EV36 medians belong to a
different retained image and cannot be silently applied to this image.
[Earlier scoped call costs](catalog-call-analysis.md).

Root JIT byte counts and processed-instruction statistics accompany all 678
accepted loaded copies. They describe code/admission work, not executed
instruction counts or a speedup. [Actual loaded bodies](../safety/linked-coverage-admissions.csv).
RT's [pcpu instruction readback](../../rt-live/log-retry8459-analysis.md)
retains97 JIT versus 64 native static root instructions and their complete
attribution; none is removed by this evaluation. Full caller-path costs
remain open under the maintainer's timing-study stop.

Raw: `results/ev-eval-20261017-38/`. [Runner](../linked_coverage_run.py),
[reader](../linked_coverage_report.py). Two real four-vCPU/2-GiB KVM boots,
Linux 7.1.8 build 6, boot SHA256
`9fee8d4a292ca8470fcab2b457ee99ba1284dcf529291308cddbedd06c4e8b8d`;
actual before/after TSC readbacks, no cross-CPU synchronization proof.
The RT context image/kernel 82e05fed7 and its 8,459 native interfaces are reused;
this differs from EV35–37's retained catalog image. Clang 18.1.3 builds the
C++ evaluation controller and BPF v3 manager/counter; GCC 13.3.0 builds the
unchanged C OS benchmark. Replacement bodies are RT's existing BPF v4 objects,
in two independent loaded copies, with its frozen source/authority/libbpf.
The inherited 2,048-subprogram ceiling differs from upstream 256; verifier
semantics and the million-instruction budget stay unchanged. No source
policy, kernel/product-runtime/verifier/JIT/authority change or whole-image
batch. The rest of Linux stays native under the declared boundary.
