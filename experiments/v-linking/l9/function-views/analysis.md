# Publish ordinary function entries through the existing task views

Question: can BTF-selected ordinary functions use the default per-view mapping,
including calls through an existing object's original callback pointer, without
owner cooperation, extra entry space or new invocation work?

Setup: extend the existing task-view publisher in `views.c`. Syscall roots keep
their existing table slots. Other resident functions use their existing stock
ftrace instruction. The publisher checks the loaded callable contract, prepares
a direct jump, shares read ownership of the unchanged original instruction, and
passes those text changes to the existing rule page-composition path. The
existing task-view graph leases retain code and ownership through retirement.
A function without its own entry remains a private member of its caller or
storage holder. This change adds no direct-call-site patching or reservation.

The existing Native function helper now supplies stock entry discovery to the
global journal, task views and page-view query. Existing syscall-only sleepable
authority is preserved; an ordinary entry cannot acquire that authority from a
task-owned publication request. Conflicting duplicate instruction targets fail
preparation, and failed preparation releases its references. These checks apply
to already loaded programs, not to compiler or verifier eligibility.

Automatic discovery also needed a repair. The existing reader previously found
stock ftrace records only through the core kernel's linker boundary symbols.
A linked module retains `__mcount_loc` without those symbols, so its real entries
were wrongly treated as missing. The same decoder now reads that section when
the boundary symbols are absent. No compiler-generated records or padding are
added. The focused reader test compares section-only and core-boundary images.

The real KVM guest runs retained LINK Linux 7.1.8 #58 with Ubuntu Clang/LLD
18.1.3. The Native module has ordinary stock ftrace entries and directly assigns
its original operations pointer; it uses no owner handoff. An object is opened
before publication. The existing compiler/discovery pipeline builds eBPF
versions from that module's source with different arithmetic constants. Both
versions pass normal verification, checked through actual program information.
Their complete component table maps are loaded, but the first publication
contains function roots only: its operations-map publication list is empty.

One verified binding rule selects between prepared versions using cgroup
ancestry. Processes in different cgroups call through the same original object
and table pointer and reach different verified bodies. A direct C call to the
same ordinary function reaches the same selected body, so the result does not
rely on replacing a table field. The test checks private text mappings and
unchanged Native entry bytes. Updating the rule exchanges the selections;
detaching restores Native behavior and the original mapping.

The guest then publishes the compiler-produced image through the existing image
loader. Its Native entry binding and table bindings come from the default
component catalog, without a hand-written binding catalog. Direct-call controls
also run in that workload. Publication and rollback pass, and the loader's raw
receipt reports verified eBPF. Module removal succeeds after the controller
releases its objects and graphs.

The host test compiles the actual task-view preparation, change visitor and
release functions with test allocation, entry and lifetime plumbing. It covers
ordinary roots, overlapping readers, duplicate targets, visitor failures,
partial preparation and sleepable-context separation. Existing masked-text and
needed-caller-path checks pass. Separate real KVM controls retain the existing
read-only table mapping and syscall-root behavior. The syscall control's private
constructor remains trusted after its normal verifier rejection; it is not
claimed as a verified admission or queue-origin inheritance.

The kernel uses the retained prepared source and the workstream's single build root.
The changed implementations and every user of the shared entry helper were
rebuilt. Prototype-only headers retain unrelated prepared objects. The already
committed native-entry predicate was brought into the prepared header for the
current task-view safety check; its only new caller was rebuilt. The retained
ABI-planner signature and compatible loader envelope remain in use. This is not
a clean-current-HEAD kernel build. Exact commands and inputs are in `config.json`
and the raw command records.

| Focused control | Result | Raw evidence |
|---|---|---|
| Module ftrace section without core boundary symbols | Pass | `results/autobind-l9/function-views/unit-final.log` |
| Actual task-view preparation, ownership and failure release | Pass | Same host log |
| Existing needed caller paths and masked text updates | Pass | Same host log |
| Different cgroup selections through a shared original callback object | Verified eBPF; pass | `results/autobind-l9/function-views/kvm-final/function_views/run/controller.stdout.gz` |
| Direct calls, private mappings and unchanged Native instruction bytes | Pass | Same guest's `checks.csv.gz` |
| Policy update and detach | Selections exchange; Native mapping restored | Same guest |
| Automatically discovered image and direct-call rollback | Verified eBPF; pass | Same guest's `function-image.json.gz` and `function-image-checks.csv.gz` |
| Existing read-only table publication and text-update control | Pass | `results/autobind-l9/function-views/table-regression/image/run` |
| Existing syscall roots and retained private callbacks | Pass; constructor trusted | `results/autobind-l9/function-views/syscall-regression-current/inherited_function_views/run` |

Earlier failures are retained. The shared Native helper first lacked the BPF
header needed when included by the page-view module; that build was corrected.
The controller first had a C variable-name collision. Initial guest inputs were
incomplete, and a reused alternative-version file was a staged Native object;
both versions were replaced with compiler-produced eBPF from the matched source.
Complete component maps also had to be loaded even though function-only rules
do not publish those maps. An older observer assumed every callback lacked an
entry; it now checks the real stock entry for this control. Finally, the saved
syscall controller predated the required deferred-result diagnostics. Its guest
workload completed, but the current assertions failed on missing output; the
same inputs with the current controller pass. None of these failures is reported
as a successful final run.

Limits: these are cgroup processes and a Source-built module, not acceptance on
real ext4, socket, scheduler and workqueue paths. The different selections use a
single binding-rule program with prepared alternatives; independently published
overlapping rules retain the existing conflict behavior. Resident-symbol,
execution-context, paging and mapping-lifetime requirements remain. In
particular, existing module function resolution requires a unique global ELF
function; this does not establish replacement of every private static symbol.
The optional needed-caller-path discovery mode is unchanged; this image uses the
existing default component catalog. Deferred work queued from a preinitialized
object still lacks queue-origin inheritance. Arbitrary mutable holders and full
retirement also remain open. No full suite, coverage measurement, whole-kernel
instruction-parity proof or performance measurement is claimed. No new handler,
check or instruction is added to an ordinary invocation by this change.

Conclusion: ordinary BTF function roots now publish through the existing default
mapping path. The focused guest demonstrates distinct verified bodies, policy
updates and rollback while original object pointers and Native entry bytes stay
intact. Complete L9 remains open; L5 follows it.
