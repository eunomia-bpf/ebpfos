# Frozen-image deferred binding routes

RQ2/RQ4, todo 1 and todo 8. Existing real-application workqueue records
show callback dispatch/return and retained code owners. They do not record
which complete composition an asynchronous callback adopted. Read the
frozen source and final Native/AOT images to identify the existing route
and the boundary between generic dispatch and explicit owner binding.
This is a host diagnosis, not a new workload or a complete runtime proof.

Source observations to cross-check in the binary:

- work_struct has data, list entry and callback, with optional lockdep data.
  process_one_work invokes worker->current_func(work) between stock trace
  events. Neither queueing nor generic dispatch calls the view binding API.
- context_switch in sched/core.c:5357 prevents an unresolved kernel thread
  from borrowing a selected task's view and uses init_mm instead.
- irq_enter_rcu and handle_softirqs enter the global view. The exported
  ebpfos_ptview_work_enter takes an explicit target mm; it is not a queue
  operation that captures an origin automatically.
- Existing ptview and kernel_rule fixtures explicitly retain queued mm or
  decisions, then bind workers/timers or cache a typed callback member.
  These fixtures illustrate an owner protocol; they are not run here and
  do not supply real-application inheritance observations.

For each image, record image/tool hashes, full-image decoded direct call
and unconditional-jump references to the named binding APIs, actual
function-symbol availability, selected complete function disassemblies,
indirect transfers within those functions, full original BTF output and
complete selected structure members. Preserve missing symbols, command
errors and partial observations. A zero incoming direct-call count does
not exclude indirect calls, runtime modules or replacement code.

The initial Native spot read finds work_struct size 32 with three members,
worker size 176, and hrtimer size 80. irq_enter_rcu directly calls
ebpfos_ptview_irq_enter; worker_thread calls process_scheduled_works.
process_one_work and __run_hrtimer have no standalone Native ELF function
symbol in that spot read. The full scan will retain the actual per-image
results rather than assuming AOT has the same symbols or counts.

Two independent host-only jobs call read.py directly, one per existing
image, each after a CLI dry run and under the existing 12 GiB address-space
bound. Use the already built bpftool under the restored tree; build
nothing. No guest, source tree, image, component, measurement setting,
paper, design, loader or admission path changes.

Completed results are in [results-2540-2541](results-2540-2541/analysis.md).
Both jobs and both tools return 0. The source's default-global paths have
concrete binary witnesses, alongside the explicit binding APIs. A named
focused-capture defect is corrected by rereading the original selected
ELF extents; the original full scans and BTF outputs are retained unchanged.
Actual application callback composition adoption remains unobserved.
