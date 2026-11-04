# A workload trace omitted boot and uninstrumented kernel code

A lossless function-entry trace can still omit necessary Linux code. Its window and instrumentation determine which functions are visible; zero observed entries do not establish an empty subsystem or a complete dependency closure.

## What happened

On 2026-10-01 [ae065ac9](https://github.com/eunomia-bpf/ebpfos/commit/ae065ac953d241c20b1bc56b75305bef7cce2326) published the minimal BusyBox census from a real four-vCPU KVM guest. Tracing started after `/init` mounted tracefs and stopped after `busybox sh -c 'echo EBPFOS | cat; cat /hello'`. It retained 145,159 entries and 1,239 distinct ftrace-visible function addresses, with zero reported overruns or drops. The boot row was zero because startup and the tracefs mounts preceded the window. The report explicitly says inline, assembly and uninstrumented functions are omitted and the count is a lower bound. Raw console, CPU statistics and joins: `results/m2-busybox-set-20261001`. [Whole original census](https://github.com/eunomia-bpf/ebpfos/blob/ae065ac953d241c20b1bc56b75305bef7cce2326/experiments/m2-busybox-set/joined.md).

The later October 6 subsystem inventory retained construction and lifecycle bodies in addition to file-operation tables. Its known direct closure and static callback envelope remained unresolved wherever indirect targets, unavailable bodies or opaque assembly remained; no candidate had confirmed end-state closure admission. This is a static host inventory, not another guest trace or execution result. Raw: `results/m2-milestone-20261006.tar.gz`, input `results/m2-closure-census-20261006.tar.gz`. [Whole milestone report at b504d861](https://github.com/eunomia-bpf/ebpfos/blob/b504d86186cf5e8573e4810aaa8ba8ab709bf6b5/experiments/m2-busybox-set/MILESTONE.md).

## Root cause

The original report identifies both limits directly: observation began after startup, and ftrace did not cover every source or machine-code body. Inference: treating zero drops as complete kernel coverage would confuse loss within the observed stream with coverage of the required code. Static envelopes also contain possible unused callbacks while leaving dynamic targets unresolved. [Original census](https://github.com/eunomia-bpf/ebpfos/blob/ae065ac953d241c20b1bc56b75305bef7cce2326/experiments/m2-busybox-set/joined.md), [milestone inventory](https://github.com/eunomia-bpf/ebpfos/blob/b504d86186cf5e8573e4810aaa8ba8ab709bf6b5/experiments/m2-busybox-set/MILESTONE.md).

## Options and trade-offs

A narrow workload trace gives inexpensive evidence about actual calls in that window and can guide compiler priorities; it cannot supply absent boot, error, callback or teardown dependencies. Starting earlier and adding workloads or instrumentation costs guest time and can perturb execution, while still providing finite observations. Following actual source and assembly dependencies costs compiler analysis and requires unresolved edges to remain visible; conservative callback envelopes may overestimate the needed set. Combining scoped observations with that inventory preserves Linux fidelity and fits today's complete compiled graph. The stock verifier must still check the real linked execution form; a trace supplies no pointer facts or admission. No timing or speedup follows from these entry counts. [Original scope](https://github.com/eunomia-bpf/ebpfos/blob/ae065ac953d241c20b1bc56b75305bef7cce2326/experiments/m2-busybox-set/joined.md), [closure limits](https://github.com/eunomia-bpf/ebpfos/blob/b504d86186cf5e8573e4810aaa8ba8ab709bf6b5/experiments/m2-busybox-set/MILESTONE.md), [Design Compilation and Measurement](../../docs/design.md).

## Decision and rule location

The historical reports retained the lower-bound label and unresolved closure counts. [Design Compilation, Measurement and Progress](../../docs/design.md) now requires actual source dependencies and closure-complete admission before compiled-kernel credit; [AGENTS.md Execution evidence](../../AGENTS.md) owns the scope of real guest claims. Complete compiled boot and BusyBox closure remain **open** in [implementation.md](../../docs/implementation.md). The trace's recorded exclusions are not missing-data recovery problems. [Original census](https://github.com/eunomia-bpf/ebpfos/blob/ae065ac953d241c20b1bc56b75305bef7cce2326/experiments/m2-busybox-set/joined.md).

## Notice it early

Read the enable/disable points and instrumentation exclusions before interpreting a zero row. Keep startup, construction, steady workload and destruction obligations visible in the source graph, and distinguish unknown targets from absent features. Zero drops describes the retained stream alone. [Original trace window](https://github.com/eunomia-bpf/ebpfos/blob/ae065ac953d241c20b1bc56b75305bef7cce2326/experiments/m2-busybox-set/joined.md), [lifecycle inventory](https://github.com/eunomia-bpf/ebpfos/blob/b504d86186cf5e8573e4810aaa8ba8ab709bf6b5/experiments/m2-busybox-set/MILESTONE.md).

## Related lessons

[Measurement identity drift](measurement-identity-drift.md), [trace frequency versus CPU time](trace-frequency-versus-cpu-time.md), [per-function compilation](per-function-compilation.md).

The [October20 RT clock batch/CSV](../../experiments/rt-live/admission-batches-20261020/analysis.md) publishes a newly verified `clocks_calc_mult_shift` export but observes zero calls during CPU hotplug. The inspected native `clockevents_config` contains the calculation inline; passing hotplug/sleep checks therefore does not establish use of the published export. A separately verified body probe matches 4,096 native calculations, while credential exports record 514 actual calls. Keep those scopes separate. Native text also does not guarantee a typed linking target: `check_attach_modify_return` has text but no image BTF FUNC record, so preparation refuses it.
