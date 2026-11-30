# Whole-subsystem module cuts

The operator target is the entire scheduler, `kernel/sched`:827 original image functions across four source units. The optional next scope is the VFS core, `fs/*.c`:1,684. [Complete membership](large-members.csv) comes from the committed read-only canonical census; [direct outside APIs](large-outside-apis.csv) retains every source edge, including unavailable native bindings.

Every inside original remains eBPF. Every outside callee needs a real checked native kfunc; outside original bodies and outside-source specializations cannot become BPF support. Real inside callee bodies load as global subprograms. Missing dependencies, unavailable prototypes, unsupported ABIs, indirect calls and inline assembly remain explicit failures. The scheduler's context-switch assembly belongs at the smallest native primitive boundary, with its actual prototype and lifetime obligations.

At each switch point, link all newly verified functions independently and bind callers directly; entries awaiting verification keep their native versions. Never wait for the whole module. `module_inputs.py` retains complete scheduler membership and every available final compiled typed input, including bodies that fail isolated admission, in `module-sources.zip`. Uncompiled and missing inputs stay explicit. The publisher and serial follow-up capture it before generated units retire. This source handoff adds no admission, activation or per-call cost credit; the execution record supplies linked-entry evidence.

`python3 -m tools.eval.module_cut` drives scheduler first, then VFS sequentially; `--scheduler-only` limits it to the target and `--vfs-only` runs the requested one-shot alternate cut without repeating scheduler work. Existing controllers can be adopted without restarting compilation. Retained compile/verdict caches remain; the selected compiler, guest configuration and verifier limits stay fixed. Reports give compiled/own-body/closure counts, cause-first classes and next mechanisms: typed globals, checked indirect dispatch, ABI adapters, source NULL guards, source-bounded iterations and native context-switch primitives. No new KOperation or verifier relaxation.

`--jobs` and `--load-jobs` control host compilation and load-object preparation. Serialized scheduler refreshes use four workers for each; existing active cuts keep their launch settings. Guest CPUs/memory, verifier limits, selected membership and cache keys are unchanged by this scheduling choice. Setup tables record both host worker counts; completed wall time remains a measured result.

`followup.py --watch` keeps one serial scheduler refresh loop. After each predecessor's audited analysis and extracts are pushed, it coalesces committed compiler changes, retires generated units and launches the next827-function cut with the existing caches. Unchanged compiler inputs and documentation-only commits wait without launching another cut. Each successor retains its own setup, verdicts and first-stop comparison; the one-shot VFS hedge stays separate.

`extend_boundary.py` relinks existing native code and registers eligible original APIs using the existing BTF/ELF registrar. It retains original flags and refuses absent prototypes or retired init/exit code. Checked indirect dispatch is a separate compiler and binding mechanism; the frozen default pipeline still reports unresolved targets. Admission loads do not establish module replacement or execution. Earlier8250/tracefs/pidfs cuts were superseded before admission completion; their selection/evidence files remain historical.


## Recorded membership and reproduction

[large-members.csv](large-members.csv) records827scheduler functions across4source units and1,684VFS-core functions. These are original image membership counts,not completed module replacement or admission totals. The scheduler cut named wk-scheduler-cut-20261015T052501Z is also referenced by the live-entry study;retain its own input and result scope.

Run the existing host input-retention controls:

```sh
python3 -m pytest -n4 experiments/wk-module-cut/test_module_inputs.py
```

This reproduces the module-source handoff control without claiming new KVM execution. Full cut runs use the shared module_cut entrypoint and need the matching compiler build,kernel build,native-set and definition inventory described above. Historical raw output includes `results/wk-scheduler-cut-20261015T052501Z/sched`;[outside APIs](large-outside-apis.csv) preserves unavailable bindings rather than replacing their bodies.
