# Frozen-image default async context and explicit binding APIs

RQ2/RQ4, todo 8. Both frozen images contain the source's default global
context route for unresolved kernel threads, IRQs and softirqs, alongside
explicit target-mm and owner-cache binding APIs. The ordinary workqueue
source dispatches the saved callback pointer; it does not automatically
capture and hand off an originating composition through these APIs.
These static results identify the missing application-level handoff
witness. They do not add a runtime inheritance result or a measured failure.

| Observation | Native, job 2540 | AOT, job 2541 |
|---|---:|---:|
| Queue return code | 0 | 0 |
| Elapsed seconds | 7.172199 | 10.757318 |
| objdump / BTF dump return codes | 0 / 0 | 0 / 0 |
| Full-image disassembly address lines | 3965535 | 6620418 |
| Direct calls / unconditional jumps to work_enter | 0 / 0 | 0 / 0 |
| Direct calls to ptview_irq_enter | 1 | 1 |
| Direct calls / jumps to ptview_irq_exit | 0 / 1 | 1 / 0 |
| work_struct size / members | 32 / 3 | 32 / 3 |
| worker size | 176 | 176 |
| hrtimer size | 80 | 80 |
| ebpfos_rule_cache size | 128 | 128 |
| Selected function extents reread | 26 | 26 |
| Indirect transfers in complete selected extents | 10 | 10 |
| Ended worker CC / LD / AR lines | 0 / 0 / 0 | 0 / 0 / 0 |

Address-line totals are objdump output counts, including padding and
embedded code/data representations, not executed instructions or function
coverage. Every watched numeric direct call/unconditional-jump match is
retained. Zero such references does not exclude inlining, indirect calls,
modules or code published after boot. In particular, global_enter has zero
incoming direct references in both images even though its default-global
logic is inlined into the IRQ and softirq entry paths.

## Concrete static routes

The source and retained instruction witnesses agree on these boundaries:

- Native irq_enter_rcu calls ebpfos_ptview_irq_enter at
  0xffffffff8126713c. AOT retains the corresponding direct call. The
  ptview_irq_enter bodies use use_temporary_mm on the global path; the
  public global_enter call itself has been inlined there.
- handle_softirqs also has the inlined global entry and matching exit.
  Native calls use_temporary_mm at 0xffffffff81266cb0 and tail-jumps to
  unuse_temporary_mm at 0xffffffff81266f36. AOT calls them at
  0xffffffff812b747f and 0xffffffff812b7946.
- The scheduler's unresolved-kernel-thread branch selects init_mm. Native
  loads 0xffffffff820c6340 and calls switch_mm_irqs_off at
  0xffffffff817b8e4c, then stores that mm into next->active_mm. AOT uses
  init_mm at 0xffffffff830c6340 and calls switch_mm_irqs_off at
  0xffffffff81faef01. Source sched/core.c:5357 supplies the branch's
  next->mm and prior-view conditions; the instruction contexts are kept.
- Generic worker dispatch is the saved function pointer. Native
  process_scheduled_works calls *0x18(%rbx) at 0xffffffff81279e9f; AOT
  calls *%rsi at 0xffffffff812d5292. worker_thread reaches this function.
  Neither image has a standalone process_one_work or __run_hrtimer ELF
  function symbol. Missing standalone symbols are retained rather than
  counted as empty source functions.

binding-witnesses.json retains the relevant raw instruction contexts;
each complete extent and its exact command is retained under focus/.
This is a read of default base-image paths. A saved callback pointer can
still target a retained private BPF body after its entry binding changes.
Its code owner and the ambient mm/view are different observations. The
earlier positive RSV callback observations remain as recorded; this read
does not add callback executions or recover their complete composition.

Both BTF work_struct records have exactly data, entry and func, with func
at byte 24. Both hrtimer records have nine members, with function at byte
72. These member lists contain no embedded originating mm or decision.
That does not exclude an external sidecar or an owner's separate state.
ebpfos_rule_cache has eleven members in a 128-byte record, including the
explicit decision/operations/context fields. All six selected top-level
structure records compare equal between these images; this is not a
comparison of every recursively referenced type or every ABI.

The exported work_enter API takes an explicit mm and uses the temporary-mm
path intended for non-scheduling work. Existing fixtures explicitly retain
origin state and bind workers with kthread_use_mm or bind non-scheduling
callbacks with work_enter; owner-cache APIs explicitly accept an inherited
decision. Those fixtures are read as protocol examples, not run here or
substituted for real-application evidence. An mm reference by itself also
does not demonstrate an immutable composition snapshot. The application
still needs an observed capture, retention, binding and completion handoff.

## Correcting the selected-body capture

The original full-image scans and BTF dumps finish successfully and remain
unchanged. Their focused-disassembly filter selects by the nearest symbol
label, which is insufficient when AOT native-sequence symbols occur inside
an ELF function's extent. It omits 1,386 instruction addresses in nine AOT
functions. The original Native filter omits none of the selected in-extent
instructions. The old focused streams also contain 194/126 addresses
outside the selected ELF extents; these are kept with the original data.

The collector now selects by ELF address ranges. A separate bounded host
read recovers only the original 26 selected function extents per image,
7,669/11,589 bytes, using the saved symbol addresses and sizes. Both image
hashes still match the original scans. All 52 bounded commands return 0;
every originally retained in-extent address is recovered. The AOT repair
adds the worker callback call above and three scheduler indirect transfers,
changing selected indirect-transfer counts from the original 6 to 10.
Native remains 10. No full-image scan, BTF dump or guest is repeated.

All original partial focused streams and counts are retained beside the
extent-based captures. capture-correction.json records source hashes and
the named defect; focus/old-focus-missing-instructions.json keeps every
recovered instruction. The repaired focused capture changes neither the
full-image direct-reference counts nor any previous runtime measurement.

## Evidence retained and remaining questions

Each image has its original full BTF JSON compressed, original full-image
scan hashes/byte/line counts, all watched direct matches, selected complete
layouts, original and repaired disassembly, input/tool hashes, queue receipt
and ended worker log. Original BTF bytes/hashes and selected structure
records are independently checked against the retained full dump. The
small results.csv keeps job, route, layout, correction and build counts.
No image, source tree or build product is copied or generated.

This identifies default global contexts and explicit owner-binding
interfaces in the frozen images. It does not observe an actual application
callback adopting its origin's complete composition, install owner storage
or prove its lifetime. Source default paths and zero direct references
alone do not exclude other integrations. Object leases, deferred composition
inheritance, all-CPU quiescence and physical reclamation remain open. Paper,
design, images, settings and all prior runtime results stay unchanged.
