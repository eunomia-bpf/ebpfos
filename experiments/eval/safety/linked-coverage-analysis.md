# Healthy full-set execution and bounded refusal/restoration controls

Both KVM guests complete with zero controller errors. All 1,583 controller
checks,64 fixed jobs and 678 entry-byte observations pass; complete fixed
outputs match native. The compiled boot successfully admits678 copies of
RT's existing339 functions. [Completions](linked-coverage-completions.csv),
[all checks](linked-coverage-checks.csv), [admissions](linked-coverage-admissions.csv).

Both pcpu_block_update copies first exhaust their 16-MiB program diagnostic
buffers with ENOSPC(-28), then load unchanged at stock log level1 through
RT's existing retry. The two failed attempts remain alongside all successful
loads. No program, verifier analysis or budget is changed.
[Every loader attempt](linked-coverage-attempts.csv).

A separate bare constant-address probe rejects with scalar-memory diagnostic
after two processed instructions at the unchanged million limit. It is not
a faulty Linux replacement; no new real-replacement refusal or executing
faulty body is claimed for this run. Invalid binding, stale-update preservation,
terminated-workload detection, native restoration and post-restoration BusyBox
checks remain separate finite controls. [Probe scope](linked-coverage-probes.csv).
Earlier [real faulty-body refusals and retained-state limits](catalog-state-analysis.md)
keep their own different-image scope.

The removable observers report213 skipped invocations. Their recursion guard
protects observer execution and remains unchanged; it does not gate the
ordinary compiled source calls. Positive calls are real observations, while
counts do not establish exact application multiplicity, full source semantics,
whole-call epochs or general state recovery.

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
