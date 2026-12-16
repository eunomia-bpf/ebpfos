The P1 [PostgreSQL adapter](../experiments/usecases/mballoc-policy-20261124/pg_ext4_arm.py) reuses the existing application switch runner with a writable marked ext4 disk. Its optional SQL scan stages the existing psql client; [run-pg-cohort.sh](../experiments/usecases/mballoc-policy-20261124/run-pg-cohort.sh) sequences the single authorized five-pair r4 cohort.

# Code map

The UC1 [block index experiment](../experiments/usecases/uc1-specialized/block-index-20261127/analysis.md)
provides a fixed-key O_DIRECT B+-tree reader and reuses the shared guest launcher
and finite completion entry observer. Its Makefile builds only that userspace
workload in the shared persistent output; it never builds the retained image.
Its `object-entry` mode records dedicated and peer disk queues, operations
tables and completion pointers through that same observer without publication.

The experiment [pairs-summary.py](../experiments/usecases/uc2-agent-self-change/will-agent-20261124/pairs-summary.py)
can retain newly returned case 2 arms through the existing application readers,
including raw archives, return codes, service metrics and host load. It handles
an incomplete pair without inventing the missing arm or making a keep decision.

Linux source flows through the compiler and LLVM passes into component objects.
libbpf loads them through the upstream verifier and JIT; the same objects feed
live entry replacement or the ahead-of-time image link. Evaluation calls these
shared implementations and compares workloads against separate native Linux.

This map describes modules, not workstream ownership. Current work is in
[implementation.md](implementation.md); architecture is in
[design/README.md](design/README.md). Commands and exact interfaces live beside
their code. The previous per-file map is preserved in
[history/code-map-2026-11-03.md](../archive/history/code-map-2026-11-03.md); the static
[inventory](../archive/experiments/onecode/modules.csv) is historical evidence rather
than a second source of module ownership.

## Find the implementation by job

| Job | Start here |
|---|---|
| Download release members, launch the frozen VM and build/publish scoped components; `mcp` serves the component commands as agent tools | [runtime/cli.py](../runtime/cli.py); [tools/release/bundle.py](../tools/release/bundle.py) packages committed runtime sources and optional installed applications, recording member names and sizes without file checksums. Repacking replaces the existing bundle in place without rebuilding images. |
| Run release examples using the public command and prepared component packages | [examples/README.md](../examples/README.md) indexes the five cases; [test_examples.py](../runtime/tests/test_examples.py) checks host commands and runs each case once from the supplied release bundle with retained guest output. |
| Prepare the case3 publication repair as one component across ptview, rule, allocator and operation source units; compile units in parallel, import proposed callees into their callers through the existing provider importer, then bind and package their roots together | [prepare.py](../tools/eval/composition/realtime_prepare.py); [repair-units.json](../experiments/perf/realtime/will-20261124/component/repair-units.json) selects the paired caller, decision-release, allocator and operation-visitor roots. [ptview-drain.c](../experiments/perf/realtime/will-20261124/component/ptview-drain.c) binds operation callbacks at their text entries with the existing entry encoder, keeping the slot's physical data page and neighboring mutable globals shared. [operation-text.c](../experiments/perf/realtime/will-20261124/component/operation-text.c) replaces the actual visitor entry still called by frozen Native link creation; the component imports the proposed pointer helper instead of retaining Native's inlined data-slot visitor. It resolves executable targets from the existing immutable component.entry/ source-export tag instead of rereading a mutable original callback slot. [task-text.c](../experiments/perf/realtime/will-20261124/component/task-text.c) imports the unchanged task visitor into that same closure, removing its Native callback boundary to the owned collector. [decision-retain.c](../experiments/perf/realtime/will-20261124/component/decision-retain.c) also supplies the unchanged link-creation caller with an owned-byte collector, keeping transient visitor bytes in the existing changes allocation until preparation consumes them. [pcp-head-unlink.c](../experiments/perf/realtime/will-20261124/component/pcp-head-unlink.c) removes the selected first PCP node through the supplied head, preserving refill/count/retry behavior without validating the old backlink. Proposed callees are removed from this component's Native import boundary. The existing shared bootstrap owns the package through guest shutdown. [diagnostic.py](../tools/eval/composition/realtime_diagnostic.py) observes allocator boundaries; at a fault it can read pending perf rings through their owning mm and decode those tails separately with the existing reader. |
| Compare per-CPU objects and bisect image boot inputs | [tools/aot/percpu_compare.py](../tools/aot/percpu_compare.py), [tools/aot/boot_bisect.py](../tools/aot/boot_bisect.py); timing wrappers share the AOT runner. |
| Build and boot the persistent image tree | [tools/aot/pipeline_run.sh](../tools/aot/pipeline_run.sh), shared by Make and queued AOT commands; the historical experiment path is a symbolic link. |
| Run the retained gVisor, stock-VM and Native isolation arms | [gvisor.py](../tools/eval/workloads/gvisor.py); shares the container workload and application harness. Historical scheduler/publication scripts remain at the raw-store paths indexed beside the original study. |
| Run shared application, compilation, network and latency workloads | [tools/eval/workloads/](../tools/eval/workloads/); retains experiment configurations and data; shared receive-source fixtures and preparation live in [tcp_receive_inputs/](../tools/eval/workloads/tcp_receive_inputs/). |
| Prepare, publish and analyze source component compositions | [tools/eval/composition/](../tools/eval/composition/); shared projection, update-stream, scoped application and controller implementations retain experiment inputs at their existing paths. The controller also reuses one loaded graph for image/global/cgroup policy windows. It repeats official libMicro cached pwrite or the upstream UDP reconnect benchmark across existing scoped publication windows; network analysis retains complete and crossing invocations separately, including vendor stderr diagnostics. |
| Prepare shared module-storage controls, scoped image inventories and assembly input batches | [module_storage.py](../tools/eval/module_storage.py), [busybox_scope.py](../tools/eval/busybox_scope.py), and [prepare_batch.py](../tools/aot/prepare_batch.py); retained experiment data stays at its original paths. |
| Re-emit component versions, compare emitted bodies, prepare application inputs and run rodata diagnostics | [tools/eval/composition/](../tools/eval/composition/); shares the existing producer and retains each experiment input path. |
| Report original live application windows, paired differences and request gaps | [live_report.py](../tools/eval/workloads/live_report.py); retains all values and integrity observations without selecting results by their sign. |
| Run Linux application checks, prepare stock comparison inputs and retain module source cuts | [correctness/](../tools/eval/correctness/), [stock.py](../tools/eval/baselines/stock.py), [module_cut.py](../tools/eval/module_cut.py), [module_inputs.py](../tools/eval/module_inputs.py); uses existing images and input records. |
| Prepare scoped configurations, source-specialized versions and ordered update packages | [scopes/](../tools/eval/scopes/), [specialization/](../tools/eval/specialization/), [packages.py](../tools/eval/composition/packages.py); experiment configuration and workload fixtures retain their recorded paths. |
| Inspect source-closure selection regression fixtures | [tools/componentizer/fixtures/](../tools/componentizer/fixtures/); the original two host regression drivers use these LLVM/C inputs directly. These are compiler test inputs, with no separate guest experiment or verifier policy. |
| Retain verifier observations and KOperation controls | [effects/](../verifier/tools/componentizer/effects/) and [koperation_controls.py](../tools/componentizer/whole_kernel/koperation_controls.py); preserves existing request parameters and fixture paths. |
| Prepare view, latency, allocation and application-specific component inputs | [views.py](../tools/eval/views.py), [view_paths.py](../tools/eval/view_paths.py), [composition/](../tools/eval/composition/), [workloads/](../tools/eval/workloads/); the existing workload and configuration data stay at their recorded locations. The BTF group builds focused upstream BTF-name load payloads in the same case5 builder; the retained-view package helper replaces existing functions or appends absent functions with a verified load request. |
| Compile configured Linux source into eBPF | [tools/componentizer/whole_kernel/compile_source.py](../tools/componentizer/whole_kernel/compile_source.py) |
| Compare bounded Source recipes and their actual object bytes | [compare.py](../experiments/p-compiler/source-speed/compare.py) |
| Compare retained normal-verification censuses by exact function name; optionally read a Git-published baseline's verified membership, retaining its tier/cause without inventing raw statuses; reuse full diagnostic extraction and paginated output | [compare.py](../experiments/verified-share-1502-1802/compare.py); [will1101 comparison](../experiments/verified-share-1802-1101/analysis.md) |
| Rebuild only affected readers against retained compiler sources | [build_reader.py](../experiments/p-compiler/source-speed/build_reader.py) |
| Dispatch compiler commands and discover their recipes | [tools/componentizer/driver.py](../tools/componentizer/driver.py) |
| Locate shared CMake test tools, their adjacent UAPI headers and the host-test encoder fallback | [tests/toolchain.py](../tests/toolchain.py) |
| Prepare retained module-storage fixtures and launch their existing constant-result control with explicit guest config | [prepare.py](../tools/eval/module_storage.py) |
| Extract and assemble source-function units; shard requested parallel inventory through the same workers and retain ordinary weak allocation linkage during transport | [tools/componentizer/whole_kernel/batch_units.cpp](../tools/componentizer/whole_kernel/batch_units.cpp) |
| Lower x86 inline assembly and KOperations | [tools/componentizer/plan/x86_ir_pass.cpp](../tools/componentizer/plan/x86_ir_pass.cpp); [native-sequence hardware comparisons](../tools/componentizer/whole_kernel/native_sequence_kvm.py) reuse the shared fixture with boundary/random input states and report verified/trusted execution separately. |
| Bind symbolic per-CPU coordinates at census and transient codegen | [tools/componentizer/component_link/cpu_coordinates.h](../tools/componentizer/component_link/cpu_coordinates.h); source symbols plus in-object addends survive lowering, including address constants and imported providers. |
| Check fixture returns against logged verifier ranges and tnum | [KOperation return soundness](../verifier/tools/componentizer/effects/soundness.py); reads CPU observations and normal-verifier logs only. |
| Bind KOperations to the selected image and retain its declared register-preservation contracts independently of verifier outcomes | [tools/componentizer/idioms/koperation_bindings.cpp](../tools/componentizer/idioms/koperation_bindings.cpp); the shared [emitter](../tools/componentizer/plan/koperation_emitter.h) retains declared argument and scratch registers, including prepared calls whose original aggregate users remain intact. Lowered pure LLVM zero-count intrinsics retain their source memory/side-effect properties; memory-free machine-state operations keep ordering by default. |
| Carry BTF types and source object layouts | [tools/componentizer/btf_type_pass.cpp](../tools/componentizer/btf_type_pass.cpp), [late type names](../tools/componentizer/btf/type_names.h) |
| Preserve original C return types | [tools/componentizer/source_return_types.cpp](../tools/componentizer/source_return_types.cpp) |
| Discover typed operation-table owners | [tools/componentizer/discovery/operations_owners.cpp](../tools/componentizer/discovery/operations_owners.cpp) |
| Derive source binding domains | [tools/componentizer/binding_domains.cpp](../tools/componentizer/binding_domains.cpp) |
| Preserve native-call declarations and C prototypes | [tools/componentizer/native_set/source_declarations.cpp](../tools/componentizer/native_set/source_declarations.cpp) 私有函数仅被类型见证保留时，沿真实直接调用点保留整数输入范围；真实地址逸出保持原处理。 |
| Register native source boundaries | [tools/componentizer/native_set/source_boundaries.cpp](../tools/componentizer/native_set/source_boundaries.cpp) |
| Resolve source sections and native placement | [tools/componentizer/sections/pass.cpp](../tools/componentizer/sections/pass.cpp) |
| Prepare component entry holders and prototypes | [tools/componentizer/component_link/entry_plan.cpp](../tools/componentizer/component_link/entry_plan.cpp) |
| Find changed-type users for layout migration | [tools/componentizer/migrate/layout_users.cpp](../tools/componentizer/migrate/layout_users.cpp) |
| Compile proposed C against the current configured build and shared unit make rules | [runtime/link/source_proposal.py](../runtime/link/source_proposal.py); reuses the producer compiler, stage recipes and provider units; accepts proposed C or compiler-transformed bitcode; resolves optional identity/formal/pointer-field fact paths before entering the build directory; optional retained Native-formal observations and whole-TU Native entry projection run before extraction; `lower_only` supplies all changed translation units before shared closure composition; retains original option B facts per unit before merging shared copies; proposed members supply private imports, private-register callees stay with their source callers, and discovered targets select publication roots. |
| Splice experiment C definitions into one configured translation unit and delegate component production/binding | [source.py](../tools/eval/composition/source.py); optional additional roots, definition directory and shared declaration preamble let the Redis TCP case use the same existing producer without another kernel tree or compiler pipeline. Optional original-callee imports keep an unchanged image callee as its exact C declaration, allowing the existing producer to resolve the call rather than privately emit its body. Ordinary/site admission and execution remain separate. |
| Project retained source patches without changing the shared kernel tree | [runtime/link/source_projection.py](../runtime/link/source_projection.py), shared by real-fix recovery and the [update-stream preparation](../tools/eval/composition/update_stream.py); retains zero-fuzz context outcomes and original files. Its series port merges changed-file deltas against the frozen source and retains conflicts in flat candidate artifacts. The W1 [resolve_conflicts.py](../experiments/usecases/parallel-directory-20261124/resolve_conflicts.py) can restore archived flat proposal inputs and generate a reviewed complete-participant patch through that same input-port adapter; it uses alternate.scan for definition spans and never builds or publishes the image. The stream uses flat changed-file artifacts and explicit overlays, preserving baseline backports and unresolved cumulative stages. Its existing produce-stage accepts either retained entry holders or an explicit compiler-discovered component catalog, reusing the same composition/emission/binding path and optionally the retained Source units; no image build, admission or publication. |
| Lower a projected update stage | The same update-stream command's `--lower-stage` delegates to `prepare.release_units` and `runtime.link.source_proposal`; active changed C files and all explicit header overlays pass through the existing configured frontend, Native ABI projection and shared unit lowering. A missing-provider refresh can lower only explicitly requested additional definitions from the retained frontend while keeping the complete proposal membership and earlier products. `packages.py --stream-prepared-ir` feeds compiler-prepared Source and its generated definitions into the same retained TU make tree, preserving replaced products as raw records and avoiding a second ABI projection or C frontend. Retained compiler call graphs add Source-only providers to their actual consuming component;real Native imports retain the existing boundary. No neighboring file is selected by a basename substring, and no compiler failure is replaced by an old body. |
| Retained source input aliases and unit indexes | `source_projection.canonical_overlay` gives configured and resolved symlink paths the same proposed header contents; `image_source.retained_unit_rows` reads either the original compilation rows or the retained provider/unit index when only selected directories are restored. Both routes preserve recorded unit paths and keep absent products observable to the normal producer. |
| Package source components for loading | [runtime/link/image.py](../runtime/link/image.py); link_objects shares the existing libbpf ELF linker to combine retained emitted objects without another Source or LLVM pass, preserving per-entry membership and scope. Stream receipts can keep one complete entry-load table referenced by source copies;the guest controller and live reader share its load iterator,so full diagnostics remain without repeated payloads. The update-stream packager reports decompressed input sizes and a per-job storage estimate before this packaging-only step. |
| Initialize ordinary Source data pointers before publication | [source_initializers.h](../runtime/link/source_initializers.h) resolves ELF data/function initializer relocations using the existing BTF/JIT-location reader and a temporary trusted BPF initialization program over the loaded object’s own maps; image-link and component-version loading share it. Its cold NativeSequence storage API also allocates one declared Source owner and resolves shared auxiliary symbols for cross-program consumers. Image-link now allocates before opening consumers,reuses the address map through retries,and initializes native fields after all program loads;its owner FD remains open for the existing whole-version holder handoff. General reclamation remains separate. No method-path initialization or dispatch check is added. |
| Share compiler commands and backend outcomes | [runtime/link/pipeline.py](../runtime/link/pipeline.py) |
| Stream component counts and retain one image-derived filesystem closure, prepare original/unrolled versions, and classify retained historical barriers | [prepare.py](../tools/eval/composition/prepare.py); uses the reader's selected complete catalog, shared compiler and ELF reader, without hand-selected member names; its explicit whole-component diagnostic can feed retained pre-lowering IR through the existing Native ABI adapter without a C frontend; the reader lazily summarizes one bitcode body at a time, shares one source intake across both scopes, writes scalar/source-holder CSVs and streams selected catalogs into gzip; [report.py](../tools/eval/composition/report.py) uses jq streaming events for historical reason/subsystem diagnostics; [version.py](../tools/eval/composition/version.py) re-emits retained packages in parallel and can carry original-package field facts into changed inputs. |
| Run a prepared filesystem closure over one continuing unmodified reader; retain publication/rollback, object snapshots and untimed execution observations | [run.py](../tools/eval/composition/run.py); incomplete evidence remains explicit in its output. |
| Retain retired experiment scripts, datasets and historical reports outside current build/test entry points; compatibility paths resolve to the canonical archives | [Archive index](../archive/experiments/README.md); [folder review](../experiments/testclean/experiment-folder-review-20261119.json) |
| Run case1's retained per-process configuration and PostgreSQL allocation arms on Native or AOT, reusing the saved userspace workload and component packages without codegen; each image has separate guest staging | [runner.py](../tools/eval/scopes/runner.py), [throughput.py](../tools/eval/scopes/throughput.py); queue targets in [perf.mk](../experiments/perf/attribution/perf.mk) |
| Measure static case5 path closures against census verdicts, retain leaf entries and expose missing roots, unresolved indirect calls and image observations; summarize retained path tables in parallel, with exact-name cohort comparisons against the common paginated verification publication and subsystem groups from its original C source table; preserve the covered-definition share while reporting whether every reachable row verifies, separately from unmeasured container execution | [paths.py](../tools/eval/view_paths.py) |
| Compose per-process component versions in one boot: two continuing applications in their own cgroups, each publishing its own version and rolling back, with a 32-bit loop ioctl, a neutral network listener, deferred work and a descriptor crossing inside each held window | [scoped.py](../tools/eval/composition/scoped.py); the witness reads `current_task` through the direct map. [scoped_cases.py](../experiments/usecases/component-composition/scoped_cases.py) runs one case corpus (LTP or the kernel selftests) in both cgroups over three passes — nothing published, published, rolled back — and compares each pass to the case's own baseline, classifying passed/failed/skipped/silent. [judge.py](../experiments/usecases/component-composition/judge.py) is the claim's fail list, one row per condition, and says `scoped_csv unknown` when a folder holds no run table. [four_family.py](../experiments/usecases/component-composition/four_family.py) assembles the four-family pair from per-family pairs, resolving each version's prepared package. |
| Open component versions and publish entry links; the default library uses the shared installed SDK product | [runtime/link/component_version.py](../runtime/link/component_version.py) |
| Prepare source layout updates, including exact IR members retained in producer archives without another frontend or ABI projection; `packages.py --prepare-stream-layouts` dispatches the same compiler over retained TU/version inputs and writes their existing refresh manifests | [runtime/link/layout_update.py](../runtime/link/layout_update.py) |
| Prepare native source imports | [runtime/native/native_imports.py](../runtime/native/native_imports.py) |
| Build configured images through one orchestration make dependency walk; canonical queue entry records memory/CPU/stages and forwards journals explicitly. The old step-loop path delegates to this entry; its implementation is archived. | [tools/aot/tree.mk](../tools/aot/tree.mk), [pipeline_run.sh](../tools/aot/pipeline_run.sh), [tree_steps.sh](../tools/aot/tree_steps.sh), [retired loop](../archive/experiments/edit-loop/tree_steps.sh), [edit_loop.sh](../tools/aot/edit_loop.sh) |
| Stage stream/exit records for the one make graph, CPU counters and the common process-tree RSS/PSS sampler; append-only timing/memory evidence across restarts. | [tools/aot/step_profile.py](../tools/aot/step_profile.py) |
| Kernel zeroing and fill paths from user space, Native against compiled | [tools/eval/correctness/widen.py](../tools/eval/correctness/widen.py) |
| The live transaction of the measurement (every entry published through the component entry points, then restored, per export batch); retained diagnostic plans rebind target functions to the current export; optional same-image continuation reuses completed exports and preserves interrupted raw before retry. A step of the measurement command (`python3 -m tools.eval live`), reached by the recipe's live command and by the `live-in-window` tree target | [tools/eval/live_transaction.py](../tools/eval/live_transaction.py) |
| Number 5 read back from retained per-batch receipts by hand (`python3 -m tools.eval.live_summary`); its timeline mode records batch file times across a supplied cutoff. The measurement command computes the same number inside `tools/eval/measure.py`. | [tools/eval/live_summary.py](../tools/eval/live_summary.py) |
| Wait for a marker, then build one rung through the tree's one image entry point, and run a rung's live transaction in the raw folder its boot published; retained census mode selects the restored kernel before its recorded make preview and skips native/input/image build targets | [tools/aot/tree.py](../tools/aot/tree.py); accepted-set uniform sampling and normal-load logging use [census_export.py](../tools/aot/census_export.py) and [export.py](../tools/aot/export.py). The optional guest [census_load.py](../runtime/measure/census_load.py) reads the unchanged exporter's prepared syscall buffers, duplicates the same BTF/map objects with pidfd_getfd and calls BPF_PROG_LOAD through ctypes with verbose logs; it matches actual opened paths (including nested duplicate basenames and openat dirfds), retains observed prepared-load names, changes no exporter input/register, attaches nothing and compiles nothing |
| Replay the minimal configuration's retained allocator crash with generic branch execution/restoration controls on the current Native base | [live-crash/run.py](../tools/eval/specialization/live_crash.py); uses the production live transaction runner and existing native-entry instruction control. The same runner can execute only its host/KVM controls while full-image export is pending. |
| Generate scoped source versions and exercise per-file reads with the shared compiler and object API. | [source.py](../tools/eval/specialization/source.py) composes retained Linux source with shared method units; [adapter_control.c](../experiments/usecases/uc1-specialized/codegen/e2-whole-chain/adapter_control.c) reuses the existing JIT observer for execution/scope controls and closes it before parallel paired timing; [read_bytes.h](../runtime/measure/read_bytes.h) supplies the same byte-checked pread primitive to this controller and the reference workload. |
| Run continuing HTTP connections through two virtio NICs with Redis replication and exact data checks; reuse whole-component versions globally or for server scopes. Alternating image/upstream pairs keep warmup and rollback traffic outside the same fixed measurement duration, start upstream measurement after live, and retain raw latency samples plus loader link-syscall durations. Existing one-window controls remain readable. --report-only republishes retained outcomes before propagating a workload failure; failed correctness checks do not suppress transaction/phase records. Its TCP congestion config adds bulk HTTP/Redis GET and SET payloads, existing task or socket-object publication scopes, untimed callback/socket observations and retained image/live/restored latency summaries; the native QEMU filter-buffer option delays guest packets and its calibration mode records guest ping RTT at5/10/20ms using the existing shared QMP/guest APIs. Failed workers retain completed request timestamps and report which existing HTTP continuity condition failed; failures remain failures. | [network.py](../tools/eval/workloads/network.py), through the shared guest and input/host observer. The experiment-only [VM comparison](../experiments/final-real-applications/vm-compare-20261202/run.py) reuses its launch, clients and single-window parsers for one scoped guest versus two Native guests, retaining QEMU RSS and service-ready times. |
| Observe sampled JIT-body entries during those real-application publication windows with the existing QEMU hardware observer; read actual task PID/TGID/comm from the restored image's BTF offsets. Keep debugger runs separate from paired timing and retain missing samples as unknown; entry hits alone do not prove complete logical-operation consistency. | [network.py](../tools/eval/workloads/network.py) `--witness`; [observation.py](../tools/kvm_guest/observation.py) |
| Prepare real application co-runs and retain database integrity evidence. | [application_cases.py](../tools/eval/workloads/application_cases.py) reuses CORE applications and the shared guest/input recorder. Its nginx/Redis/PostgreSQL controller can consume an explicitly staged observer module rather than build it during the guest command, keeps established commands, warms applications in parallel, starts clients together, and can invoke the existing image-link during the run against server cgroups. The map-create actions read the saved per-function load evidence and prepare the approved single-line component version with the shared source producer; an outer global entry link holds it while the existing case4 controller runs. `switch-operations --switch-current` reuses the current prepared entries for every catalog operation and resolves storage coordinates from the actual selected ELF before shared KOperation/pool binding; the existing component packager emits the operation-map marker before binding. Optional operations tracing records syscall and map-update entry/return evidence. On a compiled private map-create path, the existing fixed Source IR also prepares the actual syscall-holder entry. Snapshots retain actual server/client identities and handles; source-selected operations metadata comes from the existing component discoverer using the selected Native or compiled ELF. A file-only diagnostic uses the same loader, existing file-choice probe and an explicitly supplied observer module on ramfs with a tmpfs peer; it needs neither networking nor cgroups and builds no observer or image. Its finite handle/byte observations do not establish arbitrary pathname or application request selection. [request_choices.py](../tools/eval/workloads/request_choices.py) prepares the historical ovl_fsync return-EAGAIN witness through the shared producer and records a finite set of io_uring request choices through retained libcomponent/liburing while the same applications run; it records no microbenchmark timings. `request-run` leases the actual nginx worker for each HTTP request and moves its thread between the existing base and selected cgroups; it records individual move/request times and response-byte comparisons across baseline, generic, length-specialized and rollback phases. An optional untimed request witness reuses the shared serial/RSP hardware-breakpoint observer, recording selected and other requests separately with task identities. An optional shared data disk runs the existing compilation workload inside its own cgroup beside the unchanged three service windows and retains build timing plus service tails. The existing QMP profile mode can bracket that build with BUILD events and records whole-guest sample attribution separately from task timings. Historical mmap/cgroup diagnostics stay. [leveldb_integrity.cc](../experiments/usecases/uc1-specialized/leveldb_integrity.cc) checks independent SSTs in parallel.  Original hardware-witness preparation may use the explicit `--switch-package` parent for target-specific binding inputs, retaining the default for existing callers. `--switch-pairs` alternates the unchanged compilation plus services workload between image and upstream component arms, retaining per-arm metrics and ratios; explicit `--build-cgroup-path` keeps new paired cohorts at the same full build path in both variants without altering existing submitted commands; large host receipt mirrors are gzip-compressed. |
| Run service-scoped TCP receive specializations beside a Native neighbour, retain official client metrics and drain socket callbacks before detach. | [nginx.py](../tools/eval/workloads/nginx.py) stages and runs nginx, Apache, Memcached and Unbound through the existing guest; [prepare.py](../experiments/usecases/uc1-specialized/nginx-http-20261128/prepare.py), [receive.h](../experiments/usecases/uc1-specialized/nginx-http-20261128/receive.h) and [guest-run.py](../experiments/usecases/uc1-specialized/nginx-http-20261128/guest-run.py) share component, template, metrics and teardown. DNS-over-TCP matches its immutable question while copying each transaction ID into a fresh reply, using official DNSperf beside wrk; unavailable DNS p99 remains unknown. |
| Run alternating final-image nginx/wrk, PostgreSQL/pgbench and Redis pairs from the existing application bundle; dry-run payload mapping and shell syntax without a guest, retain per-arm host load/vCPU scheduling, and capture post-boot guest meminfo with BPF stats enable status. | [applications.py](../tools/eval/workloads/applications.py), reusing [host_contention.py](../runtime/measure/host_contention.py) |
| Sample registered-program run counters in existing Python guest userspace, joining only unambiguous positive program names to definitions. Optional `--guest-loader-capture` reads the frozen bpftool/proc interfaces before/live/after withdrawal, with timestamps, errors and partial standalone state inputs; no coherence, complete reference inventory or admission policy is inferred. Optional named JIT inventories reuse BPF_PROG_GET_INFO and the frozen bpftool BTF decoder, mirror private-function addresses to serial before a panic, and retain raw buffers. Untimed release diagnostics use existing kprobe trace events with the frozen BTF field offset; optional callback observations join BTF-derived inode/work offsets, constructor returns and filtered workqueue events. Probe failures and missing joins remain explicit; this observer retains no BPF references. No program is loaded or refused by either observer. | [host_contention.py](../runtime/measure/host_contention.py); [applications.py](../tools/eval/workloads/applications.py) shares runtime/payload mapping across real workloads and correctness runners |
| Bind one already-prepared scheduling/timer version to cyclictest or the ROS2 controller manager, versus the same version shared machine-wide or by all measured workloads in one cgroup, reusing the kernel image and application executables. | [realtime/run.py](../tools/eval/workloads/realtime.py) `--loop-package`, `--loop-mode`; `--retain-loop-version` reuses the existing experiment controller's program-FD holder before exec in either scope and retains code until guest shutdown, with no kernel/loader change; actual package completeness, execution and realtime effect remain measured |
| Reuse the retained LTP guest's ltp/ files and kselftest gzip-cpio kst/ payload without rebuilding test executables; dry-run inputs, enable guest BPF stats and retain post-boot meminfo. | [LTP runner](../tools/eval/correctness/ltp.py) `--cases`; [kselftest runner](../tools/eval/correctness/kselftest.py) `--cases-archive` |
| Prepare a complete source subsystem's compiler-discovered roots and holders through the existing component producer; stream the catalog and preserve unbound/boot-only entries and compiler-native exceptions rather than selecting the largest single holder. | [prepare.py](../tools/eval/composition/prepare.py) passes inventory roots directly to `link-units --component-roots` before group materialization, retaining full source/owner relationships and root-scoped raw output. `--reader`/`--discover-only` support the finite comparison against retained whole-catalog selections; [report.py](../tools/eval/composition/report.py) compares every component field. `--build-reader` updates only that reader in its existing host build for the maintainer's November23 parallel-discovery task. For will case3,the maintainer cancelled job1400 using the obsolete November17 reader and rebuilt only the reader from34e829dea4 (one CXX object/one link,40s); identical replacement1530 uses the parallel45e8a21133/e6105123ae address-use scan. The old binary and partial discovery remain raw evidence in the recorded tree paths; image/Native are unchanged. The November23 extractor repair uses `--build-extractor` for only the host units binary; `--extractor-products capture/qualify` compares every retained passing output byte. Per-TU producer faults retain all member names and diagnostics while sibling TUs continue. `--repackage-component` reuses retained driver IR for the observed BTF declaration failure class, then uses the same packager, target binding and transaction writer. Unique operation VARs omitted from provider DATASEC records use the existing named lookup. `--build-packager` updates only this host metadata adapter; `--recover-output-aliases` reads successful retained emission records after the old compressed-alias copy fault and rebinds those objects through the existing target path, sharing entry-record construction with normal compilation; `--retain-runtime-package` copies the measured runtime inputs and rebases their map, retaining closed final IR by inode links before a new component version replaces the producer outputs; `--compress-records` uses the same parallel retained-output codec for closed experimental records/data disks, preserving bytes outside active inputs; `--catalog`, `--discovery-input`, `--reuse-baseline` still consume completed data; a root catalog covers its requested subsystem. Upstream splices restore subsequent source line numbers for generated initcall identities. `--releases` uses the widened per-file source pool and image-header syntax probes, joins every candidate unit before private-call composition, retains source diffs, and binds emitted KOperations/pools to the restored AOT image; the unroll variant remains a same-source control. Metadata-pack reports retain strict section/symbol differences and separately compare executable sections,BTF and runtime symbols with section names,so DWARF stripping is not counted as code change |
| Compare Native and compiled special instructions under the captured CPU alternatives and the bound replacement manifest, including canonical function names; annotate captured PCs with exact static instruction matches and conservative patch-record windows, preserving unknowns and the live-byte limitation. | [tools/aot/compare_bodies.py](../tools/aot/compare_bodies.py); the existing [addressing.py](../tools/eval/specialization/addressing.py) diagnoses symbolic operands and exports/executes scalar-load controls through the shared JIT and KVM guest, retaining original compiler output separately from explicitly coalesced in-place fixtures, and compares actual component JIT bodies from the same retained IR with symbolic-load allocation hints or the constant-division policy disabled/enabled.  [boot_bisect.py](../tools/aot/boot_bisect.py) also refreshes and boots an affected-unit subset through these same compiler/export/link modules, retaining parallel special-instruction and frame/call diagnostics before restoring the one full image; its smoke-only mode compares the installed image and Native without relinking.  The existing [prepare.py](../tools/aot/prepare.py) can combine retained independent component plans for a normal-load variant comparison without recompiling their source. |
| Build source-matched native and AOT images; `--pahole-binary` supplies the encoder to the existing child wrapper protocol | [tools/aot/build.py](../tools/aot/build.py) |
| Replace native sections during the normal image link | [tools/aot/ld.py](../tools/aot/ld.py) |
| Compare serial, concurrent guests and concurrent in-guest loads on retained rung inputs | [compare.py](../experiments/p-compiler/export-speed/compare.py) |
| Export verifier/JIT output for AOT linking, or census every normal-verifier entry without trusted retry or export, with forked load workers and ordered records | [runtime/aot/image_export.c](../runtime/aot/image_export.c) |
| Build retained userspace workload probes and data fixtures in the configuration tree | [runtime/measure/Makefile](../runtime/measure/Makefile); includes E1, the E7 scanner, and E4 fio/controller/ext4 inputs. |
| Run native/AOT workload comparisons | [tools/eval/whole_image/image_workloads.py](../tools/eval/whole_image/image_workloads.py) |
| Queue builds through Pueue, observe declared memory references and process memory, and retain completion receipts. Submission reads Pueue's durable state; completion reads one task's live metadata with zero log lines; daemon availability uses the group query. | [tools/jobs](../tools/jobs/) |
| Run the declared measurement pipeline, publish retained normal-load census results as build-time verification, and republish attempts under their saved configuration, with an explicit rung correction for known misfiling | [tools/eval/measure.py](../tools/eval/measure.py); consumes the measurement recipe produced by the make tree. Its shared image-input observer records size/mtime as evidence; resume keeps retained observations, while retained-only republication reads the old rows. |
| Serialize scope evaluation CSVs, keeping each report's existing empty-table and size-limit policy in its caller | [tools/common.py](../tools/common.py) `write_csv`; used by scope reports, snapshots, native/callx reports, module readiness and hint triage; saved/ready reports explicitly ignore extra fields, while other callers retain the default error; `scope_failures.write` retains its import alias |
| Serialize buffered CSV tables and row bytes before the caller's existing publication-size limit; direct writes keep their partial-file error behavior | [tools/common.py](../tools/common.py) `write_csv_stream`; used by `write_csv`, source dependency reports, module pagination, body/boot reports, export/census collectors, retained baselines and host/live observation tables; callers retain append/header decisions, tab delimiters, CRLF and extra-field policies; collectors retain header-before-row ordering and stream ownership |
| Partition report rows by serialized CSV bytes | [tools/common.py](../tools/common.py) `csv_batches`; module readiness retains eager validation and its 900,000-byte row budget, while source dependencies retain streaming publication and their 990,000-byte budget including the existing header estimate; final file limits and empty-input behavior stay in the callers |
| Read plain or gzip measurement inputs; component census, running coverage and regression-matrix adapters retain their byte, replacement-text and JSON decoding contracts | [tools/eval/measure.py](../tools/eval/measure.py) `read` |
| Project retained census option notes and account for non-verdict entries beside classified refusals, preserving original statuses, errno, worker termination and truncated diagnostics without loading or changing an admission policy | [tiers.py](../tools/eval/whole_image/tiers.py) `--census`, `--trusted-remainder` |
| Read denominator source origins, kernel git-history body changes, saved live failure classes, completed application/case observations and restored-image x86 call sites for the paper's host analyses; reuses the shared C spans, measurement rows and publication-outcome reader, without building or running a guest | [report.py](../experiments/measure/paper-host-analyses-20261122/report.py) |
| Stream gzip JSON-lines for scope readers and saved/ready/body-record inventories; projection, false-record handling, selection, duplicate handling and exception adaptation stay in the caller | [tools/common.py](../tools/common.py) `json_lines` |
| Decode gzip JSON for retained scope/kernel comparisons, hub reports, published-prefix/closure watchers and retained clock/regression/authority metadata; text-mode decoding stays distinct from binary JSON's UTF-16 support | [tools/common.py](../tools/common.py) `read_packed_json`; scope aliases keep their existing API and the ranker retains its `Pending` wrapper; byte-decoding callers explicitly use `binary=True` and keep their selection, completion and exception policies |
| Write compressed result data with caller-selected JSON ordering, raw-byte handling, parent creation and gzip timestamp; atomic replacement stays with the caller | [tools/common.py](../tools/common.py) `write_packed`; shared by scope records, body records, hub feedback, component census, watcher and interval follower |
| Run host commands while retaining caller-selected output, receipt and failure formats | [tools/common.py](../tools/common.py) `run_logged`; scope orchestration and runtime test builders share command lists, JSON/status envelopes and raw stream retention, keeping log-before-error choices explicit |
| Install pinned external kprog and dependencies with one shared host Rust compiler for its linker; prepare full upstream proof-link inputs and retry recorded errors with tracked upstream proof-input and theorem patches and instruction-family, UD2 metadata and CALL target-BTF bridge/body and symbolic-relocation tables and LEA address-model premise tables and conditional Linux bug-report flag/PC and fresh-scalar-choice algebra, compare MOV-GS/LEA bytes, LEA code-pointer relations and LEA signed-displacement boundary states, scalar-register widths/aliases/SP conversion against the actual C adapter with separate parallel observer processes, and captured userspace UD2 fault frames, associate each distinct model outcome with its actual record owners (including mixed accepted/refused forms), prepare distinct proof forms in a memory-bounded parallel pool, retain per-form errors and load every compiled form with optional guest load concurrency; load opcode and linked proof models with an optional proof-only raw-socket scalar-choice entry compatibility probe with an all-GPR scalar mode that supplies no native context capability, and check upstream ISA and translation-validation theorem imports from the experiment config’s current ordered patch set in parallel without claiming a whole-definition verdict | [kprog.py](../tools/eval/whole_image/kprog.py); sources stay in the shared store, builds in the persistent tree, evidence in raw; upstream historical results are not fetched. |
| Run focused normal-loader controls and whole-definition census batches selected from actual native instruction records or an entire historical refusal class; reuse prepared objects and the common census batching/checkpoints without changing compiled definitions. One local census command constructor serves instruction, literal-binding, field and refusal subsets, retaining each caller's load settings. Comparison, missing-definition and JIT-byte tables use the common CSV stream writer. Historical definitions absent from the current manifest stay explicit non-verdict rows. Saved verdicts can be collected without loading; the CSV control compares their rendering against an independent byte reference. The companion kops.mk retains shared inputs for these controls and delegates the requested cut-kernel boot to tools.kvm_guest using the unapproved-checks experiment config. | [controls.py](../verifier/tools/componentizer/effects/controls.py) |
| Compare retained census rows and full diagnostics; empty diagnostic tails print blank without changing normalization, transition buckets or counts. | [census_compare.py](../tools/eval/census_compare.py) |
| Split retained refusal diagnostics by operand mechanism and operation; JSON mechanism totals sum the existing CSV/Markdown operation groups. | [family_mechanisms.py](../verifier/tools/componentizer/effects/family_mechanisms.py) |
| Recover and project historical real-fix inputs, then replay normal admission without execution | [defect_pairs.py](../tools/eval/defect_pairs.py); uses the retained 103-pair manifest and the current persistent tree. The existing [update-stream package helper](../tools/eval/composition/packages.py) can repackage the recorded post-fix entry maps in parallel without recovery or compilation, retaining historical source baselines, missing roots and package errors. `--produce-missing-real-fixes` delegates only named post-fix translation units to the existing zero-fuzz source projection, configured Source proposal and package APIs, with two host workers; each result retains missing recipes, projection/frontend/emission failures and actual checkout identity without touching running package inputs. Its `--holder-files` data mode reuses the existing real-time version-holder payload. [run-live-apply.sh](../experiments/usecases/update-stream-20261124/run-live-apply.sh) accepts the retained real-fix stream; [real-fix-publication.sh](../experiments/usecases/update-stream-20261124/real-fix-publication.sh) uses the existing application controller hook, loader and approved independent program-reference holder, and records post-withdrawal IDs/FDs without changing any image or admission rule. The existing [stream report](../experiments/usecases/update-stream-20261124/report.py) also joins all79 retained fix commits/103 requested functions to actual transaction receipts, reports text/operations bindings separately from loaded bodies, and retains absent packages, normal refusals and post-withdrawal holder observations. Completed guest exports and publication receipts have separate totals; interrupted admission retains controller/worker exit codes and unknown verdicts. `--next-since` observes Linux filesystem completion events for the pending arm directories and batch receipts, then collects one growing table; it blocks on inotify rather than interval polling and adds no experiment or admission mechanism. The shared component preparation command accepts --component-roots to send exact producer targets to its existing discovery reader, alongside the unchanged subsystem-prefix mode; holder/inline observations precede any live schedule. --changed-component-members delegates to the existing Components.discover per-view needed-caller mode without filtering caller groups by target root names. An optional component-roots file is passed through in that mode too; an exhaustive IR/Native definition list selects existing compact reader rows without dropping caller groups.  `--replace-produced-components` substitutes named emitted components in retained complete version entry maps through the same `image.prepare`,preserving every other entry and reporting decoded input/storage estimates without compilation. |
| Selected upstream memory-safety fix pairs on the frozen image | [produce.py](../experiments/usecases/uc2-agent-self-change/memory-safety-fixes-20261127/produce.py) sends fixed CSV before/after overlays through the existing source proposal and package APIs; --pairs selects the real preflight without repeating it. Pinned upstream patches, explicit-direction projections, failures and ordinary admission remain distinct; no image build or unsafe execution. |
| Inventory already-compiled old/new real-fix object plans without entering git recovery, projection or compilation; retain all103 requested pairs and unknown missing halves. `--retain-to` copies objects/maps and referenced loader data in parallel into raw/, rebasing maps without copying sources; `--retained-root` inventories the independent copy; `--loads-out` batches producer variants through `combine_load_files`, which joins maps without re-emitting object/BTF bytes. | [defect_pairs.py](../tools/eval/defect_pairs.py) `--retained-plan`, `--report-retained` joins every requested version slot to normal-load diagnostics while retaining translation-unit variants and missing outcomes; [prepare.py](../tools/aot/prepare.py) |
| Generate function results from TEST/MEASURE receipts and use-case summaries from committed experiment records; scope explicit event-journal context without mutating the process environment, with compatibility confined to legacy saved-command children. Runner checkout identity is distinct from attempt-local source observations and image build evidence | [tools/eval/function_table.py](../tools/eval/function_table.py), [tools/eval/function_receipts.py](../tools/eval/function_receipts.py) |
| Prepare shared-state and execution-context fixtures for a matching native guest | [contract_guest.py](../verifier/runtime/tests/contract_guest.py) selects the build tree. [prepare_contract_module.sh](../verifier/runtime/tests/prepare_contract_module.sh) builds both fixture modules against its exported symbols. |
| Build QEMU commands, transport guest inputs and collect KVM output | [tools/kvm_guest/](../tools/kvm_guest/), with shared commands in `command.py` |
| Generate the BTF publication module and selected Source from the persistent configuration tree; scope its encoder environment to the two Kbuild children | [prepare.py](../tools/eval/module_storage.py) |
| Run the finite readonly-import qualification | [experiments/aot/liveaot/current-rungs/qualify_readonly.py](../experiments/aot/liveaot/current-rungs/qualify_readonly.py) |
| Qualify the complete projected-formal class on a finite AOT image | [experiments/aot/liveaot/current-rungs/qualify_projected_formals.py](../experiments/aot/liveaot/current-rungs/qualify_projected_formals.py) |

Standalone verifier work is indexed by [verifier/README.md](../verifier/README.md); its fixture input/tool choices use the shared case-config reader without connecting a verifier check to the image pipeline. The source-module rows below describe the files present under `tools/` and `runtime/`.

## Commands and build

| Module | Path | Responsibility |
|---|---|---|
| Compiler command | `tools/compiler.py` | Dispatch the compiler's existing area commands. |
| Runtime command | `tools/rt.py` | Expose component loading, linking, native source versions and compatibility operations. |
| Evaluation command | `tools/eval/__main__.py`, `tools/eval/commands.py` | Dispatch evaluation to the shared compiler, runtime and guest libraries. |
| Common host operations | `tools/common.py` | Shared logs, compressed result writes, worker maps and file locks; `quiet_main` owns the explicitly requested timed-cohort marker and removes it on exit. Record per-unit compiler peaks, use their median for new units, and admit weighted concurrent units within host/job memory budgets. |
| Build and test entry points | `Makefile`, `conftest.py`, `pytest.ini` | One make test entry and pytest configuration for all live roots; archived code is excluded. The retired [component-frame fixture](../archive/tests/component-provider-oracle/README.md) remains archived with its source after its standalone runner was removed. |
| Persistent edit loop | `tools/aot/tree.mk`, `tree.py`, `units.mk`, `lower_unit.py` | Alias the sole kernel submodule; select a retained image's kernel after its restoration marker; use Kbuild and the same unit pipeline for make and bounded parallel diagnostic cohorts, with parallelism bounded by available memory. |
| Formal model | `formal/`; `Core/Transfer.lean`, `Core/X86Program.lean`, `Core/X86Immediate.lean`, `Core/X86Control.lean`, `Core/X86Load.lean`, `Core/X86Store.lean`, `Core/NativeCells.lean`, `Core/ScheduledSelection.lean`, `Core/ThreadScheduling.lean`, `Core/InterleavedCalls.lean`, `Instances/EBPFOS/InterleavedCalls.lean`, `Instances/EBPFOS/NativeRefinement.lean`, `Instances/EBPFOS/ImmediateJIT.lean`, `Instances/EBPFOS/ExitJIT.lean`, `Instances/EBPFOS/NativeFrameJIT.lean`, `Instances/EBPFOS/TypedFields.lean`, `Instances/EBPFOS/BufferedStores.lean`, `Instances/EBPFOS/FieldProgram.lean`, `Instances/EBPFOS/FieldJIT.lean` | Lean models/source instances for typed fields/calls, allocator roots, captured choices, TSO regions/publication, saved ABI frames and logical-thread scheduling. Shared fetched-byte x86 codecs, finite aligned cells and existing TSO queues connect decoded LOAD/STORE effects, forwarding/commit and conditional pointer certificates. The existing TSORegions lens now embeds finite memory/queues into Nat-indexed typed cells with explicit scalar padding; source STORE actions derive both live/fixed selector steps and finite shared type preservation. Fetched LOADs derive full source-register updates, original field/selector steps, saved thread contexts and captured migration while preserving physical CPU FIFOs. STORE scheduling and migration compose with original silent flush executions over any old finite FIFO prefix, retaining the issued value, captured metadata and typed states. Mixed field programs derive every fetch from one initial contiguous image and code/data separation. Original buffered/write guarantees protect code bytes under arbitrary modeled TSO environment interleavings. CPU-indexed native contexts share ONE physical FIFO machine; arbitrary CPUs execute field instructions with finite/infinite whole source register/control/shared-state refinement, per-CPU byte positions and typed states under explicit image/writer/address assumptions. Context migration reuses the existing scheduler swap while physical queues remain fixed; logical-thread continuations and finite/infinite captured live/fixed traces follow the same whole native execution with unchanged captured metadata. FieldJIT reuses the shared codec for source signed16 disp8/disp32 selection; original raw79/7b certificates derive native address/writer facts and erase into those globally scheduled proofs. Ordinary/native-frame returns and explicit finite native/eBPF retirement bridges remain separate from uninstantiated real LLVM/JIT/hardware contracts. Its design and paper have their own owners. |

[`SafeFrames.lean`](../formal/Instances/EBPFOS/SafeFrames.lean) proves
that a callee preserves borrowed tokens and returns without local lock,
RCU or reference leaks under the B2 balance check.

[`SafeCalls.lean`](../formal/Instances/EBPFOS/SafeCalls.lean) connects resolved
call targets and kernel permissions to the existing context and return-stack
proofs in `Core/ContextTyping.lean`.

[`SafeWarnings.lean`](../formal/Instances/EBPFOS/SafeWarnings.lean) checks
returning warning requests against the running image and relates a normal
return to the verified continuation and protected heap cells.

[`SafeSleep.lean`](../formal/Instances/EBPFOS/SafeSleep.lean) derives B1
sleepability from resident contracts and checks transitive calls against
the caller's current context.

The existing `formal/Instances/EBPFOS/Scalar.lean` also owns the bpfel eight-byte
instruction codec and whole-source-image split/fetch proofs. The existing
`FieldJIT.lean` adds source byte cursors to its proof instrumentation, erases
them to the same native machine, and derives their relation to actual saved
logical-thread PCs through original data steps, context migration and infinite
captured executions. Initial LLVM/ELF/native image binding remains explicit.

[`SafeFields.lean`](../formal/Instances/EBPFOS/SafeFields.lean) connects
per-call buffer checks and operator grants to the byte effects of the
certified field reader and writer.
[`Operations.lean`](../formal/Instances/EBPFOS/Operations.lean) links
single-entry map updates and enumeration to the method contracts
that must hold between writes.

`Core/X86Control.lean` supplies direct e8rel32 bytes; the existing physical
`Core/X86Store.lean` relation includes CALL's original FIFO store and RET's
forwarded stack read. Its immediate and flushed return proofs preserve actual
native registers. Existing EBPFOS call instances bind fetched source CALLs,
typed saved frames, native target and pushed return word before the prologue;
private-stack representation and the complete global call bridge remain open.

[`SafePoll.lean`](../formal/Instances/EBPFOS/SafePoll.lean) checks the
instruction images of counted and plain flag polls and separates counter
bounds from resident producer progress assumptions.

`Core/X86TSO.lean` proves own-head flush/read preservation on the original FIFO.
`Core/NativeCells.lean` carries other-CPU pending-writer isolation through all
original TSO events while permitting arbitrary old owner writes, then derives
publication from actual existing fence/locked-exchange events. `X86Store.lean`
uses those proofs for finite/infinite callee return-slot protection and RET on
any CPU after actual publication and a protected suffix. The original EBPFOS
typed EXIT/frame boundary uses the derived physical return word; source body,
private frame and real context/synchronization bindings remain explicit.
The existing control codec also covers64-bit register COPY and register PUSH.
`X86Store.NativeStep` composes original physical effects with fetched COPY;
one initial ordinary frame-header image derives PUSH RBP/COPY RBP,RSP fetches,
the saved word and new frame pointer. Existing EBPFOS interleaved-call proofs
represent actual frame metadata as original typed environment stores, then
derive the original source CALL with matching ALL-cell shared memory, complete
mapped registers/new R10 and saved frame. Full entry prelude, local-stack memory
and global captured call/return integration remain explicit obligations.
Original scheduler commit/view proofs now lift this real header into its saved
logical thread, then an existing background metadata step and selected capture
CALL action. Both live/fixed histories retain exact queued/root/lease records;
the owner's new R10, saved frame and actual component code agree. Existing
capture-history proofs also bind native header entry after arbitrary modeled
rule/queue/migration history to its immutable origin's provider. Native prefix,
local-stack layout and full global CALL/RET correspondence remain separate.

[`SafeEntry.lean`](../formal/Instances/EBPFOS/SafeEntry.lean) relates
subsystem callback types and signed pointer ranges to the byte bounds
of loads from the original argument object.

[`EntryStores.lean`](../formal/Instances/EBPFOS/EntryStores.lean) checks
the same entry bounds for word stores and ties each store to a named
field grant and the writing subprogram's request.

`formal/Instances/EBPFOS/FrameGlobal.lean` joins the actual captured header to
the existing `X86Program.Global` and its finite/infinite all-CPU field/TSO/
migration histories. It derives full relatedness and readiness from initial
images and actual effects. Core fixed-region protection retains arbitrary raw
dormant caller/return byte windows independently of active remaining lists;
compiled-image coverage and every writer rely remain explicit. No additional
native machine, interpreter, scheduler or runtime check is installed.
The existing physical `X86Store.Step` now includes fetched LEAVE, using the
original control semantics and the actual CPU-forwarded saved-RBP read.
CALL/header stores establish both saved-RBP and return-PC values in the same
FIFO; finite/infinite `NativeStep` histories preserve them under explicit
other-CPU isolation and writer relies, including COPY idles. The actual two-byte
LEAVE/RET epilogue restores caller RBP/RSP/PC, also on another CPU after an
existing completed fence and protected suffix. Exit frame-pointer binding,
opcode images and real native context restoration remain explicit.
`FrameGlobal` now reconstructs the caller segment and its logical continuation
from the actual saved source frame at the physical LEAVE/RET endpoint. Initial
fixed-code images and the original physical body derive caller readiness,
epilogue fetches and both saved words; the original scheduler commit gives the
whole source relation. Both captured modes retain exact task/queue/root/lease
records. The older conditional return theorem names the R6..R9 ABI condition;
the ordinary physical save/restore composition below discharges it. Local-stack
RAM and full real compiler/context-switch binding remain open.
`formal/Core/X86Saved.lean` adds generic saved-slot proofs over the EXISTING
X86Program STORE/LOAD lists, run/trace and fetched-step theorem. It derives
FIFO saved values, finite/infinite retention and physical restoration, and
frames unused registers from actual field instruction destinations.
The paper-facing concurrent composition is `formal/Core/PaperClaims.lean`.
The manually invoked `verifier/tools/componentizer/effects/obligations.py`
reports changed-version shared effects, synchronization, old-state acceptance
and requested verifier policy. It reuses the existing LLVM reader,
`verifier.runtime.link.compatibility_batch.SourceBatches` captures and C++
effect comparator; no product pipeline calls it. Its standalone source-pair
controls are `test_obligations.py` in the same directory. Published input
inventory and reports are in `experiments/obligations/`.
Its one state contains the existing ScheduledSelection tasks/resource and
SwitchMachine controller. Work retains the original scheduler/TSO effects;
prepared publication updates the same bindings and subsequent selector rule
together. Four top-level claim theorems prove captured configuration
consistency, exact scope TSO observations, shared-only cross-scope effects and
atomic reversible switching. Static/mixed-trust footprints, initial state,
actual history and rollback retention/preparation are named premises. The
four-row `formal/mapping.md` table is the paper's single claim mapping;
production compiler/JIT/loader/verifier/context-switch/cache correctness is
outside these model proofs.
`X86Load.Displacement.ofInt/ofInt_value` share the original disp8/disp32
encoder choice between signed source fields and native frame saves.
`NativeFrameJIT.compactSlots/compact_slots_indexed` derive the selected-slot
decrement recurrence's rank formula. `calleeDisplacements`, its form/value
lemmas and `compact_callee_slots` bind computed displacements to the old slot
API. `roundUp8/round_up_eight` prove the pinned unsigned32 mask/or/add roundup,
including zero. `emitFrameSlots/emit_frame_slots_loop` cover the original
selected-only signed32 decrement and skip branches; `emitter_callee_slots`
and `emitted_slots_eq` derive the existing displacement/slot representation.
Public `slots_saved` and `source_frame_execution` now use those emitted slots
and derive `meaning`; they supply only the explicit signed32 frame bound,
saved words and, for execution, fetched code/header words. The generic
meaning-based proof is private. Actual C frontend/emission, extraction, byte
images and frame memory remain separate contracts.
`NativeFrameJIT.physical_callee_execution` instantiates every used-mask in the
existing compact slot order, deriving R6..R9 from actual STORE/body/LOAD
execution. The caller prefix supplies their initial bits. Ordinary incoming-RBP
slots, images, alias/value consistency and writer/unused-destination evidence
remain explicit. `FrameGlobal.captured_saved_return` now joins the entire actual
restore LOAD/LEAVE/RET fragment to source EXIT from relatedness BEFORE native
restoration. Its same-global caller relation/readiness and both captured modes
follow from derived saved words/registers; no expected R6..R9 post-values or
post-LOAD source relation is supplied. Realignment, actual JIT emission and
local-stack RAM remain open.
Original source environment lifting now covers entire physical metadata histories,
including CALL/header/callee-save words, while retaining all saved contexts and
owners. `FrameGlobal.captured_prologue` constructs both captured source histories
from before native CALL, derives whole entry relatedness/readiness, then composes
ANY original all-CPU field/TSO/migration body. Logical saved frames and exact
capture metadata persist; reaching an empty field segment derives the source
continuation. Native CALL entry and field-body addresses are separate named
bindings. Prefix instructions form the supplied straight-line fetched sequence;
arbitrary concurrency is covered in the subsequent body.
`formal/Instances/EBPFOS/FrameRoundTrip.lean` now composes that constructed
source history with actual restore/LEAVE/RET. Its ordinary roundtrip permits
all CPU field/TSO interleavings while the called context stays on its CPU.
Projection, instruction-annotation erasure and observer-preserving DATA-view
refresh connect the same global body to the local physical proof. Source/native
return PCs, caller continuation/frames, whole relatedness/readiness and exact
capture metadata follow without post-body source/register oracles. Real native
context-switch implementation, real prologue extensions and full compiler
binding remain explicitly open.
CALL, header/save, body, restore LOAD, LEAVE/RET and caller-continuation
fetches now derive from one finite pre-CALL native byte image, three static
`Bytes.Window` layout facts (CALL, continuous callee, caller continuation)
and the artifact's ordinary no-wrap extent. `NativeFrameJIT.frameBytes`
concatenates the existing header/save/body/restore/return codecs;
`frame_windows` and the generic byte-window split proofs derive all five
callee windows and their PCs. `FrameGlobal.prologue_pc` derives the actual
post-save PC from CALL/header/run effects. Both roundtrips supply only the
static body-address/encoding-length binding rather than a post-prefix PC fact.
`Bytes.Image` is shared by the existing Scalar and X86Program image APIs;
`image_window/window_end`, `X86Immediate.artifact_fetched` and
`X86Program.artifact_image` derive all initial fetches and individual field
Fits. The migrating epilogue additionally uses original protected bytes to
move the same initial fetch to the destination CPU. Layout agreements and
actual LLVM/JIT emission/loading correspondence remain explicit obligations.
`X86Store.protected_header_image` transports the header in the original FIFO
byte view. `FrameGlobal.prologue_initial_images` obtains CALL/PUSH code-region
separation from the existing prefix writer rely, then derives the post-CALL
header and post-header save images without assuming those fetches. Both
roundtrip theorems use it; code-region coverage remains an explicit static
interface. `X86Store.header_separate_of_code_region` and
`X86Program.separated_of_code_region` derive header/save separation from the
same coverage and writer rely. `X86Program.trace_store_event` supplies each
save STORE's membership in the actual prefix independently of its fetch, so
neither roundtrip takes a separate header/save separation premise. The generic
`Core.X86Program.global_completed_pc` determines the restore start from the
same completed all-CPU body; no body-end code image or supplied end PC is used.
Inactive restore/epilogue byte coverage remains an explicit static premise.
Migration traces now identify the destination of each existing control context
through `X86Program.contextCPU/destination`; physical FIFO owners stay fixed.
`X86Saved.scheduled_unwritten_execution` frames registers on that transported
context. Its `published_saved/restore` compose actual save stores, original
owner publication and arbitrary physical suffixes with fetched destination
loads. `NativeFrameJIT.scheduled_callee_execution` derives all four R6–R9
values over actual all-CPU/migration bodies, framing unused registers from
initial instruction destinations. `FieldProgram.matched_context_execution`
and `matched_destination` bind the same route to the source logical owner;
`FrameGlobal.captured_prologue` exposes it for captured calls. General
`X86Store.call_frame_memory_published_return` accepts the same projected
physical history for both saved header words. The original local native
corollary reuses it. `X86Store.call_frame_memory_published_slots` exposes both
derived words for all readers and owns that publication proof.
`FrameGlobal.captured_migrating_return` now joins those header words and the
callee restore to source EXIT from pre-LOAD relatedness.
`FrameRoundTrip.captured_migrating_roundtrip` constructs the complete source
history from before CALL, through actual all-CPU/migration bodies and the
original owner fence, to destination-CPU return. Initial images and derived
code/PC preservation supply return fetches. Actual native prefix and suffix
remain separate, with one identical projected physical TSO history between
them. Concrete context-switch code, emitted compiler/JIT images and extended
prologue/private-stack/hardware correspondence remain explicit obligations.
Raw source CALL/EXIT boundaries now use the existing `Scalar.instructionAt`
decoder and fetched-byte proofs in `TypedCalls`/`InterleavedCalls`.
`ThreadScheduling.commit_native` identifies the exact committed ABI state.
`FieldProgram.matched_position_execution` retains each logical thread's source
PC plus remaining code length through the same matched migrations and data
events. `FrameGlobal.captured_prologue` exposes source body segments and that
position invariant. `captured_migrating_roundtrip` takes one whole source
`Scalar.Image`, valid instruction records and indexed CALL/EXIT layout facts.
`image_fetched_index/image_decoded_index` derive actual indexed source bytes
and decoder results. Initial all-CPU field windows remain explicit static
coverage. `FieldJIT.ImageWindow` and its preservation lemmas prove every
reachable remaining field head stays inside the finite image. The roundtrip
returns those prefix fetches, the derived EXIT location, exact matched source
segments and decoded boundary effects. Its body reuses `FieldJIT.ByteStep` on
that same source image. `FieldJIT.byte_context_extent` and `byte_execution_positions` derive
finite-history cursor/source-PC correspondence for every CPU, using the
generic context-route inverse. The old `positionCPU` name aliases that route.
Initial cursor positions derive from the captured prologue's source entry
PCs. Field address/type-writer facts derive from existing byte-indexed field
certificates; all environment/code/slot relies remain explicit. This concrete
field fragment now covers aligned 64-bit accesses with the full signed-16-bit
offset range. `TypedFields.SignedLoadCertificate/SignedStoreCertificate` bind
raw operands and modular 64-bit effective addresses to the original field
contracts. `FieldJIT.load16/store16` share the original JIT displacement
encoding and supply the two certificate/byte-step constructors. Old positive
creation APIs specialize them. Other instruction forms, actual verifier/JIT/
compiler output and real context-switch code remain separate obligations.

[`SafeResults.lean`](../formal/Instances/EBPFOS/SafeResults.lean) checks
read-only byte results across local calls. It traces returned slices to
their storage, bounds their lifetime and size at each hop, and connects
an aligned read to the existing word reader. For forwarded stack results
it checks the original frame, signed offset and complete argument spills.
It also checks nullable typed bases and the two physical record words
independently.

## Compiler

`tools/componentizer/` owns the compiler implementation. `driver.py` reads the
area `commands.json` files; Python libraries and compiler passes stay directly
usable. Extend the existing area rather than copying a pipeline into an
experiment. The [compiler README](../tools/componentizer/README.md) documents
the command interface. Safe loose-file moves and retained live dependencies are
listed in [the REORG inventory](../archive/experiments/reorg-20261103/componentizer-files.csv).

| Module | Path under `tools/componentizer/` | Responsibility |
|---|---|---|
| Driver and shared interfaces | `driver.py`, root headers and Python modules | Command discovery, shared compiler data and pass interfaces. |
| ABI | `abi/` | Preserve source calls, argument/result conventions and frame interfaces, including variadic calls, discarded results and native constant-formal interfaces. |
| BTF | `btf/` | Read, construct and reconcile type metadata and compiler containers; own source-return, debug/object-layout, array-segment and BTF storage-layout interfaces, BTF build recipes and recovery notes. |
| Change analysis | `changes/` | Compare source effects and describe changed implementations. |
| Component link preparation | `component_link/` | Build component ELF inputs, preserve compiler-local function identities and retain original native entry records. |
| Composition | `compose/` | Assemble component members and their dependency/closure information. |
| Discovery | `discovery/` | Discover source functions, operations-table owners, holders and component relationships; own the shared binding-domain interface. |
| Effects and resources | `effects/` | Derive source state transitions, resource obligations and contracts. |
| Idiom analysis | `idioms/` | Discover and lower generic source/machine idioms and field writes. |
| Imports | `imports/` | Describe and prepare native/BPF import semantics. |
| Indirect bindings | `indirect/` | Discover typed indirect targets and binding information. |
| Link compatibility | `link_compat/` | Check source, type and component compatibility before linking. |
| Migration | `migrate/` | Discover owned objects and layout users; prepare in-place layout transactions. |
| Native source integration | `native_set/` | Export native source bodies, records, registers and imports; own program/side-storage roles, scalar storage-expression interfaces and opt-in diagnostic direct-native BTF contracts. |
| Planning | `plan/` | Construct component and source preparation plans. |
| Verification scope | `scope/` | Derive typed argument, context and verifier-scope metadata. |
| Sections and bindings | `sections/` | Preserve source section roles, inherited section metadata, boot lifetimes and native bindings; own the shared native-section interface. |
| Whole-source compilation | `whole_kernel/` | Extract and compile source definitions through the shared passes; retain explicit backend outcomes. |
| Compiler fixtures | `fixtures/` | Input fixtures used by the compiler controls. |
| Compiler controls | `tests/` and adjacent `test_*` files | Focused controls for these same compiler modules. |

## Image and runtime

The [runtime interface](../runtime/README.md) is `runtime.link.api`, exposed by
`tools/rt.py`. Image builds and live replacements share `runtime/link/pipeline.py`
and `image.py`; verifier-first loading, trusted retry and upstream JIT use the
same C loader. See the [AOT interface](../tools/aot/README.md) for the handoff
from source compilation to native-section replacement.

| Module | Path | Responsibility |
|---|---|---|
| AOT configuration and native builds | `tools/aot/tree.mk`, `tree.py`, `rung.py`, `build.py` | Reuse config and Native products by kernel/config/compiler inputs across requests; build from the project's sole kernel submodule; normalize source/build debug roots and build timestamps; serialize links in the shared Kbuild folder; retain matching Native/source inputs. |
| AOT image link | `tools/aot/link.py`, `ld.py`, `place_sections.py`, `native_sections.py` | Substitute emitted function sections through the ordinary kernel image link. |
| AOT compiler support | Remaining `tools/aot/` passes and utilities, including `extract_units.py` | Prepare constants, function sections, patch/unwind records and import diagnostics; extract stable Source units with the common worker budget and merge only each module's actual current shard partition. A Source-extraction writer lock covers shared staging, stable IDs and index publication; unit workers remain parallel and equal staging outputs are retained. |
| AOT export runtime | `runtime/aot/` | Build-time loader/JIT export, runtime capture and native execution controls. |
| Component API | `runtime/link/api.py`, `components.py`, `component_version.py` | Catalogs, component versions and entry-link lifecycle. |
| Shared compile/load pipeline | `runtime/link/pipeline.py`, `image.py`, `image_link.c`, `tools/eval/whole_image/component_replay.py` | Compiler commands and one image preparer for direct/replayed transactions; verifier-first loading and trusted retry. |
| Link compatibility and context | Remaining `runtime/link/` modules | Source/type contracts, imports, binding domains, migration and restoration. |
| Link host support | `runtime/link/host/` | Host-side support for the shared link implementation. |
| Native versions | `runtime/native/` | Build whole-source native versions, source imports and entry preparation. |
| Workload observations | `runtime/measure/` | Native observations, workload controls and CSV handling. Finished-experiment execution and preparation scripts live beside their reports in `archive/experiments/v-linking/` and `archive/experiments/u-imports/`. |
| Runtime controls | `runtime/tests/` | Host fixtures and real KVM function checks for existing links, rules and object ownership; AOT section, constant-pool and source-import fixtures live with `test_section_metadata_kvm.py`. The common PLT probe/controller covers per-thread versions, default non-task execution, held-call retirement, paired syscall/fork/function costs, mapping observations, process/file operations selection and tracing coexistence. PLT worker-context observations reuse these fixtures and `runtime/tests/Kbuild`; the dated experiment runner prepares the small image, paired worker/dispatch boots and process/file/request FSYNC controls; the same runner extracts per-boot costs, captured stub disassembly and composite binding reuse. |

## Evaluation, guests and kernel

| Module | Path | Responsibility |
|---|---|---|
| Evaluation operations | `tools/eval/` | Evaluation subcommands and their existing libraries. The measuring workstream owns `measure`. |
| Whole-image evaluation | `tools/eval/whole_image/` | Coordinate compiler/load outcomes, source cohorts, workload comparisons, retained results and publication. |
| Evaluation baselines | `tools/eval/baselines/` | Native and other baseline workloads used by evaluation. |
| Guest transport | `tools/kvm_guest/` | Shared guest execution, input streaming from the serial-named read-only virtio disk, console transport and owned process cleanup. |
| Upstream kernel implementation | `kernel/kernel/ebpfos/`, upstream verifier/JIT/libbpf locations in `kernel/` | Kernel-side entry replacement and the actual verifier, JIT and BPF interfaces. Ordinary CALL and MOV-store exception metadata stays in the core verifier/fixups/x86 JIT; neither uses a multi-instruction or zero-byte KOperation descriptor. REP MOVSB/MOVSQ descriptors emit one instruction with fixed RDI/RSI/RCX inputs; their post-effect exception metadata retains partial progress. Native prototypes and global summaries share one result stack-word state transfer in verifier.c without synthetic access checks. The submodule is pinned. |
| Compiler integration tests | `tests/compiler/` | `conftest.py` collects existing LLVM RUN/FileCheck specifications as pytest items and passes the shared case config (`--guest-config`, with `--compiler-config` as an alias) into their lit format configuration. `%compiler_case` invokes the existing `run_case.py` adapter with an explicit config path; fixtures and helper arguments keep existing semantics. `btf.py` owns test storage extents. |
| Function behavior fixtures | Other directories in `tests/` | Existing layout, task, pointer, object, file, socket and operation behavior checks. |

## Where a change is checked

The standing TEST workstream selects checks; exact names and the shared
`function_check` marker are in [testing.md](testing.md).

| Needed behavior | Modules affecting its function check |
|---|---|
| Compile per rung | Compiler driver, `whole_kernel/`, extraction/lowering passes and `runtime/link/pipeline.py`. |
| Verification | Upstream verifier/JIT/libbpf, `scope/`, context contracts and component preparation. |
| AOT boot and full-image link | `tools/aot/`, source section metadata, ordinary Kbuild link and image workloads. |
| Runtime entry path | `runtime/link/image.py`, pipeline, loader and upstream entry replacement. |
| Replacement and rollback | Component API, migration/epoch modules, upstream publication, restoration and retirement. |
| Per-scope versions | Binding discovery, runtime binding clients and upstream rule/view mappings. |
| Performance baseline | Image workloads, guest timing and low-level workload controls. |

Current experiment inputs remain at their configured `/workspaces` paths.
Active archive stay at the top of `archive/`; finished reports that
have no current readers are under `archive/experiments/`. See the
[experiment directory](../experiments/README.md) for retained paths. Module directories under
`tools/` and `runtime/` stay in place; safe loose interfaces are grouped within
their existing owning modules. Proposed later directory moves are in
[the reorganization proposal](../archive/experiments/reorg-20261103/code-moves.md).

## Module lookup by job

Each row names an existing source module. Search the job, data type, pass name or entry point before adding an implementation. Controls and fixture modules are listed beside their owning area; the task index above gives the starting points.


### runtime/aot

| Job | Module |
|---|---|
| Exercise trusted CFG structure with raw instructions, before compiler DCE. | [cfg_control.c](../runtime/aot/cfg_control.c) |
| Compare live program results before and after JIT export | [live_export.c](../verifier/runtime/aot/live_export.c) runs the socket and symbol fixtures in the guest. |
| Run the image's own verifier/fixups and x86 JIT in the build guest. | [export.c](../runtime/aot/export.c) |
| Provide export compiler interfaces; entry points `aot_prog_info`, `aot_dump_export_failure`, `aot_export_fd`. | [export.h](../runtime/aot/export.h) |
| CSV quoting preserves multiline verifier text without parsing it in C. Keep diagnostic artifacts quarantined even without the parameter sysfs view. | [image_export.c](../runtime/aot/image_export.c) |
| Exercise the export worker pool with actual process loss: a freed slot is reused, an image-path loss takes the trusted tier, a verify-only loss is retried, and more losses than slots still states every planned entry. | [test_image_export_workers.c](../runtime/aot/test_image_export_workers.c) |
| Provide native result control.bpf implementation; entry points `native_result_case`. | [native_result_control.bpf.c](../runtime/aot/native_result_control.bpf.c) |
| Use production verifier-first loading and compiler frame records. | [native_result_control.c](../runtime/aot/native_result_control.c) |
| Provide native result control compiler interfaces; entry points `native_result_case`. | [native_result_control.h](../runtime/aot/native_result_control.h) |
| Exercise native module patchers on actual A1 objects. Test module only. The native alternatives patcher replaced the entry NOP with LFENCE. | [patch_probe.c](../runtime/aot/patch_probe.c) |
| Provide smoke.bpf implementation; entry points `smoke`, `numeric`, `data_reference`. | [smoke.bpf.c](../runtime/aot/smoke.bpf.c) |
| Link and execute the actual exported JIT objects with native ABI providers. | [source_extern_aot_control.c](../runtime/aot/source_extern_aot_control.c) |
| Provide source extern control.bpf implementation; entry points `copy_case`, `address_case`, `function_address_case`. | [source_extern_control.bpf.c](../runtime/aot/source_extern_control.bpf.c) |
| Both source entries have no stack objects or BPF callees. | [source_extern_control.c](../runtime/aot/source_extern_control.c) |
| Helper fixups introduce addresses even without a source .ksyms operand. | [symbols.bpf.c](../runtime/aot/symbols.bpf.c) |
| Provide varargs fixture implementation. | [varargs_fixture.c](../runtime/aot/varargs_fixture.c) |
| Provide vdso control implementation; entry points `main`. | [vdso_control.c](../runtime/aot/vdso_control.c) |

### runtime/link

| Job | Module |
|---|---|
| Component catalog, BPF versions, native exceptions and entry links. | [api.py](../runtime/link/api.py) |
| Classify opened BTF providers and query exact source-function JIT locations for off-path execution observations. | [btf_slots.h](../runtime/link/btf_slots.h) |
| Create cgroup selection programs and link them through the existing kernel-rule interface. | [cgroup_rule.c](../runtime/link/cgroup_rule.c) |
| Expose cgroup rule program construction and creation. | [cgroup_rule.h](../runtime/link/cgroup_rule.h) |
| Borrow entry fds from distinct component objects for one cold transaction. | [component_epoch.h](../runtime/link/component_epoch.h) |
| Open, prepare and close component versions, their callable programs, source metadata and side fields. | [component_version.c](../runtime/link/component_version.c) |
| NULL target declares a table-only callable entry, with no native text patch. | [component_version.h](../runtime/link/component_version.h) |
| Component BPF objects, global entry links and verified selection rules. | [component_version.py](../runtime/link/component_version.py) |
| Read the compiler's component catalog and report image-derived closure, entry and import sizes; `tools.aot.tree components` discovers global and task-view catalogs from the persistent Native tree. `from_entries` recovers represented holder members and bindings from saved producer entries, without claiming full-image rediscovery. `with_source_storage` groups holders that use a new Source allocation into one object/data instance, using compiler-emitted storage facts and the retained producer index. | [components.py](../runtime/link/components.py) |
| The entry-link API uses the normal BPF command and object namespace. | [entry_bpf.c](../runtime/link/entry_bpf.c) |
| The section retains the source member even when its native name changes. Kernel UAPI from the same source as the running entry-link implementation. | [entry_bpf.h](../runtime/link/entry_bpf.h) |
| Capture enumerated owned storage, spans and frame populations for layout epochs. | [epoch_capture.h](../runtime/link/epoch_capture.h) |
| A generic bounded population callback; field conversion is linked from BTF. | [epoch_population.bpf.c](../runtime/link/epoch_population.bpf.c) |
| Describe owned object populations used by epoch capture and migration. | [epoch_population.h](../runtime/link/epoch_population.h) |
| Population snapshot/commit/restore, preserved ranges and owner-bound generation state across rollback/reapply. | [epoch_snapshot.h](../runtime/link/epoch_snapshot.h) |
| Prepare one entry-link transaction from compiler-produced BPF objects. | [image.py](../runtime/link/image.py) |
| Run the existing shared compiler contract recipe before component entry packaging when explicitly selected by the Python `contracts` argument, source config's `contracts` field or image CLI's `--contracts`; child compiler environments retain their own ABI. | [image_contracts.py](../runtime/link/image_contracts.py), [image.py](../runtime/link/image.py), [image_source.py](../runtime/link/image_source.py) |
| Publish global, cgroup or process-tree transactions through the shared image binder, relocate retained KOperation names and embedded ID fields against the running image BTF, and optionally record JIT locations, publication/detach durations and post-release program-ID reachability. | [image_link.c](../runtime/link/image_link.c). The explicit item24 `--load-verified-tiers` experiment mode requests stock-verifier loads for manifest verified entries, retaining existing trusted retry and actual execution-tier receipts; ordinary publication remains trusted. |
| List every native source member and its reason in a prepared image. | [image_native.py](../runtime/link/image_native.py) |
| Recompile a source failure class and prepare the complete image transaction. | [image_rebuild.py](../runtime/link/image_rebuild.py) |
| Compile discovered source components for a trusted image transaction; apply optional stock-compiler transformations to the whole closure before binding and packaging, for source or retained-unit inputs. | [image_source.py](../runtime/link/image_source.py); upstream preparation can collect producer failures independently from backend native exceptions and retain other component outputs; optional streaming retention compresses final IR and emitted ELF after each component. |
| Transaction receipts, including each definition's object and load errno. No code here runs on a kernel call path. | [image_tiers.h](../runtime/link/image_tiers.h) |
| Select checked native declarations from scoped objects and load refusals. | [imports.py](../runtime/link/imports.py) |
| Retain LLVM inlining decisions at each native compilation stage. | [inlining_records.py](../runtime/link/inlining_records.py) |
| Load, link and update kernel selection-rule programs; share ancestry-query emission for cgroups and process trees, and select object contexts independently of task views. | [kernel_rule.c](../runtime/link/kernel_rule.c) |
| The rule returns a prepared set ID: zero is empty, i selects versions[i-1]. | [kernel_rule.h](../runtime/link/kernel_rule.h) |
| Symbolic indirect-call effects, substituted separately at each source call. | [layout_callbacks.py](../runtime/link/layout_callbacks.py) |
| Compose nominal source populations and opaque call users, without tier policy. | [layout_flow.py](../runtime/link/layout_flow.py) |
| Read changed-type users from every member of a configured image archive. | [layout_sources.py](../runtime/link/layout_sources.py) |
| Prepare requested layouts in CO-RE, side-field, then owned-epoch order. | [layout_update.py](../runtime/link/layout_update.py) |
| Prepare one publication from source layout users and final native units. | [layout_users.py](../runtime/link/layout_users.py) |
| Prepare source link units independently of a version's trust tier. | [link_units.py](../runtime/link/link_units.py) |
| Build and install staged native members through the component interface; pass the description's `source_tree` as the packager's explicit `--kernel-source`. | [native_component.py](../runtime/link/native_component.py) |
| Initialize, migrate and forget owned objects across layout epochs. | [object_epoch.h](../runtime/link/object_epoch.h) |
| Construct and retire Native shadow fields, and configure/share compiler-generated object-keyed BPF maps in loaders. | [object_side.h](../runtime/link/object_side.h) |
| Shared compiler command and outcome boundary for images and live versions. | [pipeline.py](../runtime/link/pipeline.py) |
| Headers shared by runtime builders using a frozen Linux SDK. | [sdk.py](../runtime/link/sdk.py) |
| Build source-effect inputs and native versions from full Linux C units. | [source_module.py](../runtime/link/source_module.py) |
| Resolve a named C cut through its retained Linux archive and Kbuild recipes. | [source_names.py](../runtime/link/source_names.py) |
| Read nominal private C record populations from configured kernel recipes. | [source_populations.py](../runtime/link/source_populations.py) |
| Enumerate source-derived static object populations for epoch snapshots. | [static_population.h](../runtime/link/static_population.h) |
| Compile source-derived static spans beside the original image allocations. | [static_populations.py](../runtime/link/static_populations.py) |

### runtime/measure

| Job | Module |
|---|---|
| Provide bounded readonly.bpf implementation; entry points `control`, `main`. | [bounded_readonly.bpf.c](../runtime/measure/bounded_readonly.bpf.c) |
| Focused budget measurements start with the existing maximum verbose buffer. Reuse the census loader's contracts, verdicts and retained-success reader. This saves repeated verification after smaller diagnostic buffers fill. | [budget_load.cpp](../runtime/measure/budget_load.cpp) |
| Provide context slot.bpf implementation; entry points `main`, `observe`. | [context_slot.bpf.c](../runtime/measure/context_slot.bpf.c) |
| Provide context slot load implementation; entry points `observe_load`, `main`. | [context_slot_load.c](../runtime/measure/context_slot_load.c) |
| Provide default scope load implementation; entry points `wait_flag`, `arm`, `main`. | [default_scope_load.c](../runtime/measure/default_scope_load.c) |
| Provide default scope source.bpf implementation; entry points `wait_flag`, `control`. | [default_scope_source.bpf.c](../runtime/measure/default_scope_source.bpf.c) |
| Cold readback for entry replacement experiments; never attached to a path. | [entry_bytes.bpf.c](../runtime/measure/entry_bytes.bpf.c) |
| Contract consumers run only on newly allocated test objects. | [field_range.bpf.c](../runtime/measure/field_range.bpf.c) |
| Provide field range native implementation; entry points `control`. | [field_range_native.c](../runtime/measure/field_range_native.c) |
| Provide field range source.bpf implementation; entry points `static_writer`, `unknown_writer`, `control`. | [field_range_source.bpf.c](../runtime/measure/field_range_source.bpf.c) |
| Original source body for the matched lcm livepatch measurement. | [image_call_livepatch.c](../runtime/measure/image_call_livepatch.c) |
| Identical native caller for a source member in the linked image. | [image_call_probe.c](../runtime/measure/image_call_probe.c) |
| A compact bounded loop exercises the processed-instruction budget. | [instruction_budget_load.c](../runtime/measure/instruction_budget_load.c) |
| Drive real native program fds and entry links, with cold instruction readback. | [low_level_link.cpp](../runtime/measure/low_level_link.cpp) |
| Userspace reference workloads for live native entry replacement. | [low_level_workload.c](../runtime/measure/low_level_workload.c) |
| Incremental userspace workload builds in the configured kernel tree. | [Makefile](../runtime/measure/Makefile) |
| Provide mandatory readonly.bpf implementation; entry points `reader`, `forward`, `outer`. | [mandatory_readonly.bpf.c](../runtime/measure/mandatory_readonly.bpf.c) |
| Write and read bounded CSV result tables; replaced tables move intact into numbered previous-data folders, outside the current pagination. | [measurement.py](../runtime/measure/measurement.py) |
| Separate native body-entry evidence from entries into containing callers. | [native_coverage.py](../runtime/measure/native_coverage.py) |
| Userspace integrity workload held across native entry publications. | [native_pressure.c](../runtime/measure/native_pressure.c) |
| Userspace callers for functional coverage across native entry switches. | [native_subsystems.c](../runtime/measure/native_subsystems.c) |
| Prepare tracefs event diagnostics, retain per-CPU loss statistics and stream function entries or timestamped events lazily. Parallel per-CPU compression and process decoding retain source-part anchors; guest export wrappers and direct host streams share one manifest resolver and global causal merge. Parsers consume timer starts once, retire scheduling episodes and share explicit loss qualification. | [native_trace.py](../runtime/measure/native_trace.py) |
| Drain each guest CPU's trace pipe with nonblocking reads and explicit tracing state; retain reader status and feed parallel compression without relying on a global wakeup. | [trace_drain.c](../runtime/measure/trace_drain.c) |
| Bracket synchronous UART transmission with guest monotonic samples and optional trace annotations for a host KVM I/O clock-offset observation; retain each drain/write status. | [trace_clock.c](../runtime/measure/trace_clock.c) |
| Record host load, vCPU scheduler counters, visible jobs and guest steal. The same observer/metrics serve fork, control-loop and syscall-batch guests, including their different captured output labels. Export retained per-arm counters, pins, input records and visible queue observations in parallel through `--cohort` and `--output`, without filtering or correcting timings. An independent tracefs instance uses launch ancestry and KVM IDs, parallel CPU compression, explicit window-boundary episodes and exit-to-next-entry phases. UART I/O bounds the control-process window and local clock offsets; host scheduling and VM-exit phases can overlap and are not subtracted from guest latency. | [host_contention.py](../runtime/measure/host_contention.py) |
| Provide null result.bpf implementation; entry points `program`, `load_leaf`, `load_forward`. | [null_result.bpf.c](../runtime/measure/null_result.bpf.c) |
| Provide null result body compiler interfaces. | [null_result_body.h](../runtime/measure/null_result_body.h) |
| Provide null result native implementation; entry points `show`, `open_probe`. | [null_result_native.c](../runtime/measure/null_result_native.c) |
| Load-only native object tests. Never attach or execute these task writers. | [owned_native_load.cpp](../runtime/measure/owned_native_load.cpp) |
| Use the actual configured source header, including its layout attributes. | [owned_native_source.bpf.c](../runtime/measure/owned_native_source.bpf.c) |
| Verifier tests on program allocations, never existing Linux objects. | [owned_scalar.bpf.c](../runtime/measure/owned_scalar.bpf.c) |
| Record independent load verdicts; optionally execute accepted test objects. | [owned_scalar_load.c](../runtime/measure/owned_scalar_load.c) |
| Source has an allocation contract, but no owned-type annotation. | [owned_type_source.bpf.c](../runtime/measure/owned_type_source.bpf.c) |
| Provide readonly argument.bpf implementation; entry points `oversized`, `record_reader`, `record_outer`. | [readonly_argument.bpf.c](../runtime/measure/readonly_argument.bpf.c) |
| Provide readonly chain.bpf implementation; entry points `control`. | [readonly_chain.bpf.c](../runtime/measure/readonly_chain.bpf.c) |
| Provide readonly entry.bpf implementation; entry points `program`, `load_result`, `load_forward`. | [readonly_entry.bpf.c](../runtime/measure/readonly_entry.bpf.c) |
| Provide readonly entry body compiler interfaces. | [readonly_entry_body.h](../runtime/measure/readonly_entry_body.h) |
| Provide readonly entry native implementation; entry points `show`, `open_probe`. | [readonly_entry_native.c](../runtime/measure/readonly_entry_native.c) |
| The C qualifier cannot establish the lifetime of freed init storage. A forged scalar view cannot erase the actual native pointer fields. | [readonly_native.bpf.c](../runtime/measure/readonly_native.bpf.c) |
| Provide readonly profile.bpf implementation; entry points `control`, `main`. | [readonly_profile.bpf.c](../runtime/measure/readonly_profile.bpf.c) |
| Provide readonly result.bpf implementation; entry points `control`. | [readonly_result.bpf.c](../runtime/measure/readonly_result.bpf.c) |
| A source register barrier observes the address without adding code. | [required_call.bpf.c](../runtime/measure/required_call.bpf.c) |
| Provide scalar result.bpf implementation; entry points `program`, `load_result`, `load_forward`. | [scalar_result.bpf.c](../runtime/measure/scalar_result.bpf.c) |
| Provide scalar result body compiler interfaces. | [scalar_result_body.h](../runtime/measure/scalar_result_body.h) |
| Provide scalar result native implementation; entry points `show`, `open_probe`. | [scalar_result_native.c](../runtime/measure/scalar_result_native.c) |
| A finite loop keeps one unexplored exit for each iteration. | [state_budget_load.c](../runtime/measure/state_budget_load.c) |
| These task-field writers are load-only tests, never attached or executed. | [type_authority.bpf.c](../runtime/measure/type_authority.bpf.c) |
| Load the same field requests under both policies without running a writer. | [type_authority_load.cpp](../runtime/measure/type_authority_load.cpp) |
| Provide typed result.bpf implementation; entry points `program`, `mutate`, `bpf_obj_drop_impl`. | [typed_result.bpf.c](../runtime/measure/typed_result.bpf.c) |
| Provide typed result body compiler interfaces; entry points `u_ops_flags`. | [typed_result_body.h](../runtime/measure/typed_result_body.h) |
| Provide typed result native implementation; entry points `u_ops_flags`, `show`, `open_probe`. | [typed_result_native.c](../runtime/measure/typed_result_native.c) |

### runtime/native

| Job | Module |
|---|---|
| Compile changed Linux C entries with their saved Kbuild recipe into a module. Also builds the shared off-path source/object observer module against that SDK, optionally reusing its prepared state with caller-supplied fixture flags. | [native_build.py](../runtime/native/native_build.py) |
| Reserve native entry instructions before Linux's ordinary native link. | [native_entries.py](../runtime/native/native_entries.py) |
| Read native image switching evidence, frozen plans and remaining classes. | [native_image_report.py](../runtime/native/native_image_report.py) |
| Build resident same-source native versions with the stock Linux image link. | [native_image_versions.py](../runtime/native/native_image_versions.py) |
| Expose unchanged source functions through ordinary Linux GPL exports. | [native_imports.py](../runtime/native/native_imports.py) |

### runtime/tests

| Job | Module |
|---|---|
| Exercise autobind check controls; entry points `require`, `send_byte`, `put_text`. | [autobind_check.c](../runtime/tests/autobind_check.c) |
| Exercise autobind fixture controls; entry points `l9_inode_getattr`, `l9_page_read`, `l9_page_readahead`. | [autobind_fixture.c](../runtime/tests/autobind_fixture.c) |
| Exercise autobind fixture controls. | [autobind_fixture.h](../runtime/tests/autobind_fixture.h) |
| A configured source shape absent from the discovery guest's native BTF. | [binding_source.c](../runtime/tests/binding_source.c) |
| Exercise call site check controls; entry points `check`, `module_btf`, `entry_bytes`. | [call_site_check.c](../runtime/tests/call_site_check.c) |
| Task-context fixture for direct calls to an unpadded component entry. | [call_site_fixture.c](../runtime/tests/call_site_fixture.c) |
| Exercise call site versions.bpf controls; entry points `load_a`. | [call_site_versions.bpf.c](../runtime/tests/call_site_versions.bpf.c) |
| Exercise capture epoch fixture controls; entry points `capture_group`, `collect`. | [capture_epoch_fixture.h](../runtime/tests/capture_epoch_fixture.h) |
| Real cgroup component-library and command controls, plus pipe workers. | [component_cgroup_guest.py](../runtime/tests/component_cgroup_guest.py) |
| Diagnostic syscall versions; no authority to dereference the register frame. A source declaration supplies the two-method diagnostic component seed. | [component_cgroup_versions.bpf.c](../runtime/tests/component_cgroup_versions.bpf.c) |
| Exercise component entries.bpf controls; entry points `first`, `second`, `extra`. | [component_entries.bpf.c](../runtime/tests/component_entries.bpf.c) |
| Entry programs call private global or static members in a real guest. | [component_entries_guest.py](../runtime/tests/component_entries_guest.py) |
| Component API/command epochs over the existing native scalar fixture. | [component_epoch_guest.py](../runtime/tests/component_epoch_guest.py) |
| Host transport diagnostics: execute libbpf, intercept only its syscall. | [component_epoch_options.c](../runtime/tests/component_epoch_options.c) |
| Exercise component epoch versions.bpf controls; entry points `sum`, `add`, `forward`. | [component_epoch_versions.bpf.c](../runtime/tests/component_epoch_versions.bpf.c) |
| Exercise component fixture controls. | [component_fixture.c](../runtime/tests/component_fixture.c) |
| Exercise component functions controls; entry points `rt_component_b`. | [component_functions.h](../runtime/tests/component_functions.h) |
| KVM control for the component library and its single RT command. | [component_guest.py](../runtime/tests/component_guest.py) |
| Real inode creation/publication; methods expose distinct scalar errors. | [component_inode_fixture.c](../runtime/tests/component_inode_fixture.c) |
| No native pointers are dereferenced or granted write authority. | [component_inode_versions.bpf.c](../runtime/tests/component_inode_versions.bpf.c) |
| Separate resident source-built versions; no invocation adapter. | [component_native_fixture.c](../runtime/tests/component_native_fixture.c) |
| Native and verified members share one component object and entry link. | [component_native_guest.py](../runtime/tests/component_native_guest.py) |
| Descriptor roots: their bytecode is never the native implementation. | [component_native_versions.bpf.c](../runtime/tests/component_native_versions.bpf.c) |
| Exercise component object fixture controls. | [component_object_fixture.c](../runtime/tests/component_object_fixture.c) |
| Real component-table object creation and retained-file controls. | [component_object_guest.py](../runtime/tests/component_object_guest.py) |
| Native file bits are ignored. No pointer access is granted by this fixture. Marker for one table. Its value layout is resolved from native BTF at load. | [component_object_versions.bpf.c](../runtime/tests/component_object_versions.bpf.c) |
| Exercise real bad_file_ops and regular/delegating filesystem open paths. Keep Linux's real file table, allowing traversal to reach its open. | [component_open_fixture.c](../runtime/tests/component_open_fixture.c) |
| File creation callbacks must use the table chosen for that creation. | [component_open_guest.py](../runtime/tests/component_open_guest.py) |
| Exercise component open versions.bpf controls; entry points `bad_file_open`, `changed_open`, `original_proxy`. | [component_open_versions.bpf.c](../runtime/tests/component_open_versions.bpf.c) |
| A real socket and sock, with ordinary native allocation and destruction. | [component_socket_fixture.c](../runtime/tests/component_socket_fixture.c) |
| The scalar fixtures ignore pointer bits; cleanup remains native and staged. | [component_socket_versions.bpf.c](../runtime/tests/component_socket_versions.bpf.c) |
| Source-built native component installation and object lifetime in KVM. | [component_source_guest.py](../runtime/tests/component_source_guest.py) |
| Changed native test versions with distinct results and real socket cleanup. | [component_source_versions.c](../runtime/tests/component_source_versions.c) |
| Stock diagnostic fentry observer, outside every replacement version. | [component_trace.bpf.c](../runtime/tests/component_trace.bpf.c) |
| Measurement only: ordinary libbpf fentry links onto the JIT global methods. | [component_trace.c](../runtime/tests/component_trace.c) |
| Exercise component versions.bpf controls; entry points `ROOT_B`, `ROOT_A`. | [component_versions.bpf.c](../runtime/tests/component_versions.bpf.c) |
| Exercise context contract entry.bpf controls. | [context_contract_entry.bpf.c](../runtime/tests/context_contract_entry.bpf.c) |
| Exercise context contract fixture controls; entry points `run_owner`, `soft_fn`. | [context_contract_fixture.c](../runtime/tests/context_contract_fixture.c) |
| Exercise context contract fixture controls. | [context_contract_fixture.h](../runtime/tests/context_contract_fixture.h) |
| Exercise context contract methods controls. | [context_contract_methods.c](../runtime/tests/context_contract_methods.c) |
| Exercise core fields check controls; entry points `check`, `values`, `main`. | [core_fields_check.c](../runtime/tests/core_fields_check.c) |
| Exercise dynamic epoch check controls; entry points `check`, `put`, `second_snapshot`. | [dynamic_epoch_check.c](../runtime/tests/dynamic_epoch_check.c) |
| Diagnostic source with an existing allocation limit and live-object list. | [dynamic_epoch_fixture.c](../runtime/tests/dynamic_epoch_fixture.c) |
| Exercise entry link check controls; entry points `check`, `module_btf`, `probe`. | [entry_link_check.c](../runtime/tests/entry_link_check.c) |
| Native entry-link fixtures and off-path task descriptor snapshots of shared file, inode, mapping, socket and device identities. | [entry_link_fixture.c](../runtime/tests/entry_link_fixture.c) |
| Exercise entry link pointer versions.bpf controls; entry points `load_pointer`. | [entry_link_pointer_versions.bpf.c](../runtime/tests/entry_link_pointer_versions.bpf.c) |
| Exercise entry link versions.bpf controls; entry points `load_a`, `load_b`. | [entry_link_versions.bpf.c](../runtime/tests/entry_link_versions.bpf.c) |
| Exercise enum epoch check controls; entry points `check`, `put`, `raw`. | [enum_epoch_check.c](../runtime/tests/enum_epoch_check.c) |
| Diagnostic source: a closed population whose enum encoding changes. | [enum_epoch_fixture.c](../runtime/tests/enum_epoch_fixture.c) |
| Exercise enum epoch types controls. | [enum_epoch_types.h](../runtime/tests/enum_epoch_types.h) |
| Exercise epoch words.bpf controls; entry points `load_epoch_old`, `load_epoch_new`, `write_epoch_new`. | [epoch_words.bpf.c](../runtime/tests/epoch_words.bpf.c) |
| Exercise epoch words check controls; entry points `need`, `main`. | [epoch_words_check.c](../runtime/tests/epoch_words_check.c) |
| Exercise field readers.bpf controls; entry points `NAME`, `write_field_key32`, `write_field_private32`. | [field_readers.bpf.c](../runtime/tests/field_readers.bpf.c) |
| Exercise field readers check controls; entry points `need`, `main`. | [field_readers_check.c](../runtime/tests/field_readers_check.c) |
| Exercise generated operations.bpf controls; entry points `v_ops_initialize`, `step`, `other`. | [generated_operations.bpf.c](../runtime/tests/generated_operations.bpf.c) |
| Exercise generated operations check controls; entry points `check`, `object_with_flags`, `object`. | [generated_operations_check.c](../runtime/tests/generated_operations_check.c) |
| Exercise global writes check controls; entry points `main`. | [global_writes_check.c](../runtime/tests/global_writes_check.c) |
| Exercise global writes entry.bpf controls; entry points `reader`, `writer`, `entry`. | [global_writes_entry.bpf.c](../runtime/tests/global_writes_entry.bpf.c) |
| Second independent population for the multi-population epoch diagnostic. | [group_epoch_fixture.h](../runtime/tests/group_epoch_fixture.h) |
| Exercise handle binding check controls; entry points `check`, `transfer`, `put`. | [handle_binding_check.c](../runtime/tests/handle_binding_check.c) |
| Control-plane observations only: no hooks, counters or wrappers on I/O. The same fixture can compile its file-only observer without networking while retaining its ioctl layout and real file observations. | [handle_binding_fixture.c](../runtime/tests/handle_binding_fixture.c) |
| Exercise handle binding fixture controls. | [handle_binding_fixture.h](../runtime/tests/handle_binding_fixture.h) |
| Exercise image canary probe controls; entry points `need`, `record_io`, `join_group`. | [image_canary_probe.c](../runtime/tests/image_canary_probe.c) |
| A real nonzero frame is needed to test the compiler frame-size handoff. | [image_link_versions.bpf.c](../runtime/tests/image_link_versions.bpf.c) |
| Observe Linux-source entry calls and restoration off the source call path. | [image_source_probe.c](../runtime/tests/image_source_probe.c) |
| Exercise inlineasm codegen check controls; entry points `check_frame_budget`, `main`. | [inlineasm_codegen_check.c](../runtime/tests/inlineasm_codegen_check.c) |
| Exercise inlineasm codegen control controls; entry points `long`. | [inlineasm_codegen_control.c](../runtime/tests/inlineasm_codegen_control.c) |
| Exercise kernel rule.bpf controls; entry points `sample`. | [kernel_rule.bpf.c](../runtime/tests/kernel_rule.bpf.c) |
| Both Linux callback prototypes share the admitted table/member cache rule. | [kernel_rule_callbacks_check.h](../runtime/tests/kernel_rule_callbacks_check.h) |
| Exercise kernel rule check controls; entry points `check`, `write_text`, `wait_task_ready`. | [kernel_rule_check.c](../runtime/tests/kernel_rule_check.c) |
| Included after the common rule-controller helpers. | [kernel_rule_context_check.h](../runtime/tests/kernel_rule_context_check.h) |
| Exercise kernel rule fixture controls; entry points `task_ready_get`, `l6_poll_original`, `l6_poll_canary`. | [kernel_rule_fixture.c](../runtime/tests/kernel_rule_fixture.c) |
| Exercise kernel rule fixture controls. | [kernel_rule_fixture.h](../runtime/tests/kernel_rule_fixture.h) |
| Included after the existing rule controller's helpers. | [kernel_rule_plt_check.h](../runtime/tests/kernel_rule_plt_check.h) |
| Paired controls use this same controller and the same probe on all kernels. | [kernel_rule_plt_cost.h](../runtime/tests/kernel_rule_plt_cost.h) |
| Dispatch-only controls reuse the rule loader, entry linker and probe. | [kernel_rule_plt_dispatch.h](../runtime/tests/kernel_rule_plt_dispatch.h) |
| Process-at-open plus file-object selection uses the existing operations map. | [kernel_rule_plt_file.h](../runtime/tests/kernel_rule_plt_file.h) |
| Exercise kernel rule plt fixture controls; entry points `l6_plt_cpu_stack`, `l6_plt_timer`, `l6_plt_thread`. | [kernel_rule_plt_fixture.h](../runtime/tests/kernel_rule_plt_fixture.h) |
| Read the actual hardware root. No mapping is installed or split. | [kernel_rule_plt_pages.h](../runtime/tests/kernel_rule_plt_pages.h) |
| Exercise kernel rule plt probe controls. | [kernel_rule_plt_probe.c](../runtime/tests/kernel_rule_plt_probe.c) |
| Entry tracing compatibility and held-caller next-user-return retirement through the existing rule interfaces. | [kernel_rule_plt_retire.h](../runtime/tests/kernel_rule_plt_retire.h) |
| Exercise kernel rule plt versions.bpf controls; entry points `hold`, `load`. | [kernel_rule_plt_versions.bpf.c](../runtime/tests/kernel_rule_plt_versions.bpf.c) |
| Exercise layout callback check controls; entry points `check`, `probe`, `main`. | [layout_callback_check.c](../runtime/tests/layout_callback_check.c) |
| Exercise layout callback fixture controls; entry points `cb_dispose_a`, `cb_observe`. | [layout_callback_fixture.c](../runtime/tests/layout_callback_fixture.c) |
| Same source in the native image, module and replacement versions. | [layout_callback_source.h](../runtime/tests/layout_callback_source.h) |
| Identical storage declarations for source analysis and the native guest. | [layout_population_source.h](../runtime/tests/layout_population_source.h) |
| Follow one ancestor stack pointer through the maximum static call depth. | [liveness_depth_check.c](../runtime/tests/liveness_depth_check.c) |
| Focused verifier tests: deep ancestor reads and reused liveness instances. | [liveness_masks_check.c](../runtime/tests/liveness_masks_check.c) |
| Exercise memory move check controls; entry points `main`. | [memory_move_check.c](../runtime/tests/memory_move_check.c) |
| Exercise memory move control controls. | [memory_move_control.c](../runtime/tests/memory_move_control.c) |
| Exercise minimal components.bpf controls; entry points `first`, `second`, `third`. | [minimal_components.bpf.c](../runtime/tests/minimal_components.bpf.c) |
| Exercise minimal components check controls; entry points `check`, `values`, `main`. | [minimal_components_check.c](../runtime/tests/minimal_components_check.c) |
| Exercise minimal components fixture controls. | [minimal_components_fixture.c](../runtime/tests/minimal_components_fixture.c) |
| Exercise minimal components source controls; entry points `main`. | [minimal_components_source.c](../runtime/tests/minimal_components_source.c) |
| Exercise minimal functions controls. | [minimal_functions.h](../runtime/tests/minimal_functions.h) |
| Exercise mixed entry check controls; entry points `check`, `update`, `module_fd`. | [mixed_entry_check.c](../runtime/tests/mixed_entry_check.c) |
| Exercise module arguments.bpf controls; entry points `module_arguments`. | [module_arguments.bpf.c](../runtime/tests/module_arguments.bpf.c) |
| Exercise module arguments check controls; entry points `report`, `check`, `save_log`. | [module_arguments_check.c](../runtime/tests/module_arguments_check.c) |
| Load actual objects; execute only the explicitly requested fixture objects. | [native_call_check.c](../runtime/tests/native_call_check.c) |
| Observe retained and selected real-file handles and splice output across withdrawal. The optional distinct-inode, same-filesystem peer tests matching object-creation view inheritance and old/retained/fresh handles; the original different-filesystem control remains. This control-plane fixture does not select arbitrary pathnames or individual application requests. | [file_choice_probe.c](../runtime/tests/file_choice_probe.c) |
| Process-tree rule control with main/thread syscall results, an unselected peer and withdrawal; staged Native body, not compiled execution. | [process_rule_check.c](../runtime/tests/process_rule_check.c) |
| Exercise native call entry controls, exact-width unaligned compare-exchanges through scalar native allocation results, and variable native-frame stack accesses with an ordinary BPF comparison. | [native_call_entry.c](../runtime/tests/native_call_entry.c) |
| Ordinary native entries: BTF is retained, but none is registered as a kfunc. | [native_call_fixture.c](../runtime/tests/native_call_fixture.c) |
| Exercise native memory entry controls; entry points `bpf_task_release`, `native_memory_write`, `entry`. | [native_memory_entry.c](../runtime/tests/native_memory_entry.c) |
| Exercise native memory other controls. | [native_memory_other.c](../runtime/tests/native_memory_other.c) |
| Exercise native memory provider controls; entry points `native_memory_write`. | [native_memory_provider.c](../runtime/tests/native_memory_provider.c) |
| The functions below are the shared JIT's exported bodies, linked as ELF. | [native_sequence_aot_control.c](../runtime/tests/native_sequence_aot_control.c) |
| A small built-in control for native boot-time section processing. | [native_sequence_boot.c](../runtime/tests/native_sequence_boot.c) |
| Exercise native sequence check controls; entry points `prepare_object`, `check_object`, `main`. | [native_sequence_check.c](../runtime/tests/native_sequence_check.c) |
| Native differential controls for the C6 JIT test. | [native_sequence_control.c](../runtime/tests/native_sequence_control.c) |
| Same source allocator, with nested integer fields beside live state. | [nested_epoch_fixture.h](../runtime/tests/nested_epoch_fixture.h) |
| Exercise object epoch check controls; entry points `check`, `command`, `put`. | [object_epoch_check.c](../runtime/tests/object_epoch_check.c) |
| Native owner protocol for first-access conversion; ordinary methods are direct. Neither ordinary body reads the version tag or calls migration. | [object_epoch_fixture.c](../runtime/tests/object_epoch_fixture.c) |
| Exercise object factory check controls; entry points `need`, `object`, `observe`. | [object_factory_check.c](../runtime/tests/object_factory_check.c) |
| Exercise object fields check controls; entry points `check`, `command`, `failure`. | [object_fields_check.c](../runtime/tests/object_fields_check.c) |
| The original source operations rebuilt against the oracle's live layout. | [object_fields_entry.c](../runtime/tests/object_fields_entry.c) |
| Exercise object fields fixture controls; entry points `rt_df_init`, `construct`, `destroy`. | [object_fields_fixture.c](../runtime/tests/object_fields_fixture.c) |
| Source input shared by the original, candidate and separate Native oracle. | [object_fields_source.h](../runtime/tests/object_fields_source.h) |
| Native source-owner diagnostic. No ordinary method calls the side table. | [object_side_fixture.c](../runtime/tests/object_side_fixture.c) |
| Exercise operations composition check controls; entry points `check`, `module_fd`, `populated`. | [operations_composition_check.c](../runtime/tests/operations_composition_check.c) |
| Exercise operations entry check controls; entry points `check`, `write_file`, `module_btf`. | [operations_entry_check.c](../runtime/tests/operations_entry_check.c) |
| Source-built object lifetime controls; not Linux-source admissions. | [operations_entry_fixture.c](../runtime/tests/operations_entry_fixture.c) |
| Exports use scalar register bits and never dereference the native file. | [operations_entry_versions.bpf.c](../runtime/tests/operations_entry_versions.bpf.c) |
| Separate source units deliberately retain the same local ELF name. | [operations_storage_fixture.h](../runtime/tests/operations_storage_fixture.h) |
| Exercise operations storage left controls. | [operations_storage_left.c](../runtime/tests/operations_storage_left.c) |
| Exercise operations storage right controls. | [operations_storage_right.c](../runtime/tests/operations_storage_right.c) |
| Exercise owned epoch callbacks.bpf controls; entry points `bpf_v_epoch_forward`, `bpf_v_epoch_reverse`, `v_epoch_forward`. | [owned_epoch_callbacks.bpf.c](../runtime/tests/owned_epoch_callbacks.bpf.c) |
| Exercise owned epoch check controls; entry points `check`, `put`, `snapshot`. | [owned_epoch_check.c](../runtime/tests/owned_epoch_check.c) |
| Exercise owned epoch conversion.bpf controls; entry points `CONVERT`, `bpf_v_epoch_prepare`, `bpf_v_epoch_commit`. | [owned_epoch_conversion.bpf.c](../runtime/tests/owned_epoch_conversion.bpf.c) |
| Closed scalar population diagnostic; no Linux-source admission claim. | [owned_epoch_fixture.c](../runtime/tests/owned_epoch_fixture.c) |
| Exercise owned epoch types controls. | [owned_epoch_types.h](../runtime/tests/owned_epoch_types.h) |
| Native population adapters; the original typed bodies are another C unit. | [owned_heap_fixture.c](../runtime/tests/owned_heap_fixture.c) |
| Original portable C body; native adapters supply allocation and list life. | [owned_heap_functions.h](../runtime/tests/owned_heap_functions.h) |
| Exercise pointer core.bpf controls; entry points `load_pointer`. | [pointer_core.bpf.c](../runtime/tests/pointer_core.bpf.c) |
| Exercise pointer core check controls; entry points `check`, `values`, `main`. | [pointer_core_check.c](../runtime/tests/pointer_core_check.c) |
| Exercise pointer core fixture controls; entry points `retained`. | [pointer_core_fixture.c](../runtime/tests/pointer_core_fixture.c) |
| Exercise pointer core functions controls. | [pointer_core_functions.h](../runtime/tests/pointer_core_functions.h) |
| Exercise pointer globals.bpf controls; entry points `need_trust`, `check`. | [pointer_globals.bpf.c](../runtime/tests/pointer_globals.bpf.c) |
| Compare safe and livepatch admission; only safe positive controls execute, and a negative control never runs even if it loads. | [pointer_globals_check.c](../runtime/tests/pointer_globals_check.c) |
| Exercise pointer globals fixture controls; entry points `callback`. | [pointer_globals_fixture.c](../runtime/tests/pointer_globals_fixture.c) |
| Private source population with real live list, lock and reference fields. | [preserved_epoch_fixture.h](../runtime/tests/preserved_epoch_fixture.h) |
| Exercise preserved epoch types controls. | [preserved_epoch_types.h](../runtime/tests/preserved_epoch_types.h) |
| Exercise primitive readers.bpf controls; entry points `reader`, `writer`, `bounded`. | [primitive_readers.bpf.c](../runtime/tests/primitive_readers.bpf.c) |
| Exercise primitive readers check controls; entry points `main`. | [primitive_readers_check.c](../runtime/tests/primitive_readers_check.c) |
| Entries retain their distinct kernel-defined argument contracts. Slot zero is a native pointer. A partial read must keep rejecting. | [program_context.bpf.c](../runtime/tests/program_context.bpf.c) |
| Exercise program context check controls; entry points `observe`, `write_log`, `execution`. | [program_context_check.c](../runtime/tests/program_context_check.c) |
| Exercise ptview check controls; entry points `check`, `require`, `put_text`. | [ptview_check.c](../runtime/tests/ptview_check.c) |
| optnone prevents LTO/constant propagation from removing the direct call. | [ptview_fixture.c](../runtime/tests/ptview_fixture.c) |
| Exercise ptview fixture controls. | [ptview_fixture.h](../runtime/tests/ptview_fixture.h) |
| End-to-end read(2) control, shared by the L8 controller's native/view boots. | [ptview_read_check.h](../runtime/tests/ptview_read_check.h) |
| Exercise ptview target controls. | [ptview_target.c](../runtime/tests/ptview_target.c) |
| Exercise record readers.bpf controls; entry points `reader`, `leaf`, `need_trust`. | [record_readers.bpf.c](../runtime/tests/record_readers.bpf.c) |
| Exercise record readers check controls; entry points `main`. | [record_readers_check.c](../runtime/tests/record_readers_check.c) |
| Original runtime-const macros, shared by native and compiler tests. | [runtime_constant_fixture.c](../runtime/tests/runtime_constant_fixture.c) |
| Scalar context and real trampoline publication controls; entry points `main`. | [scalar_context_check.c](../runtime/tests/scalar_context_check.c) |
| Incremental SDK module and trampoline guest tool recipes. | [scalar_context.mk](../runtime/tests/scalar_context.mk) |
| Observe replacement composition, full results and sleeping body leases. | [scalar_context_trampoline.h](../runtime/tests/scalar_context_trampoline.h) |
| Exercise scalar context entry.bpf controls; entry points `writer`, `entry`. | [scalar_context_entry.bpf.c](../runtime/tests/scalar_context_entry.bpf.c) |
| Exercise scalar context fixture controls; entry points `scalar_context_u32`, `show`, `open_probe`. | [scalar_context_fixture.c](../runtime/tests/scalar_context_fixture.c) |
| Whole native-callable leaves, compiled by the ordinary LLVM backend. | [scalar_leaf.bpf.c](../runtime/tests/scalar_leaf.bpf.c) |
| Verification/load anchors; the entry link targets the named subprograms. | [scalar_leaf_entry.bpf.c](../runtime/tests/scalar_leaf_entry.bpf.c) |
| Exercise side fields.bpf controls; entry points `add`, `read_value`. | [side_fields.bpf.c](../runtime/tests/side_fields.bpf.c) |
| Exercise side fields check controls; entry points `set_pointer`, `check`, `values`. | [side_fields_check.c](../runtime/tests/side_fields_check.c) |
| Exercise generated object-keyed hash lookup, shared and pinned map FDs, explicit forget and reused object addresses in a guest. | [object_side_map_check.c](../runtime/tests/object_side_map_check.c) |
| Exercise side fields fixture controls; entry points `guard_set`, `retained_valid`. | [side_fields_fixture.c](../runtime/tests/side_fields_fixture.c) |
| Exercise side fields functions controls. | [side_fields_functions.h](../runtime/tests/side_fields_functions.h) |
| Exercise state contract fixture controls; entry points `inode_call`, `sock_call`, `release`. | [state_contract_fixture.c](../runtime/tests/state_contract_fixture.c) |
| Exercise state contract fixture controls. | [state_contract_fixture.h](../runtime/tests/state_contract_fixture.h) |
| Separate source unit prevents folding the original dispatch in the owner. | [state_contract_methods.c](../runtime/tests/state_contract_methods.c) |
| Exercise storage symbols address controls; entry points `storage_address`. | [storage_symbols_address.c](../runtime/tests/storage_symbols_address.c) |
| The same source is compiled natively and as eBPF. Another native definition must not steal an exact public-symbol binding. These names must not withhold ordinary references to the original data. | [storage_symbols_body.h](../runtime/tests/storage_symbols_body.h) |
| Exercise storage symbols check controls; entry points `prepare`, `main`, `input`. | [storage_symbols_check.cpp](../runtime/tests/storage_symbols_check.cpp) |
| Exercise storage symbols fixture controls. | [storage_symbols_fixture.c](../runtime/tests/storage_symbols_fixture.c) |
| Exercise storage symbols program controls; entry points `storage_program`. | [storage_symbols_program.c](../runtime/tests/storage_symbols_program.c) |
| Replace original Linux-source bodies through L1 and unpadded view mappings. | [test_aot_live_kvm.py](../runtime/tests/test_aot_live_kvm.py) |
| L9: shared real objects, automatic selection, deferred origin and rollback. | [test_autobind_kvm.py](../runtime/tests/test_autobind_kvm.py) |
| Binding discovery follows types rather than a list of Linux interfaces. | [test_binding_points.py](../runtime/tests/test_binding_points.py) |
| Discover the real guest's binding shapes through its own BTF. | [test_binding_points_kvm.py](../runtime/tests/test_binding_points_kvm.py) |
| Finite source offsets keep original indexed reads within checked regions. | [test_bounded_readonly_kvm.py](../runtime/tests/test_bounded_readonly_kvm.py) |
| BusyBox pipeline and file access in the selected real guest kernel. | [test_busybox_guest.py](../runtime/tests/test_busybox_guest.py) |
| Direct caller switching of unpadded module entries, in real KVM. | [test_call_site_kvm.py](../runtime/tests/test_call_site_kvm.py) |
| The component library and single command select complete cgroup versions. | [test_component_cgroup_kvm.py](../runtime/tests/test_component_cgroup_kvm.py) |
| Real KVM entry-only object load, update, metadata reopen and retirement. | [test_component_entries_kvm.py](../runtime/tests/test_component_entries_kvm.py) |
| Real ELF/library compatibility; live migration is covered in KVM. | [test_component_epoch.py](../runtime/tests/test_component_epoch.py) |
| Owned-layout epochs through the shared component library and command. | [test_component_epoch_kvm.py](../runtime/tests/test_component_epoch_kvm.py) |
| Real inode_operations bindings through the component library and command. | [test_component_inode_kvm.py](../runtime/tests/test_component_inode_kvm.py) |
| Real component object/skeleton load and one-transaction global links. | [test_component_native_kvm.py](../runtime/tests/test_component_native_kvm.py) |
| Real Linux file table plus direct and delegated creation callbacks. | [test_component_open_kvm.py](../runtime/tests/test_component_open_kvm.py) |
| Real socket operations with verified scalar members and native cleanup. | [test_component_socket_kvm.py](../runtime/tests/test_component_socket_kvm.py) |
| Real source-built component module installation, binding and retirement. | [test_component_source_kvm.py](../runtime/tests/test_component_source_kvm.py) |
| Real component object/skeleton load and one-transaction global links. | [test_component_tables_kvm.py](../runtime/tests/test_component_tables_kvm.py) |
| Real ELF/skeleton controls; kernel execution is in the KVM companion. | [test_component_version.py](../runtime/tests/test_component_version.py) |
| Real component object/skeleton load and one-transaction global links. | [test_component_version_kvm.py](../runtime/tests/test_component_version_kvm.py) |
| Aligned native context loads retain pointer identity and native byte values. | [test_context_slot_kvm.py](../runtime/tests/test_context_slot_kvm.py) |
| The compiler emits standard relocations and refuses escaping layouts. | [test_core_fields.py](../runtime/tests/test_core_fields.py) |
| Standard CO-RE relocates changed source offsets against live module BTF. | [test_core_fields_kvm.py](../runtime/tests/test_core_fields_kvm.py) |
| The production compiler selects E; native and BPF wait for the same producer. | [test_default_scope_compiler_kvm.py](../runtime/tests/test_default_scope_compiler_kvm.py) |
| Dynamic live populations migrate through verified and native callbacks. | [test_dynamic_epoch_kvm.py](../runtime/tests/test_dynamic_epoch_kvm.py) |
| Real BPF entry-link transactions; consumes source-built inputs in place. | [test_entry_link_kvm.py](../runtime/tests/test_entry_link_kvm.py) |
| BTF enum conversions execute in entry-link epochs, with a separate Native oracle. | [test_enum_epoch_kvm.py](../runtime/tests/test_enum_epoch_kvm.py) |
| Check whole-source range emission before adding its verifier consumer. | [test_field_range_compiler_kvm.py](../runtime/tests/test_field_range_compiler_kvm.py) |
| Check range reads and preservation at scalar, nested and opaque writes. | [test_field_range_kvm.py](../runtime/tests/test_field_range_kvm.py) |
| Use a production-emitted field fact on an actual native module object. | [test_field_range_native_kvm.py](../runtime/tests/test_field_range_native_kvm.py) |
| Generated BPF table objects bind one method and retain existing objects. | [test_generated_operations_kvm.py](../runtime/tests/test_generated_operations_kvm.py) |
| Verified source stores retain native storage, bounds and function authority. | [test_global_writes_kvm.py](../runtime/tests/test_global_writes_kvm.py) |
| L7: real overlay files and accepted sockets in separate containers. | [test_handle_binding_kvm.py](../runtime/tests/test_handle_binding_kvm.py) |
| Cgroup selection and concurrent container versions through image links. | [test_image_canary_kvm.py](../runtime/tests/test_image_canary_kvm.py) |
| One real image-link owner across multiple objects, with guaranteed restore. | [test_image_link_kvm.py](../runtime/tests/test_image_link_kvm.py) |
| A loader whose verifier run exhausts guest memory keeps its shard; the definition alone ends without a program. | [test_publish_image_kvm.py](../runtime/tests/test_publish_image_kvm.py) |
| Trusted native entry calls execute an unmodified Linux function's BPF body; prepared inputs and expected outcomes come from guest config. | [test_image_source_kvm.py](../runtime/tests/test_image_source_kvm.py) |
| Normal verifier acceptance and privileged retry, failed-object continuation with sibling publication/restoration, and retained-name KOperation relocation/execution on the installed Native and AOT images. | [test_image_tiers_kvm.py](../runtime/tests/test_image_tiers_kvm.py) |
| Keep workload comparisons separate from their timing columns. | [test_image_workloads.py](../runtime/tests/test_image_workloads.py) |
| The W3 runner on a partial entry-link fixture, not a whole eBPF kernel. | [test_image_workloads_kvm.py](../runtime/tests/test_image_workloads_kvm.py) |
| Observed missing imports may select checked declarations, never invent them. | [test_imports.py](../runtime/tests/test_imports.py) |
| Real KVM comparison of compiler-produced native sequences with shared C. | [test_inlineasm_codegen_kvm.py](../runtime/tests/test_inlineasm_codegen_kvm.py) |
| Verify and execute a bounded loop that exceeds the former work budget. | [test_instruction_budget_kvm.py](../runtime/tests/test_instruction_budget_kvm.py) |
| Exercise the shared BPF workload and its kernel-call error boundary. | [test_kernel_bpf.py](../runtime/tests/test_kernel_bpf.py) |
| Focused L6 rule decisions and real NET_RX callbacks; no image-wide claim. | [test_kernel_rule_kvm.py](../runtime/tests/test_kernel_rule_kvm.py) |
| Host diagnostics for guest timeout, parent death and group cleanup. | [test_kvm_guest.py](../runtime/tests/test_kvm_guest.py) |
| Scoped KVM lifecycle controls; reads an existing image in place. | [test_kvm_guest_kvm.py](../runtime/tests/test_kvm_guest_kvm.py) |
| Source-derived callback users publish together, preserving an unrelated type. | [test_layout_callbacks_kvm.py](../runtime/tests/test_layout_callbacks_kvm.py) |
| Source storage geometry agrees with typed native addresses in KVM. | [test_layout_populations_kvm.py](../runtime/tests/test_layout_populations_kvm.py) |
| Distinct source-user component objects publish through one layout epoch. | [test_layout_users_kvm.py](../runtime/tests/test_layout_users_kvm.py) |
| A deep verifier walk must preserve ancestor stack bounds checks. | [test_liveness_depth_kvm.py](../runtime/tests/test_liveness_depth_kvm.py) |
| Focused execution and bounds checks for heap-backed liveness masks. | [test_liveness_masks_kvm.py](../runtime/tests/test_liveness_masks_kvm.py) |
| Unannotated mandatory source reads impose checked read-only entry regions. | [test_mandatory_readonly_kvm.py](../runtime/tests/test_mandatory_readonly_kvm.py) |
| Compare the shared constant/dynamic overlap lowering with native memmove. | [test_memory_move_kvm.py](../runtime/tests/test_memory_move_kvm.py) |
| A discovered component replaces its unpatchable internal chain together. | [test_minimal_components_kvm.py](../runtime/tests/test_minimal_components_kvm.py) |
| Global publication of direct entries and operations tables in real KVM. | [test_mixed_entry_kvm.py](../runtime/tests/test_mixed_entry_kvm.py) |
| Module type contracts retain namespaces and hold the type provider alive. | [test_module_arguments_kvm.py](../runtime/tests/test_module_arguments_kvm.py) |
| Real Clang/LLVM controls for native source entry extraction (host diagnostics). | [test_native_build.py](../runtime/tests/test_native_build.py) |
| Direct native calls share checked prototype contracts with typed callbacks. | [test_native_call_kvm.py](../runtime/tests/test_native_call_kvm.py) |
| Run an unchanged Linux RCU wrapper through its verified source entry. | [test_native_call_linux_kvm.py](../runtime/tests/test_native_call_linux_kvm.py) |
| Native provider verifier controls and compiler contract inference in KVM. | [test_native_memory_contracts_kvm.py](../runtime/tests/test_native_memory_contracts_kvm.py) |
| The compiler/JIT handoff retains exact x86 bytes and Linux patch records. | [test_native_sequence_format.py](../runtime/tests/test_native_sequence_format.py) |
| Compare the trusted native-sequence JIT with native x86 code in KVM. | [test_native_sequence_kvm.py](../runtime/tests/test_native_sequence_kvm.py) |
| Checked NULL results cross native entries without granting memory access. | [test_null_result_kvm.py](../runtime/tests/test_null_result_kvm.py) |
| First-access migration has bounded one-object workspaces and Native owner lifetime. | [test_object_epoch_kvm.py](../runtime/tests/test_object_epoch_kvm.py) |
| Generated cached-side accesses execute as Native L1 program versions. | [test_object_fields_kvm.py](../runtime/tests/test_object_fields_kvm.py) |
| Real livepatch side storage, under a supplied Native owner lifetime. | [test_object_side_kvm.py](../runtime/tests/test_object_side_kvm.py) |
| Independent global operations links compose in the kernel, in real KVM. | [test_operations_composition_kvm.py](../runtime/tests/test_operations_composition_kvm.py) |
| BTF-generated operation objects and creation-time bindings in real KVM. | [test_operations_entry_kvm.py](../runtime/tests/test_operations_entry_kvm.py) |
| Verified JIT epoch callbacks retain a declared native conversion boundary. | [test_owned_epoch_bpf_kvm.py](../runtime/tests/test_owned_epoch_bpf_kvm.py) |
| Owned-layout migration through entry-link update in real KVM. | [test_owned_epoch_kvm.py](../runtime/tests/test_owned_epoch_kvm.py) |
| Load compiler-tagged scalar writes through actual kernel-BTF pointers. | [test_owned_native_compiler_kvm.py](../runtime/tests/test_owned_native_compiler_kvm.py) |
| Exercise the upstream owned-scalar rule and its unchanged typed accesses. | [test_owned_scalar_kvm.py](../runtime/tests/test_owned_scalar_kvm.py) |
| Compile ownership from source, then verify and execute with its emitted tag. | [test_owned_type_compiler_kvm.py](../runtime/tests/test_owned_type_compiler_kvm.py) |
| Relocated record arguments use the original native pointer interface. | [test_pointer_core_kvm.py](../runtime/tests/test_pointer_core_kvm.py) |
| Under safe, typed native pointer cells retain only untrusted read permission; livepatch admission is compared load-only. | [test_pointer_globals_kvm.py](../runtime/tests/test_pointer_globals_kvm.py) |
| Original scalar readers gain only upstream fault-safe read permission. | [test_primitive_readers_kvm.py](../runtime/tests/test_primitive_readers_kvm.py) |
| Layout changes publish all private holders without patching the member. | [test_private_layout_users.py](../runtime/tests/test_private_layout_users.py) |
| Matched individual and bundled loads use the same real kernel contexts. | [test_program_context_kvm.py](../runtime/tests/test_program_context_kvm.py) |
| L8: actual mm mappings, ext4/overlay sharing, inherited work and rollback; explicit per-file guest config. | [test_ptview_kvm.py](../runtime/tests/test_ptview_kvm.py) |
| Fixed read-only global contracts retain bounds and caller provenance. | [test_readonly_argument_kvm.py](../runtime/tests/test_readonly_argument_kvm.py) |
| Preserve checked result lifetimes without promoting borrowed arguments. | [test_readonly_chain_kvm.py](../runtime/tests/test_readonly_chain_kvm.py) |
| Permanent read-only results cross real native entries without map lifetimes. | [test_readonly_entry_kvm.py](../runtime/tests/test_readonly_entry_kvm.py) |
| Checked results retain in-place permanent kernel data, never init storage. | [test_readonly_native_kvm.py](../runtime/tests/test_readonly_native_kvm.py) |
| A single production emission checks read-only scalar byte profiles. | [test_readonly_profile_kvm.py](../runtime/tests/test_readonly_profile_kvm.py) |
| Checked buffer results retain bounds, read-only rights and stable storage. | [test_readonly_result_kvm.py](../runtime/tests/test_readonly_result_kvm.py) |
| Read-only record interfaces keep typed fields and reject write/trust escalation. | [test_record_readers_kvm.py](../runtime/tests/test_record_readers_kvm.py) |
| Forward mandatory source memory requirements without changing instructions. | [test_required_call_kvm.py](../runtime/tests/test_required_call_kvm.py) |
| Retained source requirements compose across separately compiled members. | [test_required_declaration_kvm.py](../runtime/tests/test_required_declaration_kvm.py) |
| Forward checked source BTF preconditions without optimizer assumptions. | [test_required_explicit_kvm.py](../runtime/tests/test_required_explicit_kvm.py) |
| Native scalar context assumptions keep one checked object and its bounds. | [test_scalar_context_kvm.py](../runtime/tests/test_scalar_context_kvm.py) |
| Complete scalar result objects retain native bounds, lifetime and layout. | [test_scalar_result_kvm.py](../runtime/tests/test_scalar_result_kvm.py) |
| Export sectioned source bodies with the real kernel JIT, link and execute; explicit guest-config tool selections feed shared preparation. | [test_section_metadata_kvm.py](../runtime/tests/test_section_metadata_kvm.py) |
| Static side fields preserve native aliases and state across a real update. | [test_side_fields_kvm.py](../runtime/tests/test_side_fields_kvm.py) |
| Keep safety checking when the pending verifier-state budget grows. | [test_state_budget_kvm.py](../runtime/tests/test_state_budget_kvm.py) |
| Compiler-derived original static populations use the existing live epoch. | [test_static_roots_kvm.py](../runtime/tests/test_static_roots_kvm.py) |
| Original kernel storage through runtime binding and AOT object linking. | [test_storage_symbols_kvm.py](../runtime/tests/test_storage_symbols_kvm.py) |
| Trusted source pointer refinements keep the native value calling convention. | [test_tier_abi_kvm.py](../runtime/tests/test_tier_abi_kvm.py) |
| W1: privileged preparation and execution from explicit guest-config inputs without a verifier safety claim. | [test_trusted_load_kvm.py](../runtime/tests/test_trusted_load_kvm.py) |
| Check field requests and operator grants without running task-field writers. | [test_type_authority_kvm.py](../runtime/tests/test_type_authority_kvm.py) |
| Core read-only result records keep typed pointer fields and native lifetime. | [test_typed_result_kvm.py](../runtime/tests/test_typed_result_kvm.py) |
| Actual verifier helper keeps ABI mappings and cached proof facts distinct. | [test_unused_arguments.py](../runtime/tests/test_unused_arguments.py) |
| Unread pointer formals grant no capability and keep explicit roles checked. | [test_unused_arguments_kvm.py](../runtime/tests/test_unused_arguments_kvm.py) |
| Real liveness bitmap code preserves byte ranges without large C frames. | [test_verifier_stack_masks.py](../runtime/tests/test_verifier_stack_masks.py) |
| Exercise tier abi fixture controls. | [tier_abi_fixture.c](../runtime/tests/tier_abi_fixture.c) |
| Exercise trusted load check controls; entry points `check`, `load`, `inspect`. | [trusted_load_check.c](../runtime/tests/trusted_load_check.c) |
| Exercise trusted load fixture controls. | [trusted_load_fixture.c](../runtime/tests/trusted_load_fixture.c) |
| Exercise type user check controls; entry points `check`, `put`, `state`. | [type_user_check.c](../runtime/tests/type_user_check.c) |
| Exercise type user fixture controls; entry points `v_users_pause`, `prepare`, `commit`. | [type_user_fixture.c](../runtime/tests/type_user_fixture.c) |
| Exercise type user functions controls; entry points `v_users_pause`. | [type_user_functions.c](../runtime/tests/type_user_functions.c) |
| Exercise type user host controls; entry points `v_users_pause`, `main`. | [type_user_host.c](../runtime/tests/type_user_host.c) |
| Exercise type user layout controls. | [type_user_layout.h](../runtime/tests/type_user_layout.h) |
| Exercise type user offset controls. | [type_user_offset.c](../runtime/tests/type_user_offset.c) |
| Real typed storage, shared by the original functions and both generations. | [type_user_storage.c](../runtime/tests/type_user_storage.c) |
| Exercise unused arguments.bpf controls; entry points `ignored`, `leaf`, `entry`. | [unused_arguments.bpf.c](../runtime/tests/unused_arguments.bpf.c) |
| Exercise unused arguments attach.bpf controls; entry points `ignored`, `entry`, `replacement`. | [unused_arguments_attach.bpf.c](../runtime/tests/unused_arguments_attach.bpf.c) |
| SOCKET_FILTER needs packet input even when its source body ignores it. | [unused_arguments_attach_check.c](../runtime/tests/unused_arguments_attach_check.c) |
| Exercise the actual ABI/liveness eligibility predicate, not BPF acceptance. | [unused_arguments_unit.c](../runtime/tests/unused_arguments_unit.c) |
| Exercise the kernel's actual bitmap and range functions against byte ranges. | [verifier_stack_masks.c](../runtime/tests/verifier_stack_masks.c) |
| Exercise workqueue trace controls; entry points `rt_workqueue_trace_begin`, `rt_workqueue_trace_end`. | [workqueue_trace.h](../runtime/tests/workqueue_trace.h) |

### runtime/tests/fixtures

| Job | Module |
|---|---|
| Small C6 JIT/ELF fixtures; no production instruction selection. | [asmjit.py](../runtime/tests/fixtures/asmjit.py) |
| The same source is compiled natively and through the LLVM BPF backend. | [inlineasm_cases.h](../runtime/tests/fixtures/inlineasm_cases.h) |
| Test input adapter: preserve every body and retarget the fixture's scalar ABI. | [inlineasm_retarget.cpp](../runtime/tests/fixtures/inlineasm_retarget.cpp) |
| A real C aggregate assignment emits a volatile LLVM memcpy. | [memory_move.h](../runtime/tests/fixtures/memory_move.h) |
| Reproduce the small C6 wire-format fixture; no product code generation. | [native_sequence_object.py](../runtime/tests/fixtures/native_sequence_object.py) |

### tools/aot

| Job | Module |
|---|---|
| Retire orphan native side code after its original body is replaced. | [alternatives.py](../tools/aot/alternatives.py) |
| Resolve retained LLVM's symbolic KOperations against the target image and union each shared IR group's root bindings before emitting one object, preserving its mutable data maps across roots. Optional retention restores/binds/compresses each group with stable entry ordering; an explicit index offset separates retry objects from retained successes. | [bind_koperations.py](../tools/aot/bind_koperations.py) |
| Rebind one KOperation's ID/payload in census and the backend, and normalize each source module before provider imports merge their ID tables. | [koperation_rebind.h](../tools/componentizer/plan/koperation_rebind.h) |
| Replay one retained verification batch or its short plan through the current loader; report actual rows, recorded tiers, OOM evidence and retained baseline admissions without changing the source census. | [batch_control.py](../tools/aot/batch_control.py) |
| Select boot milestones from Linux's sections and initcall relocations. | [boot_scope.py](../tools/aot/boot_scope.py) |
| Count same-name-same-offset VAR duplicates per DATASEC in a built image's BTF; the kernel rejects the .data one, so a bootable image reads 0. One-off diagnostic for the 2026-11-20 duplicate-VAR defect; no pipeline step runs it. | [btf-duplicate-vars.py](../experiments/aot/btf-duplicate-vars.py) |
| Bind materialized BTF IDs to the final image, never to the build guest. | [btf.py](../tools/aot/btf.py) |
| Resolve A1's symbolic scalar IDs with the image's ordinary libbpf reader. | [btf_ids.c](../tools/aot/btf_ids.c) |
| Build native and AOT kernels with Kbuild, completing Native detached BTF storage before linking; compile focused objects with the same configuration and LLVM recipe without replacing installed images. | [build.py](../tools/aot/build.py) |
| Build A1 guest artifacts together through CMake against the producer kernel's userspace SDK. | [build_export.py](../tools/aot/build_export.py) |
| Carry the census compiler's bound runtime captures into its AOT manifest. | [capture_sites.py](../tools/aot/capture_sites.py) |
| Prepare AOT load bodies directly from Source results; import providers from retained lowered IR on demand, without a full preliminary packaging pass; refresh existing nominal object inputs after Native ABI/debug-layout restoration. Retained make readers pass reuse-providers so packaging imports existing lowered IR without starting Source production. | [census.py](../tools/aot/census.py) |
| Admit and export a census in bounded build guests, checkpoint actual rows after each completed batch, retain kernel-image file identity in batch receipts, and join manifests. The unreachable capacity wait is preserved in [archive/tools/aot](../archive/tools/aot/README.md). Report paper-target tiers, first refusals, separate load-budget outcomes and a private-prototype diagnostic arm; verified-origins uses shared verifier_diagnostics for observed pointer origins and code bytes. | [census_export.py](../tools/aot/census_export.py) |
| Rank all AOT census failures by the phase that actually refused a body. | [census_report.py](../tools/aot/census_report.py) |
| Prepare an already lowered census unit for build-time admission and export. | [census_unit.cpp](../tools/aot/census_unit.cpp) |
| Identify constants whose source explicitly permits private copies. | [constant_names.cpp](../tools/aot/constant_names.cpp) |
| Bind address-insignificant source constants to final-image ELF data pools. | [constant_pools.py](../tools/aot/constant_pools.py) |
| Shared pyelftools ELF reads, bpftool BTF inspection with an optional per-call search path, and the AOT relocatable editor; retained per-CPU comparisons pass their captured-tool path without changing process PATH. | [elf.py](../tools/aot/elf.py); [percpu_compare.py](../tools/aot/percpu_compare.py) |
| Export a focused source-function batch through the image's verifier and JIT. | [export.py](../tools/aot/export.py) |
| Read LLVM's ELF stack-size metadata without starting readelf per unit. | [frames.py](../tools/aot/frames.py) |
| Clang -ffunction-sections does not split explicitly placed kernel bodies. | [function_sections.cpp](../tools/aot/function_sections.cpp) |
| Finish objects emitted by the image's x86 BPF JIT with native patch tables. | [jit.py](../tools/aot/jit.py) |
| Bind compiler KOperation names and declared payload ID fields to image BTF. | [koperation_ids.c](../tools/aot/koperation_ids.c) |
| Kbuild LD wrapper: replace sections before the existing objtool invocation. | [ld.py](../tools/aot/ld.py) |
| Replace native function sections before the normal vmlinux link. | [link.py](../tools/aot/link.py) |
| Turn the build guest's A1 export records into linker input. | [manifest.py](../tools/aot/manifest.py) |
| The census uses an offset result for closed writer calls. An ELF symbol is also callable by native Linux, so expose the original pointer and remove the corresponding compiler-owned decoder at each retained direct caller. | [native_cursor_abi.h](../tools/aot/native_cursor_abi.h) |
| Enumerate actual native BTF call targets for census source resolution. | [native_functions.c](../tools/aot/native_functions.c) |
| Read the compiler's integer-result storage grammar, rather than guessing a result from a particular store which optimization can split into fields. | [native_result_abi.h](../tools/aot/native_result_abi.h) |
| Keep emitted bodies eligible; their source origin does not change the JIT verdict. | [native_scope.py](../tools/aot/native_scope.py) |
| Place unmatched allocated inputs inside Linux's existing memory ranges. | [native_sections.py](../tools/aot/native_sections.py) |
| Carry native-sequence ELF records from the shared JIT into an A1 object. | [native_sequence.py](../tools/aot/native_sequence.py) |
| Build and run the small C6 native-sequence differential fixture in KVM. | [native_sequence_probe.py](../tools/aot/native_sequence_probe.py) |
| Reverse the recorded finite-pointer result codec. Pointer PHIs/selects use the same edges and conditions as the encoded result; no new condition runs. | [native_symbol_abi.h](../tools/aot/native_symbol_abi.h) |
| Load A1 objects through Linux's real alternatives/static-key/static-call patchers. | [patch_probe.py](../tools/aot/patch_probe.py) |
| Restore source section placement for AOT definitions and derived helpers. | [place_sections.py](../tools/aot/place_sections.py) |
| Prepare an AOT export batch from the retained whole-image source inputs; share ordered object/frame input selection between census batches and live transactions. | [prepare.py](../tools/aot/prepare.py) |
| Prepare pools and target KOperation bindings in one reusable input directory. | [prepare_image_inputs.py](../tools/aot/prepare_image_inputs.py) |
| Resolve compiled callees absent from the producer's native BTF namespace. | [prepare_imports.py](../tools/aot/prepare_imports.py) |
| Re-emit prepared boot inputs with a repaired upstream BPF backend. | [reemit.py](../tools/aot/reemit.py) |
| Import each relocatable JIT object once and split shared text while preserving PC-relative fields and native entry placement. | [replace.py](../tools/aot/replace.py) |
| Configure an AOT kernel rung in its one reusable Kbuild directory. | [rung.py](../tools/aot/rung.py) |
| Read the source section records carried through the LLVM BPF backend. | [sections.py](../tools/aot/sections.py) |
| Resolve absent native imports from the census's already compiled bodies. | [source_imports.cpp](../tools/aot/source_imports.cpp) |
| Close absent/private callee imports with retained compiler bodies; discard native pointer operands only when the image source definition does not use the formal, so eliminated objects need no fabricated allocation. | [source_imports.h](../tools/aot/source_imports.h) |
| Recover original section metadata before the BPF admission object repacks it. | [source_sections.cpp](../tools/aot/source_sections.cpp) |
| The shared compiler binds retained KOperation calls before instruction selection. | [test_bind_koperations.py](../tools/aot/test_bind_koperations.py) |
| AOT packaging keeps boot bodies and their native call operands intact. | [test_census.py](../tools/aot/test_census.py) |
| A fresh configured source set reaches the ordinary compiler without a census. | [test_compile_class.py](../tools/aot/test_compile_class.py) |
| Reject the configuration mismatch observed in the first A1 image boot. | [test_export.py](../tools/aot/test_export.py) |
| Upstream LTO gives each special kernel function its own original section. | [test_function_sections.py](../tools/aot/test_function_sections.py) |
| The identity link must retain local calls, data references and init tables. | [test_link.py](../tools/aot/test_link.py) |
| A real ELF link keeps unknown assembly storage within native boot ranges. | [test_native_sections.py](../tools/aot/test_native_sections.py) |
| Rung function checks use the persistent make tree; host tests cover its inputs. | [test_rung.py](../tools/aot/test_rung.py) |
| An export placement failure must never publish a partial native fallback. | [test_section_refusals.py](../tools/aot/test_section_refusals.py) |
| New init definitions keep their lifetime without freeing escaped helpers. | [test_sections.py](../tools/aot/test_sections.py) |
| Trusted native varargs preserve the source call; ordinary proof still refuses. | [test_varargs.py](../tools/aot/test_varargs.py) |
| Locate PC-relative fields with the upstream kernel x86 decoder. | [x86.py](../tools/aot/x86.py) |
| Use the kernel's instruction decoder for native PC-relative field lengths. | [x86_length.c](../tools/aot/x86_length.c) |

### tools

| Job | Module |
|---|---|
| Compiler driver: run an area command or import componentizer as a library. | [compiler.py](../tools/compiler.py) |
| Component lifecycle and image launcher. | [runtime/cli.py](../runtime/cli.py) |

### tools/componentizer/abi

| Job | Module |
|---|---|
| Describe generated ABI parameters so LLVM emits valid defined-function BTF. | [abi_debug_pass.cpp](../tools/componentizer/abi/abi_debug_pass.cpp) |
| IPO can drop an integer result when every caller ignores it. Retain the actual C prototype; an original void prototype supplies no such evidence. | [discarded_result_abi.h](../tools/componentizer/abi/discarded_result_abi.h) |
| Full source signatures can feed the existing sixteen-argument scalar packet boundary. This is evidence capture, before choosing its five-register ABI. | [native_constant_formals.h](../tools/componentizer/abi/native_constant_formals.h) |
| AOT functions use the native call ABI from boot. Keep pointer results as pointers before optimization, so all uses retain their source meaning. The verifier still decides whether that ABI is verified or trusted. | [native_pointer_results.h](../tools/componentizer/abi/native_pointer_results.h) |
| Specialize direct calls with available bodies before the native cut. The source SysV ABI puts integer/pointer varargs in six 8-byte GP slots, then 8-byte stack slots. Clang's body already decodes that va_list layout; keep those operations and materialize its two backing areas from typed formals. Floating/aggregate arguments and other… | [variadic_abi.h](../tools/componentizer/abi/variadic_abi.h) |

### tools/componentizer

| Job | Module |
|---|---|
| Shared context closure for configured source and LLVM binding discovery. | [binding_domains.cpp](../tools/componentizer/binding_domains.cpp) |
| Analyze enclosing-record read addresses without manufacturing authority. | [btf_container_pass.cpp](../tools/componentizer/btf_container_pass.cpp) |
| Source BTF lookup for compiler analyses. This creates no runtime binding. | [btf_image.h](../tools/componentizer/btf_image.h) |
| Shared source BTF/debug matching. These are source type descriptions, not verifier provenance, bounds, ownership, or permission to call a function. | [btf_image_types.h](../tools/componentizer/btf_image_types.h) |
| Recover source type descriptions from matching-image BTF. These descriptions are not verifier provenance, allocation bounds, ownership or pointer trust. | [btf_type_pass.cpp](../tools/componentizer/btf_type_pass.cpp) |
| Keep emitted BTF callable visibility consistent with LLVM internalization. | [debug_linkage.h](../tools/componentizer/debug_linkage.h) |
| Command dispatch only; compiler options and build recipes live in each area. | [driver.py](../tools/componentizer/driver.py) |
| Both source preparation's symbolic assignments and the component linker's address-equality witnesses require the same physical storage agreement. | [linker_data_aliases.h](../tools/componentizer/linker_data_aliases.h) |
| Callable inventories contain one complete symbol per line. Whitespace at the edges is transport formatting; whitespace inside a name is retained. | [native_import_names.h](../tools/componentizer/native_import_names.h) |
| Keep one native spelling in ELF, DWARF and the BTF built from DWARF. Both native-source and AOT producers call this after whole-image LTO. | [native_linkage_metadata.h](../tools/componentizer/native_linkage_metadata.h) |
| Read-only link analysis: copying a table must not change pointer comparisons. | [operations_tables.cpp](../tools/componentizer/operations_tables.cpp) |
| Configured commands run in their build directory. A relative header name must not later be resolved in the linker's unrelated working directory. | [source_identity.h](../tools/componentizer/source_identity.h) |
| Carry original C return-type metadata through the ebpfos-source-return-types LLVM pass. | [source_return_types.cpp](../tools/componentizer/source_return_types.cpp) |

### tools/componentizer/btf

| Job | Module |
|---|---|
| Clang can split an array initializer into a packed record containing its nonzero prefix and zero-filled tail. Compare the contiguous element runs, preserving each element's existing type check, including pointer slots. The caller checks the complete native array's extent first. | [array_storage_segments.h](../tools/componentizer/btf/array_storage_segments.h) |
| Discover binding shapes, without an interface-name list or an admission gate. | [binding_points.cpp](../tools/componentizer/btf/binding_points.cpp) |
| libbpf's mode(byte) spelling forces signed char even for an unsigned BTF enum. Preserve the actual width and signedness with a fixed underlying type. Query names through the same dumper so renamed duplicate tags stay distinct. Anonymous enum definitions retain libbpf's spelling and still face the ordinary logical-source and… | [btf_c_enums.h](../tools/componentizer/btf/btf_c_enums.h) |
| BTF's zero array count cannot distinguish a GNU zero-element array from a C flexible array. Retain that distinction from the source debug type; offsets alone must not relax an import contract. C++ observers use zero-sized arrays because they do not construct or access any flexible payload. | [btf_c_layouts.h](../tools/componentizer/btf/btf_c_layouts.h) |
| Use normal LLVM debug nodes so recovered prototypes reach LLVM's BTF emitter. Recursive records are cached before their members are imported. | [btf_debug_types.h](../tools/componentizer/btf/btf_debug_types.h) |
| Emit the actual prototype's type closure through libbpf, without C parsing. | [btf_header.c](../tools/componentizer/btf/btf_header.c) |
| Read BTF type shapes, function descriptions and type versions using libbpf; diagnostic field summaries retain nominal identities without recursive graph expansion. | [btf_model.cpp](../tools/componentizer/btf/btf_model.cpp) |
| Provide BTF model interfaces, canonical JSON and shallow field descriptions; entry points `canonical`, `summaryShape`, `writeJson`. | [btf_model.h](../tools/componentizer/btf/btf_model.h) |
| Retained SROA locations describe a scalar member inside the original C object. Project only an exact integer member; keep the full witness intact. | [btf_object_layout.h](../tools/componentizer/btf/btf_object_layout.h) |
| Orchestrate the C++ BTF report tool; all type analysis stays in libbpf/C++. | [btf_report.py](../tools/componentizer/btf/btf_report.py) |
| Internal helpers for the LLVM matching-image BTF analysis. | [btf_storage_types.h](../tools/componentizer/btf/btf_storage_types.h) |
| Export BTF type versions and function descriptions as JSON, with a bounded field-summary mode for refusal diagnostics. | [btf_versions.cpp](../tools/componentizer/btf/btf_versions.cpp) |
| Provide build btf tools implementation. | [build-btf-tools.sh](../tools/componentizer/btf/build-btf-tools.sh) |
| Provide build btf types implementation. | [build-btf-types.sh](../tools/componentizer/btf/build-btf-types.sh) |
| Standalone field-ownership analysis, disconnected from the product pipeline. | [field_ownership.cpp](../verifier/tools/componentizer/btf/field_ownership.cpp) |
| Source debug types complete shapes which the image BTF did not retain. This is discovery only: neither type reader grants an execution contract. | [source_bindings.h](../tools/componentizer/btf/source_bindings.h) |
| Carry the source return view before ordinary inlining erases the C cast. | [source_return_types.h](../tools/componentizer/btf/source_return_types.h) |
| Standalone enum header round trips and source-graph controls, separate from frozen production import behavior. | [test_btf_c_enums.py](../verifier/test_btf_c_enums.py) |
| Run compiled BTF/version and field-owner tools on real Clang BTF fixtures. | [test_btf_cpp.py](../tools/componentizer/btf/test_btf_cpp.py) |
| A base containing only a void prototype distills to an empty base. | [test_btf_distill.c](../tools/componentizer/btf/test_btf_distill.c) |

### tools/componentizer/changes

| Job | Module |
|---|---|
| Source footprint only: effects belong to tools/componentizer/effects. | [function_spans.cpp](../tools/componentizer/changes/function_spans.cpp) |

### tools/componentizer/component_link

| Job | Module |
|---|---|
| Retain a source raw-spinlock region as an explicit, balanced stock RCU region too. The original lock, unlock and memory operations stay in place. No pointer state is asserted: the verifier checks the actual RCU calls, nullable loads, every field write and every later lifetime use. | [atomic_rcu_regions.h](../tools/componentizer/component_link/atomic_rcu_regions.h) |
| Provide build elf implementation. | [build-elf.sh](../tools/componentizer/component_link/build-elf.sh) |
| Provide build entry implementation. | [build-entry.sh](../tools/componentizer/component_link/build-entry.sh) |
| Provide build link units implementation. | [build-link-units.sh](../tools/componentizer/component_link/build-link-units.sh) |
| Adapt native-component builds to the shared tool command; forward explicit options after the output path, with the repository kernel as default. | [build-native-component.sh](../tools/componentizer/component_link/build-native-component.sh) |
| Provide build native version implementation. | [build-native-version.sh](../tools/componentizer/component_link/build-native-version.sh) |
| Provide build implementation. | [build.sh](../tools/componentizer/component_link/build.sh) |
| Build the C++ finite-symbol observer using the ordinary graph fixture. | [build_symbol_result_fixture.py](../tools/componentizer/component_link/build_symbol_result_fixture.py) |
| Compose a pure scalar policy with one existing checked stateful boundary. This checks the added code's effect shape; it is not a BPF verifier or a proof of the native boundary's semantic domain or shared-state invariants. | [call_argument_policy.cpp](../tools/componentizer/component_link/call_argument_policy.cpp) |
| Discover existing, read-only, typed Linux function-call cells from BTF/ELF. | [call_cells.cpp](../tools/componentizer/component_link/call_cells.cpp) |
| Provide callsite contracts compiler interfaces; entry points `observesPointerValue`, `inferCallsiteContracts`. | [callsite_contracts.h](../tools/componentizer/component_link/callsite_contracts.h) |
| A code address has no memory extent. A formal used only as an address value can use the integer register ABI. Indirect calls retain their pointer ABI. In particular, this does not turn data pointers into integers or grant the recipient any memory capability. Unsupported consumers retain their ABI. | [code_address_arguments.h](../tools/componentizer/component_link/code_address_arguments.h) |
| Function values in data need compiled definitions just as direct calls do. Follow only constants actually used by a body, including referenced data initializers; module retention lists and debug metadata are not body uses. | [code_dependencies.h](../tools/componentizer/component_link/code_dependencies.h) |
| Describe compiled imports with their provider's physical BPF prototype, after checking the original source ABI. An erased implementation result may be bound only when every direct caller discards the original C result. | [compiled_imports.cpp](../tools/componentizer/component_link/compiled_imports.cpp) |
| A compiler implementation function still has global BTF linkage, so its argument contract is checked independently. Its symbol is local to the producing unit, rather than a Linux export shared by separately compiled products. The attribute's nonempty value records an applied namespace. | [compiler_functions.h](../tools/componentizer/component_link/compiler_functions.h) |
| Identify only the scopes this compiler added around source atomic regions. The marker supplies no pointer fact or verifier permission. | [compiler_rcu_scopes.h](../tools/componentizer/component_link/compiler_rcu_scopes.h) |
| A C export can retain an optimized source interface with constant formals removed. Require the same complete original signature AND the same mapping of every original formal to a physical argument or scalar/null constant. DW_CC_nocall describes the private implementation, not the public C export. | [constant_imports.h](../tools/componentizer/component_link/constant_imports.h) |
| Place source members in caller context while preserving independently checked reader contracts. Making an untrusted reader static erases its BTF entry contract; an address reloaded from component storage then becomes a scalar at its next dereference. The reader body still verifies independently. | [context_object.cpp](../tools/componentizer/component_link/context_object.cpp) |
| Choosing caller-state verification or inlining must not erase a source interface obligation. Reuse the memory inliner's source proofs at every direct call. Address uses retain their independently checked contract. | [contextual_arguments.h](../tools/componentizer/component_link/contextual_arguments.h) |
| A descriptor can address a field through a loaded per-CPU pointer rather than the whole CPU-area template. Its offset belongs to that pointee. Matching source/native storage preserves the address expression; it grants no pointer, lifetime, NULL, field-write or CPU-index fact to the verifier. | [cpu_descriptor_storage.h](../tools/componentizer/component_link/cpu_descriptor_storage.h) |
| Coordinates belong to a particular Linux per-CPU allocation. Recover its original symbol and relative displacement, then bind that symbol once to the target image. Neither a neighboring allocation nor equal byte widths can replace the original C storage layout and pointer qualifications. | [cpu_relocations.h](../tools/componentizer/component_link/cpu_relocations.h) |
| Bootstrap/compiler use of libbpf's standard BPF static linker,with compiler Native-sequence byte-offset relocation across concatenated metadata sections; libbpf decides ELF link outcomes directly, without a separate project-specific callable admission gate. | [elf_link.cpp](../tools/componentizer/component_link/elf_link.cpp) |
| Prepare BPF objects for libbpf's ordinary ELF linker. Constant scalar division uses the shared LLVM BPF backend cost policy rather than a separate runtime IR rewrite. | [elf_prepare.cpp](../tools/componentizer/component_link/elf_prepare.cpp) |
| Discover component entry holders from original LLVM IR; describe their native attachment prototypes from the execution image's BTF. Read-only. | [entry_plan.cpp](../tools/componentizer/component_link/entry_plan.cpp) |
| Discover existing native entry trace sites for the register-compatible set. | [entry_points.cpp](../tools/componentizer/component_link/entry_points.cpp) |
| Import the actual stock exception prototype. The caller separately checks ORC availability and callback reachability before introducing this effect. | [exception_paths.h](../tools/componentizer/component_link/exception_paths.h) |
| Export selected, internally optimized functions through the source C ABI. The default keeps the implementation's convention; --inline-entry emits one C body and updates its existing direct callers at compile time. | [export_abi.cpp](../tools/componentizer/component_link/export_abi.cpp) |
| Relocate exact source write declarations between equal native storage layouts. This supplies field permissions, never a call ABI or pointer fact. | [field_relocate.cpp](../tools/componentizer/component_link/field_relocate.cpp) |
| GlobalOpt splits record storage but leaves each scalar's dbg expression attached to the original record. LLVM's BTF emitter ignores that fragment and emits an oversized VAR. Describe the exact field at the new storage, keeping the original source binding separately. No memory access changes. | [global_fragment_debug.h](../tools/componentizer/component_link/global_fragment_debug.h) |
| Resolve retained typed IR against an execution image before ELF emission. Only image-local instruction bindings and named per-CPU coordinates change. | [image_link.cpp](../tools/componentizer/component_link/image_link.cpp) |
| Provide import abi compiler interfaces; entry points `compiledInputExtensionABI`, `completeArgumentRecord`, `completeArgumentRecords`. | [import_abi.h](../tools/componentizer/component_link/import_abi.h) |
| Import readonly native bodies from retained IR using the target image BTF. | [import_readonly_bodies.cpp](../tools/componentizer/component_link/import_readonly_bodies.cpp) |
| Assemble compiled components; outside code stays a typed unresolved import. | [link.cpp](../tools/componentizer/component_link/link.cpp) |
| Source declarations and their surviving native copies, without BPF admission. | [link_units.cpp](../tools/componentizer/component_link/link_units.cpp) |
| Program info and types come from the same resident program, even if the caller supplied another object's metadata by mistake. | [loaded_exports.cpp](../tools/componentizer/component_link/loaded_exports.cpp) |
| Bootstrap/diagnostic description, never a runnable native route. The owning bpf_object must stay open while any of its descriptions are used. | [loaded_exports.h](../tools/componentizer/component_link/loaded_exports.h) |
| Preserve null exclusion through constant memory offsets and joins. A BTF argument extent is a minimum requirement, not the maximum allocation size: a static helper may receive a larger caller-owned buffer. The stock verifier checks these pointer calculations and the complete callee range, including whether an offset leaves the actual… | [memory_call_contracts.h](../tools/componentizer/component_link/memory_call_contracts.h) |
| Discover final native owners and transitive private copies without merging holders; retain group roots and compute one closure at a time before streaming it. Indirect target sets remain open native boundaries. | [minimal_components.h](../tools/componentizer/component_link/minimal_components.h) |
| Retain an entire source module, including its owned callback/data tables. This is source selection only, before the normal compiler and verifier. | [module_scope.cpp](../tools/componentizer/component_link/module_scope.cpp) |
| BTF producers can coalesce fixed C array dimensions differently. Detect that representation difference only after the complete parameter layout has matched. This supplies no new element type, byte extent or capability. | [native_array_shapes.h](../tools/componentizer/component_link/native_array_shapes.h) |
| Find candidate warning records and retain their full-table ordinals. | [warning_sites.py](../tools/componentizer/component_link/warning_sites.py) |
| Lower returning, no-message once warnings to constant site requests before object emission. | [returning_warnings.h](../tools/componentizer/component_link/returning_warnings.h) |
| Package compiler-selected resident bodies as one ordinary libbpf object. | [native_component.cpp](../tools/componentizer/component_link/native_component.cpp) |
| A void/primitive input tagged solely untrusted has zero memory extent in ordinary global verification. Reuse scalar address words at a native entry with no compiled callers; retain all instructions and reverify every use. Typed objects and stronger argument contracts keep their original interface. | [native_entry_addresses.h](../tools/componentizer/component_link/native_entry_addresses.h) |
| Compile against an explicitly selected native entry's existing interface. This narrows the global BPF precondition; it does not bless its callers. Source offsets and types stay intact. The ordinary verifier checks the body and every BPF caller; the native linker checks these requirements too. | [native_entry_contracts.h](../tools/componentizer/component_link/native_entry_contracts.h) |
| Lowered memory graphs can erase concrete pointees to void or generated writer buffers. Recover only the type already shared by the saved source signature and actual native prototype. Preserve every supported argument tag and reverify normally; no instruction or writer row is added. | [native_entry_pointees.h](../tools/componentizer/component_link/native_entry_pointees.h) |
| Read the same optional compiler table consumed by L1. Membership reserves an instruction; entry ABI, live text and verifier/context checks stay separate. | [native_entry_slots.h](../tools/componentizer/component_link/native_entry_slots.h) |
| A copied pointer embeds no pointee offsets. Inspect its complete use graph: only full-word stores, equality, representation-preserving copies and independently checked forwarding calls qualify. The ordinary verifier still checks every destination, stored value and callee argument contract. | [native_pointer_transport.h](../tools/componentizer/component_link/native_pointer_transport.h) |
| A bare OS entry has no BPF runner supplying an implicit RCU interval. Give a nonblocking pointer/current-task access its own interval. This adds ordinary stock kfunc calls, no pointer facts: the verifier still checks every load, derived lifetime, branch, write authority and release. Plain integer stores add no blocking call or… | [native_query_scopes.h](../tools/componentizer/component_link/native_query_scopes.h) |
| Import real C readers, rather than reinterpret their unsized native pointer interface as bounded memory. Every imported access remains ordinary IR and is checked in its caller. There is no library-name or byte-pattern recipe. | [native_readonly_bodies.h](../tools/componentizer/component_link/native_readonly_bodies.h) |
| A native suffix supplies no values or capabilities to a shorter compiled prefix. Keep this form within ordinary scalar/pointer C register classes. | [native_register_prefix.h](../tools/componentizer/component_link/native_register_prefix.h) |
| Provide native scalar record abi compiler interfaces; entry points `scalarRecordTags`, `scalarRecordTypeTags`, `scalarRecordWordType`. | [native_scalar_record_abi.h](../tools/componentizer/component_link/native_scalar_record_abi.h) |
| Check the original logical records and each existing scalar projection. Reordered fragments must not be accepted merely because widths agree. | [native_scalar_record_registers.h](../tools/componentizer/component_link/native_scalar_record_registers.h) |
| This input is an address,not readable/writable object storage. Normal global verification retains untrusted probe-only access and zero memory extent. | [native_untrusted_address.h](../tools/componentizer/component_link/native_untrusted_address.h) |
| Extract selected native entry bodies and preserve module assembly; ordinary backend/linker resolves imports. | [native_version.cpp](../tools/componentizer/component_link/native_version.cpp) |
| Linking can first expose a compiled consumer's checked object requirement. Reuse the source/layout analysis to make it a precondition of its forwarder; every caller still has to satisfy that requirement. Pointer loads acquire no lifetime or trust, and explicit source contracts remain in force. | [object_arguments.h](../tools/componentizer/component_link/object_arguments.h) |
| A named incomplete pointee supplies identity, never an object extent. | [opaque_address.h](../tools/componentizer/component_link/opaque_address.h) |
| Source composition can forward an incomplete C record through real source definitions without needing its layout. Prove every use reaches only base pointer equality. A declaration, escape, access or recursive forwarding keeps the ordinary complete-record requirement; call memory attributes prove none of these properties. This grants… | [opaque_source_identity.h](../tools/componentizer/component_link/opaque_source_identity.h) |
| LLVM's BPF backend expands 64-bit checked multiplication into a wide libcall after IR passes have run. Keep both intrinsic results explicit in ordinary scalar IR instead; neither a call ABI nor wide arithmetic is needed. | [overflow_results.h](../tools/componentizer/component_link/overflow_results.h) |
| Retain source parameter annotations and project IPO's physical arguments from whole debug values, including entry-local pointer fields after extraction; preserve the original source ABI separately. | [parameter_debug.h](../tools/componentizer/component_link/parameter_debug.h) |
| Keep original pointer operands on distinct source paths through a terminal write region. Equal address bits do not establish interchangeable allocation provenance. Clone the actual acyclic suffix instead of substituting pointers. | [pointer_write_paths.h](../tools/componentizer/component_link/pointer_write_paths.h) |
| Remove unused trailing scalar formals from closed, compiler-private bodies. Keep pointer formals, source interfaces, checks and body computations intact. | [private_arguments.cpp](../tools/componentizer/component_link/private_arguments.cpp) |
| Describe physical registers and storage, without recovering C pointee contracts. Native declarations use this only when source DI is absent. | [private_subprograms.h](../tools/componentizer/component_link/private_subprograms.h) |
| IPO can remove an unused pointer to an incomplete C record. That missing source formal grants no object access to a surviving register. Recover a unique, ordered projection from the full original signature to the retained argument transport. Every surviving source type still needs its ordinary layout, and every physical pointer keeps… | [projected_record_arguments.h](../tools/componentizer/component_link/projected_record_arguments.h) |
| Recover an actual promoted pointer value from caller debug bindings, exact source field loads and ordinary call results with an existing whole-value C description. This describes an existing SSA argument without executable operations or new pointer authority. Enclosing C object descriptions, including inline activations, survive descendant inline aliases only for their exact zero-offset embedded subobjects. A call's existing result extent also reconciles complete-record and first-subobject views in the same activation. Union slots supply a description only when every view identifies the same pointer type. Missing or conflicting descriptions, machine-operation results, disagreeing union views and padding remain unresolved. | [promoted_pointer_debug.h](../tools/componentizer/component_link/promoted_pointer_debug.h) |
| Whole-record representation copies need the original byte extent, not nominal field access. Recover only compiler-inferred roles and recheck the actual copy graph; ownership, qualifiers and explicit profiles stay intact. | [record_representation_readers.h](../tools/componentizer/component_link/record_representation_readers.h) |
| A source-target aggregate register ABI need not match the BPF frontend ABI. For bound direct-call helpers ordinary LLVM inlining removes those calls while keeping the complete source body and its debug scopes. A noinline size/stack hint cannot make this source ABI callable on BPF; admission still checks the resulting body and stack… | [register_results.h](../tools/componentizer/component_link/register_results.h) |
| Earlier retained units identify compiler-added atomic scopes on the function, but lack per-call identities. Recover an identity only from a complete, single-lock CFG and the checked native acquire/release calls. Neither the function marker nor an adjacent RCU call establishes protection. | [retained_rcu_scopes.h](../tools/componentizer/component_link/retained_rcu_scopes.h) |
| Keep whole-image scalar facts for optimization, without requiring a BTF range extension at the compiled entry. Removing an inferred precondition makes the ordinary verifier check every scalar input. It changes neither instructions nor pointer contracts, and supplies no narrower initial state. | [scalar_entry_proofs.h](../tools/componentizer/component_link/scalar_entry_proofs.h) |
| A complete scalar-only read graph needs ordinary memory, not a nominal typed object. Recover only inferred roles, require a source-mandatory access, and retain every operation for ordinary bounds checking. | [scalar_object_readers.h](../tools/componentizer/component_link/scalar_object_readers.h) |
| A closed scalar-field writer needs its complete source byte extent, rather than nominal identity for unrelated pointer members. Complete NULL stores may clear unowned pointer representations without granting pointee access. Recheck every access; no retained extent substitutes for this use proof. Explicit source profiles stay intact.… | [scalar_object_writers.h](../tools/componentizer/component_link/scalar_object_writers.h) |
| Compiler placement evidence for explicit stock scope kfuncs, not a proof. Cyclic CFGs/call graphs and unequal exit effects remain unresolved. This is compiler placement evidence, never an admission proof. | [scopes.h](../tools/componentizer/component_link/scopes.h) |
| A fragment names one complete scalar field, not arbitrary storage bytes. Reject padding, overlapping alternatives, bitfields and annotated contracts. | [source_fragment_type.h](../tools/componentizer/component_link/source_fragment_type.h) |
| Stock BPF rejects borrowed-pointer spills from a callee into a caller frame. Ordinary inlining places the complete constructor in the allocating frame. | [stack_borrows.h](../tools/componentizer/component_link/stack_borrows.h) |
| Pointer targets retain nominal C identity and all qualifiers/contracts. A write to the pointer cell grants no permission to write its pointee. Stop at a named object, as the source object-layout classifier does; unrelated reachable objects need not share this layout version. | [storage_relocations.h](../tools/componentizer/component_link/storage_relocations.h) |
| First retain parameters that unoptimized producers leave only in debug intrinsics. The verifier checks calls against the emitted BTF contracts. | [subprograms.cpp](../tools/componentizer/component_link/subprograms.cpp) |
| LLVM private symbols may be omitted from ELF. Libbpf needs a FUNC symbol at every direct subprogram target. Internal linkage retains the symbol without making the helper an independently verified global or changing its body. | [subprograms.h](../tools/componentizer/component_link/subprograms.h) |
| A real compiled provider can return a selector for its original argument, NULL, or fixed data address. Retain the full source prototype and decode existing SSA pointers or data symbols; integer bits gain no pointer authority. | [symbol_result_import.h](../tools/componentizer/component_link/symbol_result_import.h) |
| Closed private caller paths to actual syscall roots. Native staged code only. | [task_routes.cpp](../tools/componentizer/component_link/task_routes.cpp) |
| Use the same real kernel-macro fixture as source context derivation. No source lock body executes in this compiler diagnostic. | [test_atomic_rcu_regions.cpp](../tools/componentizer/component_link/test_atomic_rcu_regions.cpp) |
| Recover callback type identity from actual named source table fields. | [test_callback_relocations.cpp](../tools/componentizer/component_link/test_callback_relocations.cpp) |
| Exercise test compiler functions controls; entry points `write`, `main`. | [test_compiler_functions.cpp](../tools/componentizer/component_link/test_compiler_functions.cpp) |
| Exercise test compiler rcu scopes controls; entry points `main`. | [test_compiler_rcu_scopes.cpp](../tools/componentizer/component_link/test_compiler_rcu_scopes.cpp) |
| Native type-identity controls, including image-local wrapper names. | [test_field_relocate.cpp](../tools/componentizer/component_link/test_field_relocate.cpp) |
| Build a source-IR fixture, then observe returned bytes/nullness without exporting address bits. Kernel function instructions remain unchanged. | [test_finite_data_result_fixture.cpp](../tools/componentizer/component_link/test_finite_data_result_fixture.cpp) |
| One INTEGER-record ABI family and independent raw-word state oracle. | [test_integer_record_abi.c](../tools/componentizer/component_link/test_integer_record_abi.c) |
| Exercise test native entry pointees controls; entry points `main`, `stream`. | [test_native_entry_pointees.cpp](../tools/componentizer/component_link/test_native_entry_pointees.cpp) |
| Exercise test native entry slots controls; entry points `main`. | [test_native_entry_slots.cpp](../tools/componentizer/component_link/test_native_entry_slots.cpp) |
| One family: fixed-count read-only comparisons through the actual image body. | [test_native_readonly_bodies.c](../tools/componentizer/component_link/test_native_readonly_bodies.c) |
| The native oracle is linked from selected, unchanged image C bodies. | [test_native_readonly_execute.c](../tools/componentizer/component_link/test_native_readonly_execute.c) |
| Exercise test opaque identity controls; entry points `main`. | [test_opaque_identity.cpp](../tools/componentizer/component_link/test_opaque_identity.cpp) |
| Call original IR on declaratively initialized private objects; observe pointers as object/offset pairs. This test supplies no native lifetime or context. | [test_pointer_graph_fixture.cpp](../tools/componentizer/component_link/test_pointer_graph_fixture.cpp) |
| Separate Linux native oracle or ordinary libbpf test-run, with every private object byte read back. Only declared graph pointer slots are normalized. | [test_pointer_graph_runner.cpp](../tools/componentizer/component_link/test_pointer_graph_runner.cpp) |
| Exercise test pointer write paths controls; entry points `main`. | [test_pointer_write_paths.cpp](../tools/componentizer/component_link/test_pointer_write_paths.cpp) |
| Build a source-IR fixture, then observe returned bytes/nullness without exporting address bits. Kernel function instructions remain unchanged. | [test_symbol_result_fixture.cpp](../tools/componentizer/component_link/test_symbol_result_fixture.cpp) |
| Exercise test undefined operand controls; entry points `main`. | [test_undefined_operand.cpp](../tools/componentizer/component_link/test_undefined_operand.cpp) |
| The original C signature and the current argument transport can have different arities after argument promotion. Retain the latter before address-word/packet rewrites, which preserve its argument positions. This describes existing values; it supplies no pointer or memory authority. | [transport_abi.h](../tools/componentizer/component_link/transport_abi.h) |
| A writable byte-memory call cannot erase a kernel object's field checks. BPF definitions in the linked object have no dynamic interposition. Place the actual bound writer in the caller instead. This changes no pointer facts: all cloned operations still face ordinary verification. | [typed_memory_writers.h](../tools/componentizer/component_link/typed_memory_writers.h) |
| Describe undefined LLVM semantic operands and refine scalar PHI undef inputs before BPF emission. | [undefined_operand.h](../tools/componentizer/component_link/undefined_operand.h) |
| Enumerate complete source records and share source-type annotation interpretation, retaining consumers' naming, layout-schema and migration-policy rules. | [unit_types.h](../tools/componentizer/component_link/unit_types.h) |
| The current native list supplies registration flags, not a source noreturn attribute. Unknown flag aliases cannot establish a returning registration. | [unreachable_exits.h](../tools/componentizer/component_link/unreachable_exits.h) |
| Provide unused argument compiler interfaces; entry points `unusedNativeArgument`. | [unused_argument.h](../tools/componentizer/component_link/unused_argument.h) |
| LLVM's dead-argument/result elimination marks the old source prototype DW_CC_nocall. An integer-only record may then have only one live integer result register, even though the retained logical record is larger. Describe that actual register before recovering the remaining parameter fragments. No source layout is reconstructed and no… | [value_debug.h](../tools/componentizer/component_link/value_debug.h) |
| Namespace prepared definitions, specialize explicit source inputs and set whole-closure loop-unrolling hints for stock LLVM variants; retain the original entry ABI. | [version_object.cpp](../tools/componentizer/component_link/version_object.cpp) |

### tools/componentizer/component_link/fixtures

| Job | Module |
|---|---|
| Load-only controls; execution uses the separate native six-argument caller. | [load_native_argument_capture.c](../tools/componentizer/component_link/fixtures/load_native_argument_capture.c) |
| Exercise native six calls controls; entry points `show`, `open_result`. | [native_six_calls.c](../tools/componentizer/component_link/fixtures/native_six_calls.c) |
| Exercise projected record controls; entry points `oracle`. | [projected_record.c](../tools/componentizer/component_link/fixtures/projected_record.c) |

### tools/componentizer/compose

| Job | Module |
|---|---|
| Provide build implementation. | [build.sh](../tools/componentizer/compose/build.sh) |
| Link compiled definitions before ordinary BPF codegen; unresolved calls stay unresolved. | [link.cpp](../tools/componentizer/compose/link.cpp) |

### tools/componentizer/discovery

| Job | Module |
|---|---|
| Provide binding domains compiler interfaces; entry points `contextKind`. | [binding_domains.h](../tools/componentizer/discovery/binding_domains.h) |
| Static F2 measurement; no compilation, verification or binding admission claim. | [binding_domains.py](../tools/componentizer/discovery/binding_domains.py) |
| Shared immutable table objects keep their address. Entry binding is local to that object only when no other owner or caller can reach the function. | [operations_owners.cpp](../tools/componentizer/discovery/operations_owners.cpp) |

### tools/componentizer/idioms

| Job | Module |
|---|---|
| A global scalar return loses its range at the BPF call boundary. Expose ordinary, finite arithmetic at address consumers after all ABI lowering. Keep the callee's linkage and independent entry check unchanged. | [address_scalar_calls.h](../tools/componentizer/idioms/address_scalar_calls.h) |
| Forwarding an address to an ignored formal does not observe its value. Preparation records this requirement before extraction replaces bodies by declarations. Recheck available bodies, including forwarding chains; retain every call and reject any memory access, comparison, escape or special ABI. | [address_value_arguments.h](../tools/componentizer/idioms/address_value_arguments.h) |
| Clang has already lowered an aggregate result to caller-owned storage. BPF uses that explicit pointer ABI. Keep the pointer and every instruction; describe the actual ABI in BTF and remove the target-specific sret marker. | [aggregate_returns.h](../tools/componentizer/idioms/aggregate_returns.h) |
| Read-only MC dependency inventory, not an assembly lifter or code generator. | [assembly_calls.cpp](../tools/componentizer/idioms/assembly_calls.cpp) |
| MC-discovered source dependencies. This does not bind or lower a call ABI. | [assembly_dependencies.h](../tools/componentizer/idioms/assembly_dependencies.h) |
| The existing atomic descriptor writes this operand. This declares only its destination; it supplies no stored-value, lifetime or whole-call effect fact. | [atomic_memory_footprint.h](../tools/componentizer/idioms/atomic_memory_footprint.h) |
| Recover an ordinary-memory atomic bitwise update from its strong-CAS expansion. There is no iteration bound: the winning old word is the RMW's old word. | [atomic_retry_updates.h](../tools/componentizer/idioms/atomic_retry_updates.h) |
| Strong cmpxchg succeeds exactly when its returned old value equals the expected operand. Express that comparison late so BPF can branch on it directly, instead of materializing and testing an intermediate i1. The original atomic effect, ordering, volatility and metadata stay intact. Weak cmpxchg may fail spuriously even when the… | [atomic_success_branches.h](../tools/componentizer/idioms/atomic_success_branches.h) |
| Preserve an existing call-result range. For the exact range [0,2), nonzero and the low bit are identical, including poison propagation. Express the low bit late, after InstCombine, so BPF does not materialize a second Boolean with a conditional branch. No range is inferred here. | [binary_call_results.h](../tools/componentizer/idioms/binary_call_results.h) |
| Only a value of the same storage, with no intervening possible write. Loads from another alias can change the inserted bits, but not this value. | [bitfield_writes.h](../tools/componentizer/idioms/bitfield_writes.h) |
| A sparse bitmap cursor advances past the least remaining set bit. | [bitmap_scan_bounds.h](../tools/componentizer/idioms/bitmap_scan_bounds.h) |
| Source progress for a carried bitmap that clears its selected low bit. | [bitmap_word_progress.h](../tools/componentizer/idioms/bitmap_word_progress.h) |
| Intersect ordinary value/guard ranges with LLVM's induction range. This analyzes the original loop; it adds no bound, assumption or runtime clamp. | [bounded_writer_offsets.h](../tools/componentizer/idioms/bounded_writer_offsets.h) |
| A source identity, not a pointer authority or a lifetime promise. The builder may form size-remaining after discovery; discovery changes no IR. | [buffer_cursor_windows.h](../tools/componentizer/idioms/buffer_cursor_windows.h) |
| An MC cursor may already be a full-width register word. Its identity with this load's address is checked below, not inferred from its type. | [buffer_mov_windows.h](../tools/componentizer/idioms/buffer_mov_windows.h) |
| Multiple retained verifier layouts need not be one nominal object. This is only a capability query: require the same feature in every candidate, without selecting or equating their BTF identities. | [buffer_size_arguments.h](../tools/componentizer/idioms/buffer_size_arguments.h) |
| Read the source ABI tags without the typed DINodeArray iterator: annotation tuples contain strings, not DINodes. Contradictory size/address roles refuse. | [buffer_size_contracts.h](../tools/componentizer/idioms/buffer_size_contracts.h) |
| Resolve a scalar field through the real protected-call result transport. Cycles and overwritten/unknown aggregate fields refuse; each join arm must independently retain the same unsigned bound. | [buffer_suffix_sets.h](../tools/componentizer/idioms/buffer_suffix_sets.h) |
| Provide build field write table implementation. | [build-field-write-table.sh](../tools/componentizer/idioms/build-field-write-table.sh) |
| A fixed source memory intrinsic writes object representation, including padding and adjacent scalar fields. This describes only its destination span, not a stored value or an ordinary crossed-field scalar store. Every overlapped pointer must be a complete slot. The verifier checks each actual stored value, nullability, ownership and… | [bulk_write_region.h](../tools/componentizer/idioms/bulk_write_region.h) |
| Measurement only: inspect the native IR; never change it or grant authority. | [census.cpp](../tools/componentizer/idioms/census.cpp) |
| This exact tied-register asm emits no instruction and returns its input. Its sideeffect flag retains a dependency on the checked CFG path. Following the value preserves its original type/address/field obligations; it creates no pointer, extent, lifetime or non-NULL fact. | [checked_address_identity.h](../tools/componentizer/idioms/checked_address_identity.h) |
| Follow the complete read-only address graph, including loaded pointers. Writes, atomics and unknown calls exclude the graph. Returned loaded addresses use the existing scalar result ABI and retain their logical source contract. Explicit numeric conversions are leaves only when their entire use graph stays numeric. Full-width… | [checked_pointer_reads.h](../tools/componentizer/idioms/checked_pointer_reads.h) |
| Provide checked read body compiler interfaces; entry points `checkedReadBody`, `ordinaryCheckedReadCall`. | [checked_read_body.h](../tools/componentizer/idioms/checked_read_body.h) |
| Run only on the complete source image, before native bodies are replaced. Later extraction may re-infer its smaller call graph; retain this original source fact separately until BTF emission checks every remaining BPF caller. This adds neither an LLVM nonnull promise nor trust, bounds or lifetime. | [closed_image_nonnull.h](../tools/componentizer/idioms/closed_image_nonnull.h) |
| Included after SourceTypes: read-only code-reference sites, not a rebind pass. | [code_references.h](../tools/componentizer/idioms/code_references.h) |
| Shared source identity policy for early scalar packing and the late post-dispatch code-address register ABI. Neither supplies memory authority. | [code_value_source.h](../tools/componentizer/idioms/code_value_source.h) |
| Provide constant loop counts fixture implementation. | [constant-loop-counts-fixture.c](../tools/componentizer/idioms/constant-loop-counts-fixture.c) |
| Copying is a source property, independent of private linkage or ELF names. | [constant_copy_bytes.h](../tools/componentizer/idioms/constant_copy_bytes.h) |
| Express compiler-proven constant loop counts with an independent scalar IV. | [constant_loop_counts.cpp](../tools/componentizer/idioms/constant_loop_counts.cpp) |
| A second specialization must compose the first one's source-argument map. CloneFunction copies metadata unchanged even when physical arguments vanish. | [constant_pointer_arguments.h](../tools/componentizer/idioms/constant_pointer_arguments.h) |
| Recover constant byte offsets in integral pointer round trips. | [constant_pointer_offsets.cpp](../tools/componentizer/idioms/constant_pointer_offsets.cpp) |
| Fold the actual zero sentinel of an immutable record walk. The source reads the next row and tests it on every path to the backedge; the cursor starts at the complete allocation and advances exactly one row. Keep that same recurrence as a scalar row and a GEP, so the stock verifier sees the terminating index and the existing global… | [constant_record_tables.h](../tools/componentizer/idioms/constant_record_tables.h) |
| Keep large immutable scalar muxes from making every constant live at once. | [constant_scalar_switches.cpp](../tools/componentizer/idioms/constant_scalar_switches.cpp) |
| Select the actual contents of small immutable tables, retaining pointer roots. | [constant_table_loads.cpp](../tools/componentizer/idioms/constant_table_loads.cpp) |
| Retained BTF can also contain an older, unrelated record with this name. In a mixed image, use the argument state reached by the actual verifier entry's prototype, rather than selecting a record by name or size. Every retained entry must reach a supported state; a new but unused record is insufficient to enable declaration vocabulary… | [container_argument_contracts.h](../tools/componentizer/idioms/container_argument_contracts.h) |
| Express a guarded distance loop's exit in its existing absolute index. | [coupled_bounds.cpp](../tools/componentizer/idioms/coupled_bounds.cpp) |
| A closed direct-call writer returning a view of one input object can return its byte offset instead. Callers reconstruct the original pointer from that same actual argument. Compute the offset from source indices and control flow, never by subtracting pointer registers. This is a physical call ABI; logical source types, memory… | [cursor_result_offsets.h](../tools/componentizer/idioms/cursor_result_offsets.h) |
| Nominal source types only. This never supplies pointer bounds or trust. | [debug_parameters.h](../tools/componentizer/idioms/debug_parameters.h) |
| Whole-image source write declarations. The same diagnostic batches active frontend inputs from the Native build manifest in a bounded worker pool, retaining failures and source-unit scope. Unresolved layout candidates keep separate value bounds without field hints or writer closure; returned object roots retain their separate nominal layouts across destination joins and integer-address alternatives while allocation, alias and phase obligations remain open; layout-only return matching accepts existing physical ABI alignment metadata and keeps role annotations separate. Scalar initializers reuse the object write partition to record explicit padding separately, retaining ambiguous union and partial-field obligations. Optional return-layout diagnostics expose existing record and immediate-field match results without changing their decisions. No instruction or BTF is rewritten. | [effect_field_writes.cpp](../tools/componentizer/idioms/effect_field_writes.cpp) |
| A direct compiled caller may retain its containing object as the verifier's pointer root. Locate the exact source subobject, not an equal-sized overlay. This describes write coordinates only; it supplies no pointer capability. | [embedded_writer_fields.h](../tools/componentizer/idioms/embedded_writer_fields.h) |
| Provide exact loop counts fixture implementation. | [exact-loop-counts-fixture.c](../tools/componentizer/idioms/exact-loop-counts-fixture.c) |
| Source BTF for a deliberately folded LLVM fixture; host analysis only. | [field-census-fixture.c](../tools/componentizer/idioms/field-census-fixture.c) |
| Provide field authority implementation; entry points `source_function_matches`, `ebpfos_bind_field_authority`. | [field_authority.c](../tools/componentizer/idioms/field_authority.c) |
| Provide field authority compiler interfaces; entry points `ebpfos_bind_field_authority`, `ebpfos_field_authority_open`, `ebpfos_field_authority_prepare`. | [field_authority.h](../tools/componentizer/idioms/field_authority.h) |
| Provide field authority load implementation; entry points `ebpfos_field_authority_close`, `number`, `ebpfos_field_authority_open`. | [field_authority_load.c](../tools/componentizer/idioms/field_authority_load.c) |
| Read-only source access inventory. BTF names fields; it grants no authority. | [field_census.cpp](../tools/componentizer/idioms/field_census.cpp) |
| Provide finite effect loops fixture implementation; entry points `event`, `reset_events`, `event_count`. | [finite-effect-loops-fixture.c](../tools/componentizer/idioms/finite-effect-loops-fixture.c) |
| Enumerate source-proven finite data addresses, or immutable pointer cells. No address is recovered from integer bits. The existing result encoder independently checks each actual data symbol and its caller transport. | [finite_data_addresses.h](../tools/componentizer/idioms/finite_data_addresses.h) |
| Expose small, exact-trip memory effects to ordinary LLVM alias analysis. | [finite_effect_loops.h](../tools/componentizer/idioms/finite_effect_loops.h) |
| A source guard or the index's actual bits can bound an immutable lookup. This is a local address proof, not an invariant about a mutable field. | [finite_global_loads.h](../tools/componentizer/idioms/finite_global_loads.h) |
| Ordinary constant-argument inlining exposes a source bound which the general interface lacks. Never strengthen the general function's ABI. | [finite_loop_calls.h](../tools/componentizer/idioms/finite_loop_calls.h) |
| A recursive call with literal arguments can select a nonrecursive part of the same source body. Clone and constant-fold that body, accepting the copy only when its available call closure has no path back to the original. Keep the public ABI and argument-producing effects. Code-size limits select optimizations, never limit source… | [finite_recursion.h](../tools/componentizer/idioms/finite_recursion.h) |
| Bound compiler enumeration and generated decoder size, never source execution or verifier work budgets. Every generated body still undergoes admission. | [finite_result_globals.h](../tools/componentizer/idioms/finite_result_globals.h) |
| A native boundary keeps its original pointer result. Reverse only the compiler's single argument/NULL result encoding: the old scalar is always zero, so every caller keeps exactly its existing decoder and observations. This restores an ABI; the native prototype still checks every argument and supplies the result's actual… | [finite_symbol_results.h](../tools/componentizer/idioms/finite_symbol_results.h) |
| Return one representative allocation only when a scalar array base choice selects globals with exactly the same actual layout. No input pointer, nullable base, offset address or cyclic join can supply an allocation. | [fixed_global_array_indices.h](../tools/componentizer/idioms/fixed_global_array_indices.h) |
| Expose fixed byte comparisons after O2 libcall recognition. The result must be observed only as zero/nonzero; no lexical ordering result is inferred. This supplies no address, bounds, ownership or nonnull fact. | [fixed_memory_equality.h](../tools/componentizer/idioms/fixed_memory_equality.h) |
| A compiler byte profile can impose a checked entry requirement without making a source non-NULL fact. Only the producer's mandatory reader profile qualifies; explicit probe interfaces and optional profiles keep their roles. | [fixed_readonly_arguments.h](../tools/componentizer/idioms/fixed_readonly_arguments.h) |
| A forwarding body supplies no new extent. Its independently checked entry retains exactly the buffer/count relation required at every real call. | [forwarded_buffer_arguments.h](../tools/componentizer/idioms/forwarded_buffer_arguments.h) |
| These are addresses in the compiled invocation, not addresses of the original native image. The descriptor returns raw bits, never a memory capability. The x86 emitter requires a normal, non-reused BPF call frame. | [frame_addresses.h](../tools/componentizer/idioms/frame_addresses.h) |
| Build metadata is evidence and a requested store obligation, never a read capability. A consumer must check initialization, every writer (including bulk/assembly effects), publication and replacement before promoting reads. Lower source numbers take precedence for the same exact field/property. | [generated_field_hints.h](../tools/componentizer/idioms/generated_field_hints.h) |
| A source global field supplies address bits, never a pointee capability. Locate the complete cell through fixed record/array offsets. Const storage can be read; annotations, partial cells and ambiguous union views stay out. | [global_read_address_cells.h](../tools/componentizer/idioms/global_read_address_cells.h) |
| Recover scalar identity after narrowing where the source guards prove it. | [guarded_integer_roundtrips.cpp](../tools/componentizer/idioms/guarded_integer_roundtrips.cpp) |
| Full x86 source barriers, then verifier-visible BPF full-order exchanges. | [hardware_fences.cpp](../tools/componentizer/idioms/hardware_fences.cpp) |
| A retained operation table can observe a callable's identity without ever invoking it. Close the table's uses before permitting the ordinary unused argument ABI: a load, publication, unknown call or indirect invocation keeps the original interface. This changes neither the table nor its address. | [identity_only_function_tables.h](../tools/componentizer/idioms/identity_only_function_tables.h) |
| Instantiate a sequential field-value postcondition using actual storage at one direct call. This establishes neither an initialized/published phase nor pointer validity, non-nullness, ownership, concurrent stability or permission to reload the field. Opaque allocation producers deliberately stay unknown. | [image_field_construction.h](../tools/componentizer/idioms/image_field_construction.h) |
| Only a complete linked image closes hidden, dso-local definitions. Public/interposable symbols remain open even in this mode. | [image_global_pointer_cells.h](../tools/componentizer/idioms/image_global_pointer_cells.h) |
| Interprocedural evidence for the new values stored in fields. This is not a new verifier analysis or an LLVM optimization contract. Open writer graphs, initialization, publication and lifetime still prevent promoting any read. | [image_integer_bounds.h](../tools/componentizer/idioms/image_integer_bounds.h) |
| This is a preserved source obligation, not an LLVM range promise. Width is part of the record: a later physical ABI change cannot reinterpret it. | [image_integer_contracts.h](../tools/componentizer/idioms/image_integer_contracts.h) |
| Only the complete linked image may close otherwise externally linked | [image_nonnull_arguments.h](../tools/componentizer/idioms/image_nonnull_arguments.h) |
| These are source call/address uses, not pointer contracts. A target named only by assembler cannot be inferred from its ordinary LLVM callers alone. | [image_nonnull_assembly.h](../tools/componentizer/idioms/image_nonnull_assembly.h) |
| Emit a caller precondition, never an optimizer assumption or pointer trust. Existing address spaces and size/read-only contracts remain attached to the exact physical parameter. An older verifier cannot check the new untrusted combination, so retain its previous contract on that image. | [image_nonnull_contracts.h](../tools/componentizer/idioms/image_nonnull_contracts.h) |
| A const source view may be read and its address observed. Strip only these outer read qualifiers for layout lookup; never change the retained source type or the qualifiers/ownership of any member or destination slot. | [incoming_address_copies.h](../tools/componentizer/idioms/incoming_address_copies.h) |
| Describe a complete scalar cell in one source array element. A source record or array is a layout, not a pointer capability. Keep annotations, overlapping views, padding, bitfields and partial scalar cells excluded. | [indexed_global_scalar_reads.h](../tools/componentizer/idioms/indexed_global_scalar_reads.h) |
| A private array interface can receive its one selected source record instead of the array base. Keep the index calculation at every actual call; ordinary global argument checks must still prove the selected object's bounds and permissions. No index bound, allocation, non-null fact or trust is inferred. | [indexed_object_arguments.h](../tools/componentizer/idioms/indexed_object_arguments.h) |
| Read-only inline-scope inventory. Missing debug scopes never exclude owners. | [inline_owners.cpp](../tools/componentizer/idioms/inline_owners.cpp) |
| Read-only evidence: surviving instructions attributed to inlined source bodies. | [inlined_bodies.cpp](../tools/componentizer/idioms/inlined_bodies.cpp) |
| Register adapters can pass an address as an integer to an inlined source pointer parameter. Recover only the existing complete scalar output ABI. This is a required caller object, not an inferred pointer or nonnull fact: stock call checking must supply its extent, writability and nonnullness. The LLVM register signature, casts, stores… | [inlined_scalar_outputs.h](../tools/componentizer/idioms/inlined_scalar_outputs.h) |
| Identify an existing integer field observation, not a writable-object contract. Every destination access keeps its original memory obligations. Do not classify padding, pointer representations, bitfields or overlapping alternatives as integer fields merely because the LLVM store is integer. | [integer_field_observations.h](../tools/componentizer/idioms/integer_field_observations.h) |
| This storage belongs to the compiler's call, not a kernel object. Preserve the complete physical register aggregate and the logical source signature. Only integer payloads are supported: transporting a pointer as bytes would need the separate memory model. Indirect and exceptional calls stay intact. | [integer_result_abi.h](../tools/componentizer/idioms/integer_result_abi.h) |
| Preserve every original source object of an acyclic address choice. The consumer must separately establish compatible layouts and close every argument's use graph. No nullable arm, loaded pointer or integer address can supply a writable object through a join. | [joined_writer_arguments.h](../tools/componentizer/idioms/joined_writer_arguments.h) |
| Acyclic PHI/select addresses retain every alternative's source object and byte range. No NULL arm, other argument, loaded pointer or integer address can acquire a writer capability. Source branches, accesses and bounds stay unchanged; the caller and the stock verifier still prove the full extent. | [joined_writer_offsets.h](../tools/componentizer/idioms/joined_writer_offsets.h) |
| Resolve instruction descriptors, never native Linux function imports. | [koperation_bindings.cpp](../tools/componentizer/idioms/koperation_bindings.cpp) |
| Native prototypes identify existing instruction descriptors. This does not establish any source pointer provenance or stored-value contract. | [koperation_descriptors.h](../tools/componentizer/idioms/koperation_descriptors.h) |
| Compiler fixture; not a Linux stack or RCU implementation. | [linker-storage-fixture.c](../tools/componentizer/idioms/linker-storage-fixture.c) |
| Retain linker-script zero-filled reservations as ordinary LLVM storage. | [linker_storage.cpp](../tools/componentizer/idioms/linker_storage.cpp) |
| NULL, poison-list sentinels and lock-state marker bits are representations, not pointer capabilities. A select/PHI may choose between literal bits, but no argument, load, global address, undef or poison may supply those bits. The predicate grants no dereference, reference or ownership transfer. Its caller must still prove complete… | [literal_pointer_storage.h](../tools/componentizer/idioms/literal_pointer_storage.h) |
| A loaded integer field is already scalar, even when another use computes a lookup key or observes its tags. Close the decoded pointer's uses separately. Its origins must remain complete unannotated source words; this proves bits, not a pointee, allocation, reference, alignment or writable capability. | [loaded_word_reads.h](../tools/componentizer/idioms/loaded_word_reads.h) |
| Test-only BTF variants: duplicate a tag or change its declared field offset. | [local-layout-btf-control.c](../tools/componentizer/idioms/local-layout-btf-control.c) |
| Provide local layout fixture implementation; entry points `consume`, `local_alpha`, `local_beta`. | [local-layout-fixture.c](../tools/componentizer/idioms/local-layout-fixture.c) |
| Read-only nominal local-layout inventory; no pointer or admission authority. | [local_layouts.cpp](../tools/componentizer/idioms/local_layouts.cpp) |
| Clear an exact suffix of a fixed local object with one absolute byte index. The ordinary expansion uses base+start+iteration and length=end-start; proving each scalar independently loses that correlation. Keep every byte of the source window, including zero-length suffixes, and compare the actual object index with its original end… | [local_suffix_sets.h](../tools/componentizer/idioms/local_suffix_sets.h) |
| Destination authority for the decoded locked AND/OR/XOR, not a stored-value fact. The proof computes and checks the actual updated value itself. | [locked_bits_footprint.h](../tools/componentizer/idioms/locked_bits_footprint.h) |
| Keep unsupported memory transfers as visible loops, without a native libcall. | [memory_loops.cpp](../tools/componentizer/idioms/memory_loops.cpp) |
| Constructors can link several caller-owned records without reading through any saved link. Prove their complete address-use graph together: recursive calls to the single-argument writer proof would justify each side by the other. Each record keeps its own source layout and required byte extent. Saving an address does not transfer… | [mutable_address_copies.h](../tools/componentizer/idioms/mutable_address_copies.h) |
| BPF has no byte/halfword atomic opcode. An unused old value permits the existing exact-width LOCK AND/OR/XOR instruction. Do not widen the access, emulate a retry, or replace an observed old value with a second load. | [narrow_atomic_bits.h](../tools/componentizer/idioms/narrow_atomic_bits.h) |
| Recover a low-byte binary search without guessing from a function name. | [narrow_bit_search.h](../tools/componentizer/idioms/narrow_bit_search.h) |
| An opaque source declaration carries no fields. An inlined C parameter can retain the complete source definition used by this body. Recover that description only, with no instruction, pointer or argument-contract change. | [native_inlined_object_view.h](../tools/componentizer/idioms/native_inlined_object_view.h) |
| Complete, body-derived fixed accesses. The consumer must still check every actual address against its source storage domains. This is no call contract or LLVM optimization attribute and supplies no memory permission. | [native_memory_effects.h](../tools/componentizer/idioms/native_memory_effects.h) |
| Declare the destination layout of an actual typed native return. This is field permission only: the verifier must still establish the returned register's type, nullability, writeability and lifetime and check each value. | [native_returned_storage.h](../tools/componentizer/idioms/native_returned_storage.h) |
| Layout compatibility is an obligation of the offsets actually embedded in this body. A changed, unused embedded child need not forbid an unchanged field. Match field identity, offset, width and complete leaf layout; neither total size nor a nominal record name alone proves an access compatible. Only an entry ABI audit can compare… | [native_used_fields.h](../tools/componentizer/idioms/native_used_fields.h) |
| The native kernel ABI has no floating-point argument registers. Keep that source property when retargeting so the BPF backend can build its SysV register-save and overflow areas without guessing BPF's va_list layout. | [native_va_lists.h](../tools/componentizer/idioms/native_va_lists.h) |
| BPF optimization preserves integer comparisons with this intrinsic. Its predicate result carries no address authority, like an ICmpInst. | [numeric_address_uses.h](../tools/componentizer/idioms/numeric_address_uses.h) |
| The compiled global ABI returns integral pointer representations as scalar words and retains the logical source prototype for linking. A returned load therefore observes address bits; it supplies no reference or memory authority. Keep annotated or unidentified result contracts outside this analysis. The function-only protocol-loop tag… | [numeric_pointer_reads.h](../tools/componentizer/idioms/numeric_pointer_reads.h) |
| A mutable union may expose the same integer through a const read alias. That alias contributes no write authority. Only a separate mutable scalar alternative can authorize the access below; annotations, pointer aliases, nested const records and a const union object keep their original exclusions. | [numeric_union_storage.h](../tools/componentizer/idioms/numeric_union_storage.h) |
| Source proof attributes are retained independently of LLVM's optimization promises. Their emitted contracts still check every remaining BPF caller. | [object_writes.h](../tools/componentizer/idioms/object_writes.h) |
| Recover the physical storage view of a source void * parameter from a whole local debug binding. The existing complete writer proof must independently accept that view. This changes descriptions, not executable pointer values; the logical C signature remains available to callers and ABI comparisons. | [opaque_record_arguments.h](../tools/componentizer/idioms/opaque_record_arguments.h) |
| Both arms describe the same complete source object. The shared field proof checks every access; a scalar field cannot authorize other fields or confer a pointee/reference capability through this choice. | [optional_record_writers.h](../tools/componentizer/idioms/optional_record_writers.h) |
| BPF's selector can sink one half of a pointer swap past a call, retaining its condition and both inputs instead of just the two resolved pointers. Resolve the swap once. No load, call, barrier or failure path is moved. | [parallel_pointer_selects.h](../tools/componentizer/idioms/parallel_pointer_selects.h) |
| Analysis-only partition of LLVM structure inventory with measured call edges. | [partition.cpp](../tools/componentizer/idioms/partition.cpp) |
| Loaded/formal pointers keep their actual verifier type. Peel constant field displacements into the payload. At a variable GEP, retain the complete source pointer expression as the operand: ordinary verifier pointer arithmetic and this_cpu_ptr must still establish a valid template root. Binding an operation does not prove that… | [percpu_address.h](../tools/componentizer/idioms/percpu_address.h) |
| A metadata view of the existing section, not an allocation or a stronger pointer contract. The stock helper checks the actual template capability. | [percpu_area_types.h](../tools/componentizer/idioms/percpu_area_types.h) |
| arch_raw_cpu_ptr in the pinned x86 header adds a GS read of this_cpu_off to a template address. This operand is an instance selector, not an integer that can authorize arbitrary address arithmetic. The compiler recognizes the exact MOV to follow the original template-address selection; recognition grants no memory capability and does… | [percpu_current_offset.h](../tools/componentizer/idioms/percpu_current_offset.h) |
| The area operand is the actual destination capability. Keep its original source variable separately for callback-effect discovery; it supplies no selected-pointer, field-write or stored-value authority. | [percpu_effects.h](../tools/componentizer/idioms/percpu_effects.h) |
| Recognize Linux's source CPU-instance expression without changing it. Its consumers must independently bind the offset array and template to matching native storage. This shape supplies no pointer or index proof. | [percpu_instance_expression.h](../tools/componentizer/idioms/percpu_instance_expression.h) |
| A bitwise memory update is one unlocked instruction. A load/store pair permits a local interrupt between the accesses; LOCK adds remote ordering. Neither is the source operation. Locked XOR descriptors return SF from that same instruction; other flag outputs require their own descriptor contract. | [percpu_local_bits.h](../tools/componentizer/idioms/percpu_local_bits.h) |
| Provide percpu local bits data compiler interfaces; entry points `emitLocalBitsData`. | [percpu_local_bits_data.h](../tools/componentizer/idioms/percpu_local_bits_data.h) |
| Source GS updates are locally indivisible, but are not LOCK operations. Select storage exactly as for a GS read; a matching L1 descriptor performs the one unlocked memory instruction. An image without it stays unresolved. | [percpu_local_effects.h](../tools/componentizer/idioms/percpu_local_effects.h) |
| The immediate pointee must name a CPU template. A deeper pointer's tag cannot qualify this pointer. This describes a checked type obligation; it grants no non-NULL, bounds, instance or lifetime fact for the value. | [percpu_pointer_type.h](../tools/componentizer/idioms/percpu_pointer_type.h) |
| The per-CPU producer selects the instance of this original BTF symbol with the stock immediate this_cpu_ptr helper. It is not a source callback call. Preserve the symbol, never infer an object from a scalar helper result. Native layout, bounds and callback overlays remain the consumer's job; the verifier still checks the actual helper… | [percpu_selection.h](../tools/componentizer/idioms/percpu_selection.h) |
| Per-unit matching-image bindings select original BTF symbols. Remote indices/dynamic allocations retain their original expressions until their source bounds and lifetimes can be carried by a typed producer. | [percpu_sources.h](../tools/componentizer/idioms/percpu_sources.h) |
| The original template is argument zero; the selected field is encoded in the descriptor payload. This recovers source writes for the loading table, never selected-pointer provenance or a nullability/lifetime assumption. | [percpu_store_footprint.h](../tools/componentizer/idioms/percpu_store_footprint.h) |
| The existing producer supplies its own checked pointer capability. Its return is independent of a source template initializer. Function-level invocation register-effect metadata does not alter that return contract; unknown roles and parameter contracts remain unmatched. This metadata is consumed only by cpuPointerRead: it grants no storage binding or writes. | [percpu_symbol_types.h](../tools/componentizer/idioms/percpu_symbol_types.h) |
| Full-width integral address observations remain bits across a pointer select or constant tag mask. Only unannotated incoming representations and literals qualify; no loaded/global address, ownership or pointee is inferred. | [pointer_exchange_values.h](../tools/componentizer/idioms/pointer_exchange_values.h) |
| A sequential normal-return value is only one construction obligation. It supplies no concurrent stability, publication, pointee or read contract. With returnedObject, only direct returns of that exact source root or root/NULL PHI edges are summarized. The root itself may still be nullable. | [pointer_field_postconditions.h](../tools/componentizer/idioms/pointer_field_postconditions.h) |
| Reuse a dominating pointer when scalar evolution proves an exact identity. | [pointer_identities.cpp](../tools/componentizer/idioms/pointer_identities.cpp) |
| Express coupled pointer/count recurrences using the existing pointer origin. | [pointer_induction.cpp](../tools/componentizer/idioms/pointer_induction.cpp) |
| Preserve aligned pointer encodings and recover their scalar tag bits. | [pointer_low_bits.cpp](../tools/componentizer/idioms/pointer_low_bits.cpp) |
| Read-only address-observation census. No migration or admission rule. | [pointer_observations.cpp](../tools/componentizer/idioms/pointer_observations.cpp) |
| Reuse an index's ordinary integer extension in its source range check. Otherwise instruction selection can guard one masked 32-bit copy and index with a separately masked 64-bit copy, losing the checked register's range. | [pointer_predicates.h](../tools/componentizer/idioms/pointer_predicates.h) |
| Local iterator records also save loaded address bits. Require an exact, fixed stack allocation and agreeing complete source declarations of its mutable, unowned pointer slot. This establishes storage only: a saved value supplies no pointee authority, and subsequent accesses keep their ordinary read-graph and stock-verifier obligations. | [pointer_representation_stores.h](../tools/componentizer/idioms/pointer_representation_stores.h) |
| Provide pointer ssa origin compiler interfaces; entry points `sameOrigin`. | [pointer_ssa_origin.h](../tools/componentizer/idioms/pointer_ssa_origin.h) |
| Preserve an equality already established by every direct private caller. | [private_argument_equalities.h](../tools/componentizer/idioms/private_argument_equalities.h) |
| Preserve a proven private encoded word's pointer base as compiler state. | [private_encoded_slots.h](../tools/componentizer/idioms/private_encoded_slots.h) |
| Recover constant slot facts before every call to a closed leaf. | [private_global_facts.cpp](../tools/componentizer/idioms/private_global_facts.cpp) |
| A full pointer spill into a private argument frame is not publication into a kernel object. Follow the frame's addresses, including frames stored in other local frames, and require that only checked native calls consume them. IR reloads keep the ordinary use proof: this walk supplies no facts about a reloaded pointer. The emitted… | [private_pointer_spills.h](../tools/componentizer/idioms/private_pointer_spills.h) |
| Carry LLVM-proven scalar bounds across private reloads and minimum distances. | [private_scalar_ranges.cpp](../tools/componentizer/idioms/private_scalar_ranges.cpp) |
| Host semantic/exclusion controls, not kernel algorithms or admission proof. | [private_scalar_ranges_fixture.c](../tools/componentizer/idioms/private_scalar_ranges_fixture.c) |
| Provide private scalar ranges support implementation; entry points `unknown_writer`, `expose_reader`. | [private_scalar_ranges_support.c](../tools/componentizer/idioms/private_scalar_ranges_support.c) |
| Transfer proven low bits through private read-only calls, not pointer trust. | [private_tag_facts.h](../tools/componentizer/idioms/private_tag_facts.h) |
| Shared source read-only argument proof. Describe it before outlining hides the original uses; the resulting untrusted interface grants no write, trust, bounds or lifetime permission. | [readonly_argument_contracts.h](../tools/componentizer/idioms/readonly_argument_contracts.h) |
| A read of the incoming object does not require writable byte memory. Keep its exact source record so the ordinary BTF verifier, including pointer fields and their lifetimes, checks every access. Nothing grants trusted provenance, nonnull, an object extent, or permission to write a loaded field. | [readonly_record_arguments.h](../tools/componentizer/idioms/readonly_record_arguments.h) |
| Detection alone is not a read contract: consumers also prove the complete address-use graph contains only scalar reads. A source member pointer can reach an enclosing record through container_of; its native BTF member extent cannot describe that view. This detects an incompatible extent, without inferring trust or an enclosing allocation. | [readonly_record_views.h](../tools/componentizer/idioms/readonly_record_views.h) |
| These source types can describe a read graph, but supply no address trust or object extent. Preserve explicit annotations, including inner pointers. | [readonly_source_types.h](../tools/componentizer/idioms/readonly_source_types.h) |
| Pass plugins can come from different snapshots in one LLVM process. Keep these source-role proofs local so an older weak definition cannot replace their layout recovery or the closed copy checks. | [record_representation_transfers.h](../tools/componentizer/idioms/record_representation_transfers.h) |
| A void callback can retain a complete zero-offset C record view in its source variables. Recover only one consistent view whose entire writer graph closes under the existing scalar, NULL-slot and same-object proofs. This describes a checked byte extent; it supplies no allocation, pointer trust, stored-value authority or optimizer… | [recovered_record_writers.h](../tools/componentizer/idioms/recovered_record_writers.h) |
| Decoding and lowering can expose a mandatory source access after an inferred optional object contract was first emitted. Strengthen only that compiler-owned contract. The existing global call checker must establish the actual non-NULL object; this grants no pointer or lifetime fact. | [required_object_arguments.h](../tools/componentizer/idioms/required_object_arguments.h) |
| Outlined numeric writers keep the exact incoming byte-array requirement. This is a call precondition, not an effect or allocation proof. Accept the descriptor only with its matching physical prototype; every actual body and call remain independently verified, including callback bodies. | [required_writer_declarations.h](../tools/componentizer/idioms/required_writer_declarations.h) |
| Widen source-proved nonnegative rounded tail indices before decrementing. | [rounded_indices.cpp](../tools/componentizer/idioms/rounded_indices.cpp) |
| Integral GEP addresses are base + byte offset modulo the pointer width. Cancel an identical SSA base, including acyclic PHI/select offsets. This supplies no object bounds or pointer authority; all memory uses stay intact. | [same_object_pointer_differences.h](../tools/componentizer/idioms/same_object_pointer_differences.h) |
| An integer result can carry explicit address bits. Keep its actual users separate from ordinary integer data produced by loads and arithmetic. | [scalar_data_results.h](../tools/componentizer/idioms/scalar_data_results.h) |
| Proved progress for unsigned pairs and pure contracted mask scans. | [scalar_pair_progress.h](../tools/componentizer/idioms/scalar_pair_progress.h) |
| Outline pure scalar calculations without losing facts needed by addresses. | [scalar_shift_counts.h](../tools/componentizer/idioms/scalar_shift_counts.h) |
| Clang can carry a complete small integer record (e.g. pgprot_t) in one SSA integer. Transport those existing bits, retaining its source fields in the packet. Pointer and floating payloads need other ABIs. | [scalar_source_bits.h](../tools/componentizer/idioms/scalar_source_bits.h) |
| Valid ABI-alignment tags describe layout, not memory authority. Keep all other annotations and const qualifications in the source storage proof. Source layouts provide byte extents, not native BTF identity. Retain const and annotated views as separate contracts; neither can grant mutable bytes. | [scalar_source_storage.h](../tools/componentizer/idioms/scalar_source_storage.h) |
| Code generation can split a scalar store or join stores within one scalar field. Describe those widths only inside this function's existing source write coverage. Never cross an ordinary BTF field boundary, padding, a pointer slot or an unsupported union/bitfield. This grants no additional written byte, stored-value fact, field read… | [scalar_store_authority_widths.h](../tools/componentizer/idioms/scalar_store_authority_widths.h) |
| Only arrays of scalar values have no intervening pointer, member padding or alternate representation. This is a destination-span check, not a stored value or all-writer fact. Do not infer it from a record's total byte size. | [scalar_write_region.h](../tools/componentizer/idioms/scalar_write_region.h) |
| Keep a nonzero guard on the same scalar quotient used by its guarded loop. | [scaled_nonzero_guards.cpp](../tools/componentizer/idioms/scaled_nonzero_guards.cpp) |
| Register the ebpfos-share-scalar-calls LLVM pass implemented in the matching header. | [shared_scalar_calls.cpp](../tools/componentizer/idioms/shared_scalar_calls.cpp) |
| Provide shared scalar calls compiler interfaces; entry points `pure`, `equivalent`, `shareScalarCalls`. | [shared_scalar_calls.h](../tools/componentizer/idioms/shared_scalar_calls.h) |
| An outlined worker can reload an object from an erased capture frame. Its original aggregate GEP still describes the source write, even though the capture supplies no type, lifetime or writable-pointer proof. Recover only write coordinates; every actual register and stored value remains checked. | [source_access_storage.h](../tools/componentizer/idioms/source_access_storage.h) |
| A source declaration can name a storage layout without providing an ABI or an address capability. Share the exact record match for formals and returns. | [source_argument_storage.h](../tools/componentizer/idioms/source_argument_storage.h) |
| A locked identity update of the native stack's red zone assigns no new source value. An unlocked read/modify/write can overwrite a concurrent change. Arbitrary addresses remain unknown: MMIO write effects can differ from their representation bits. No ordering, fault or lifetime fact follows. | [source_assembly_value_effects.h](../tools/componentizer/idioms/source_assembly_value_effects.h) |
| Provide source call field writes compiler interfaces; entry points `sourceNonzeroBeforeCall`, `sourcePrivateObjectBeforeCall`, `sourceCallMayWriteFieldMapped`. | [source_call_field_writes.h](../tools/componentizer/idioms/source_call_field_writes.h) |
| Extraction removes other functions' address users. Retain that source fact before choosing a private argument representation in an isolated unit. This is an ABI restriction, never a target set or a memory/entry permission. | [source_callable_abi.h](../tools/componentizer/idioms/source_callable_abi.h) |
| Bound descriptors can expose a synthetic loader type. A retained source witness, including an explicitly empty one, remains the source. | [source_initializer_witnesses.h](../tools/componentizer/idioms/source_initializer_witnesses.h) |
| Product of per-byte upper bounds. A bytewise writer can mix bytes from different whole values; their largest integer alone need not bound that intermediate state. Exact constants retain their individual byte bounds. | [source_integer_bounds.h](../tools/componentizer/idioms/source_integer_bounds.h) |
| An empty operand binding may move values into its indirect output operand, even though it has no machine instructions. Only private scalar operands can make that operation irrelevant to observable loop progress. | [source_loop_progress.h](../tools/componentizer/idioms/source_loop_progress.h) |
| A writer graph uses source bodies and intrinsic semantics, never ordinary call-site or declaration memory attributes. An opaque call may still hide a writer, even when optimization has described it as memory(none/read). | [source_memory_effects.h](../tools/componentizer/idioms/source_memory_effects.h) |
| A source CFG can enumerate normal returns only for the retained definition. Inline assembly must preserve that CFG, including the stack pointer. A last store cannot repair a hidden return/jump before it. This is a control proof, conservative about memory effects: an unbounded assembly store could also change a return slot, even… | [source_normal_returns.h](../tools/componentizer/idioms/source_normal_returns.h) |
| A complete empty C struct occupies no bytes. Its member is layout only: flexible arrays, incomplete layouts, const and ownership tags are not empty storage, even when the retained member size is zero. | [source_pointer_storage.h](../tools/componentizer/idioms/source_pointer_storage.h) |
| Recover the original pointer operands of an unchanged stored integer word. This establishes representation only: each operand still needs its own source origin, NULL, pointee, lifetime and publication checks. No IR changes. In particular, integer arithmetic, reloads and freeze cannot manufacture pointer evidence. A frozen poison word… | [source_pointer_words.h](../tools/componentizer/idioms/source_pointer_words.h) |
| Source clamps constrain the value of this write. Keep this separate from image-wide argument inference: a writer observation adds no call contract. | [source_stored_integer_bounds.h](../tools/componentizer/idioms/source_stored_integer_bounds.h) |
| Equal physical records can share an LLVM name after LTO. A real source cast can produce the same mismatch. Neither case supplies nominal type identity from the GEP spelling alone; preserve independent argument/global evidence. | [source_write_identity.h](../tools/componentizer/idioms/source_write_identity.h) |
| Expose fixed local record alternatives to ordinary scalar replacement. Keep each memory operation at its source point and execute exactly one arm. | [stack_record_choices.cpp](../tools/componentizer/idioms/stack_record_choices.cpp) |
| Produced only after matching the complete retained helper body. This is a scalar data read, not an indirect source callback or callback-storage read. | [stock_helper_reads.h](../tools/componentizer/idioms/stock_helper_reads.h) |
| Enclose offsets as constant + multiples of a stride. This is a property of the original GEP coefficients and every PHI/select arm, not an alignment or lifetime promise. Keep all source indices, branches and memory operations. | [strided_writer_offsets.h](../tools/componentizer/idioms/strided_writer_offsets.h) |
| Read-only configured-image structure census, not a partition/code generator. | [structure.cpp](../tools/componentizer/idioms/structure.cpp) |
| Replace pure unsigned repeated subtraction with its quotient/remainder. | [subtraction_loops.h](../tools/componentizer/idioms/subtraction_loops.h) |
| Host checks for census measurements and its read-only property; no KVM claims. | [test_census.py](../tools/componentizer/idioms/test_census.py) |
| A new source NULL caller must invalidate the original-image inference. | [test_closed_image_nonnull.cpp](../tools/componentizer/idioms/test_closed_image_nonnull.cpp) |
| Exercise test container vocabulary controls; entry points `main`. | [test_container_vocabulary.cpp](../tools/componentizer/idioms/test_container_vocabulary.cpp) |
| Host checks for ownership binding, not verifier admission. | [test_field_authority.c](../tools/componentizer/idioms/test_field_authority.c) |
| Exercise test field authority load controls; entry points `table`, `main`. | [test_field_authority_load.c](../tools/componentizer/idioms/test_field_authority_load.c) |
| Expose the production preparation rule directly to its compiler controls. | [test_finite_recursion_pass.cpp](../tools/componentizer/idioms/test_finite_recursion_pass.cpp) |
| Diagnostic execution of the restored C body uses ordinary inlining; no control body is registered as a native kfunc. | [test_finite_symbol_results.cpp](../tools/componentizer/idioms/test_finite_symbol_results.cpp) |
| Exercise test forwarded cursor reads controls; entry points `main`. | [test_forwarded_cursor_reads.cpp](../tools/componentizer/idioms/test_forwarded_cursor_reads.cpp) |
| Exercise test frame addresses controls; entry points `main`. | [test_frame_addresses.cpp](../tools/componentizer/idioms/test_frame_addresses.cpp) |
| Exercise test generated field hints controls; entry points `main`, `file`. | [test_generated_field_hints.cpp](../tools/componentizer/idioms/test_generated_field_hints.cpp) |
| Exercise test header loop exits controls; entry points `write`, `main`. | [test_header_loop_exits.cpp](../tools/componentizer/idioms/test_header_loop_exits.cpp) |
| Exercise test image field construction controls; entry points `main`. | [test_image_field_construction.cpp](../tools/componentizer/idioms/test_image_field_construction.cpp) |
| Exercise test image global pointer cells controls; entry points `main`. | [test_image_global_pointer_cells.cpp](../tools/componentizer/idioms/test_image_global_pointer_cells.cpp) |
| Exercise test image integer bounds controls; entry points `main`. | [test_image_integer_bounds.cpp](../tools/componentizer/idioms/test_image_integer_bounds.cpp) |
| Exercise test image integer contracts controls; entry points `main`. | [test_image_integer_contracts.cpp](../tools/componentizer/idioms/test_image_integer_contracts.cpp) |
| Generated integer contracts retain all-caller proof and source widths. | [test_image_integer_contracts.py](../tools/componentizer/idioms/test_image_integer_contracts.py) |
| Exercise test image nonnull arguments controls; entry points `test`, `coalescedScalarStorage`, `flexiblePrefixRequirements`. | [test_image_nonnull_arguments.cpp](../tools/componentizer/idioms/test_image_nonnull_arguments.cpp) |
| Exercise test image nonnull assembly controls; entry points `test`, `main`. | [test_image_nonnull_assembly.cpp](../tools/componentizer/idioms/test_image_nonnull_assembly.cpp) |
| Exercise test image nonnull contracts controls; entry points `control`, `emittedContractIsNotSource`, `callbackRequirement`. | [test_image_nonnull_contracts.cpp](../tools/componentizer/idioms/test_image_nonnull_contracts.cpp) |
| Preparation keeps the read graph when extraction removes its body. | [test_incoming_address_copies.cpp](../tools/componentizer/idioms/test_incoming_address_copies.cpp) |
| Original source-address fixtures through the shared production headers. | [test_incoming_address_copies.py](../tools/componentizer/idioms/test_incoming_address_copies.py) |
| Exercise test indexed object arguments controls; entry points `check`, `main`. | [test_indexed_object_arguments.cpp](../tools/componentizer/idioms/test_indexed_object_arguments.cpp) |
| Exercise test joined writer offsets controls; entry points `main`. | [test_joined_writer_offsets.cpp](../tools/componentizer/idioms/test_joined_writer_offsets.cpp) |
| Exercise test loaded address offsets controls; entry points `main`. | [test_loaded_address_offsets.cpp](../tools/componentizer/idioms/test_loaded_address_offsets.cpp) |
| Resolve the recursive pointer to the complete native record. | [test_loaded_induction_fields.cpp](../tools/componentizer/idioms/test_loaded_induction_fields.cpp) |
| Exercise test local pointer storage controls; entry points `main`. | [test_local_pointer_storage.cpp](../tools/componentizer/idioms/test_local_pointer_storage.cpp) |
| Exercise test local write footprints controls; entry points `main`. | [test_local_write_footprints.cpp](../tools/componentizer/idioms/test_local_write_footprints.cpp) |
| Exercise test mutable address copies controls; entry points `main`. | [test_mutable_address_copies.cpp](../tools/componentizer/idioms/test_mutable_address_copies.cpp) |
| Exercise test narrow atomic bits controls; entry points `main`. | [test_narrow_atomic_bits.cpp](../tools/componentizer/idioms/test_narrow_atomic_bits.cpp) |
| Exercise test native scalar family controls; entry points `main`. | [test_native_scalar_family.c](../tools/componentizer/idioms/test_native_scalar_family.c) |
| Exercise test object writes controls; entry points `main`, `file`. | [test_object_writes.cpp](../tools/componentizer/idioms/test_object_writes.cpp) |
| Real canonical scheduler bodies linked with the test caller, supplied by argv. | [test_percpu_arguments.cpp](../tools/componentizer/idioms/test_percpu_arguments.cpp) |
| Exercise test percpu current offset controls; entry points `main`. | [test_percpu_current_offset.cpp](../tools/componentizer/idioms/test_percpu_current_offset.cpp) |
| Storage identity, bounds and excluded semantics, using LLVM objects and MC. | [test_percpu_effects.cpp](../tools/componentizer/idioms/test_percpu_effects.cpp) |
| Exercise test percpu local bits controls; entry points `main`. | [test_percpu_local_bits.cpp](../tools/componentizer/idioms/test_percpu_local_bits.cpp) |
| Exercise test percpu local effects controls; entry points `main`. | [test_percpu_local_effects.cpp](../tools/componentizer/idioms/test_percpu_local_effects.cpp) |
| Each control starts with the complete source use graph. | [test_percpu_selection.cpp](../tools/componentizer/idioms/test_percpu_selection.cpp) |
| Exercise test private encoded slots controls; entry points `decode`, `main`. | [test_private_encoded_slots.c](../tools/componentizer/idioms/test_private_encoded_slots.c) |
| Exercise test private encoded slots controls; entry points `require`, `main`. | [test_private_encoded_slots.cpp](../tools/componentizer/idioms/test_private_encoded_slots.cpp) |
| Exercise test private pointer spills controls; entry points `main`. | [test_private_pointer_spills.cpp](../tools/componentizer/idioms/test_private_pointer_spills.cpp) |
| Exercise test readonly argument contracts controls; entry points `check`, `main`. | [test_readonly_argument_contracts.cpp](../tools/componentizer/idioms/test_readonly_argument_contracts.cpp) |
| Exercise test recovered record writers controls; entry points `check`, `main`. | [test_recovered_record_writers.cpp](../tools/componentizer/idioms/test_recovered_record_writers.cpp) |
| Exercise test required object arguments controls; entry points `control`, `main`. | [test_required_object_arguments.cpp](../tools/componentizer/idioms/test_required_object_arguments.cpp) |
| Exercise test returned field postconditions controls; entry points `main`. | [test_returned_field_postconditions.cpp](../tools/componentizer/idioms/test_returned_field_postconditions.cpp) |
| Exercise test saved read cursors controls; entry points `main`. | [test_saved_read_cursors.cpp](../tools/componentizer/idioms/test_saved_read_cursors.cpp) |
| Physical integer transport must keep its logical pointer result contract. | [test_scalar_data_results.cpp](../tools/componentizer/idioms/test_scalar_data_results.cpp) |
| Exercise test scalar store authority widths controls; entry points `main`. | [test_scalar_store_authority_widths.cpp](../tools/componentizer/idioms/test_scalar_store_authority_widths.cpp) |
| Exercise test scalar write region controls; entry points `main`. | [test_scalar_write_region.cpp](../tools/componentizer/idioms/test_scalar_write_region.cpp) |
| The real KVM regression exercises writer emission; these controls isolate the source-array evidence from width, pointer and interior-address guesses. | [test_source_array_storage.cpp](../tools/componentizer/idioms/test_source_array_storage.cpp) |
| Contradictory optimizer memory attributes cannot change machine effects. | [test_source_assembly_value_effects.cpp](../tools/componentizer/idioms/test_source_assembly_value_effects.cpp) |
| Exercise test source call field writes controls; entry points `query`, `main`. | [test_source_call_field_writes.cpp](../tools/componentizer/idioms/test_source_call_field_writes.cpp) |
| Test-only exposure of the preparation analysis for retained module fixtures. | [test_source_callable_abi_pass.cpp](../tools/componentizer/idioms/test_source_callable_abi_pass.cpp) |
| Exercise test source field cell forwarding controls; entry points `query`, `main`. | [test_source_field_cell_forwarding.cpp](../tools/componentizer/idioms/test_source_field_cell_forwarding.cpp) |
| Exercise test source initializer witnesses controls; entry points `main`. | [test_source_initializer_witnesses.cpp](../tools/componentizer/idioms/test_source_initializer_witnesses.cpp) |
| Exercise test source integer bounds controls; entry points `main`. | [test_source_integer_bounds.cpp](../tools/componentizer/idioms/test_source_integer_bounds.cpp) |
| Exercise test source memory effects controls; entry points `main`. | [test_source_memory_effects.cpp](../tools/componentizer/idioms/test_source_memory_effects.cpp) |
| Exercise test source pointer words controls; entry points `main`. | [test_source_pointer_words.cpp](../tools/componentizer/idioms/test_source_pointer_words.cpp) |
| Paired writer evidence for exact pointer words; no execution/read claim. | [test_source_pointer_words.py](../tools/componentizer/idioms/test_source_pointer_words.py) |
| Exercise test source private object controls; entry points `main`. | [test_source_private_object.cpp](../tools/componentizer/idioms/test_source_private_object.cpp) |
| Exercise test source stored integer bounds controls; entry points `clampControls`, `arithmeticControls`, `main`. | [test_source_stored_integer_bounds.cpp](../tools/componentizer/idioms/test_source_stored_integer_bounds.cpp) |
| Exercise test typed memory fields controls; entry points `main`. | [test_typed_memory_fields.cpp](../tools/componentizer/idioms/test_typed_memory_fields.cpp) |
| Exercise test typed scalar store widths controls; entry points `main`. | [test_typed_scalar_store_widths.cpp](../tools/componentizer/idioms/test_typed_scalar_store_widths.cpp) |
| Exercise test union representation writes controls; entry points `main`. | [test_union_representation_writes.cpp](../tools/componentizer/idioms/test_union_representation_writes.cpp) |
| Test the whole-image preparation contract without changing executable IR. | [test_user_address_values.cpp](../tools/componentizer/idioms/test_user_address_values.cpp) |
| Emit host arithmetic controls for the native DIV instruction's defined domain. The companion harness compares quotient and remainder to divq. | [test_wide_divide.cpp](../tools/componentizer/idioms/test_wide_divide.cpp) |
| Exercise test wide divide native controls; entry points `main`. | [test_wide_divide_native.c](../tools/componentizer/idioms/test_wide_divide_native.c) |
| Guest correctness and code readback; intentionally collects no timings. | [test_wide_product_path.cpp](../tools/componentizer/idioms/test_wide_product_path.cpp) |
| Duplicate BTF tags: exact source parameters, not a first-name lookup. | [test_write_fixture_types.c](../tools/componentizer/idioms/test_write_fixture_types.c) |
| Standalone candidate measurement; the default compiler does not call the additional selector-root helper. Existing scalar-width rules do the rewrite. | [typed_cpu_store_widths.cpp](../tools/componentizer/idioms/typed_cpu_store_widths.cpp) |
| A bulk operation may span several fields. Its individual BPF accesses must still fit the actual BTF members. These are layout cuts, not a pointer, extent, stored-value, lifetime or write-authority proof. | [typed_memory_fields.h](../tools/componentizer/idioms/typed_memory_fields.h) |
| Native VAR identity and exact physical layout locate scalar boundaries for width retention only. No symbol is exposed and no write is authorized here. | [typed_scalar_store_widths.h](../tools/componentizer/idioms/typed_scalar_store_widths.h) |
| A source integer or pointer store can write a union's representation without proving which alternative is live. Describe its exact bytes only. L1 still walks that same union and checks stored pointer values, partial-pointer accesses, address spaces, lifetime and read-side contracts. In particular, this is never an all-writer,… | [union_representation_writes.h](../tools/componentizer/idioms/union_representation_writes.h) |
| Numeric unsigned induction. This is deliberately separate from modular pointer progress: wrapping subtraction is never a decreasing count. The proof reads IR and descriptor bindings; it changes no code or contract. | [unsigned_remaining_count.h](../tools/componentizer/idioms/unsigned_remaining_count.h) |
| A compiler fact about all returns of the translated body. Extraction retains it on that exact callee declaration. It is not a verifier range annotation. | [unsigned_result_bounds.h](../tools/componentizer/idioms/unsigned_result_bounds.h) |
| A user address is a domain-tagged representation, not kernel memory or an owned reference. Keep its logical type. Only the exact user tag qualifies; no ownership/RCU/unknown annotation is discarded by this physical word ABI. | [user_address_values.h](../tools/componentizer/idioms/user_address_values.h) |
| Lift x86 unsigned pointer/word clipping without inventing memory provenance. | [user_pointer_clamp.cpp](../tools/componentizer/idioms/user_pointer_clamp.cpp) |
| Host compiler diagnostics only; the returned addresses are never accessed. | [user_pointer_clamp_compare.c](../tools/componentizer/idioms/user_pointer_clamp_compare.c) |
| Copy the original native va_list fields with their original widths and ABI. | [va_list_copies.h](../tools/componentizer/idioms/va_list_copies.h) |
| Read-only view/object-flow census. No ownership or admission authority. | [views.cpp](../tools/componentizer/idioms/views.cpp) |
| Read-only wait operand/CFG observations, not an effect ledger or inverse proof. | [wait_effects.cpp](../tools/componentizer/idioms/wait_effects.cpp) |
| Read-only SSA liveness at declared scheduling calls, not restart lowering. | [wait_liveness.cpp](../tools/componentizer/idioms/wait_liveness.cpp) |
| DIV64r's defined domain is d != 0 and high < d. For a constant word divisor, divide the two low-word limbs in radix 2^32. Each remainder is below d <= 2^32-1, so the next partial dividend fits one BPF i64 word. This retains quotient and remainder without a bit-at-a-time loop. It has the same defined-domain requirement as the general… | [wide_divide.h](../tools/componentizer/idioms/wide_divide.h) |
| BPF has word arithmetic, but no 128-bit multiply or dynamic wide shift. | [wide_integer.cpp](../tools/componentizer/idioms/wide_integer.cpp) |
| Integer-only records can also form output arrays. Inspect all declared alternatives: const, opaque, annotated and pointer storage grant no such byte extent. Bitfield masks and padding stay in the original instructions. | [writable_byte_arguments.h](../tools/componentizer/idioms/writable_byte_arguments.h) |
| Storage writes cannot erase const or declared ownership/type annotations. Qualifiers on a pointer's pointee do not qualify the pointer slot itself. | [writable_record_arguments.h](../tools/componentizer/idioms/writable_record_arguments.h) |
| This is a writable-object ABI requirement, not an LLVM nonnull inference. Keep the original scalar pointee and every instruction. Each caller must prove the complete writable extent and non-nullness under the stock ABI. Conditional stores still require that object at entry. Source NULL guards are excluded; no property of a dereference… | [writable_scalar_arguments.h](../tools/componentizer/idioms/writable_scalar_arguments.h) |
| C bitfield reads and masked writes address their integer storage unit. The source metadata records that unit separately from the field's bit width. Keep the access and mask intact; unused bits in the unit carry no pointer authority. Any overlapping pointer, const or annotated member excludes it. | [writable_source_record_arguments.h](../tools/componentizer/idioms/writable_source_record_arguments.h) |
| Source field-write contracts and complete-closure fixture preparation. | [write_contract.cpp](../tools/componentizer/idioms/write_contract.cpp) |
| Describe the numeric memory ABI before a transformation hides its source stores or decoded instruction footprint. This adds a checked requirement, not an LLVM pointer fact, allocation proof or permission to write a pointer field. | [writer_argument_contracts.h](../tools/componentizer/idioms/writer_argument_contracts.h) |
| Prove offset congruence relative to an argument, not hardware alignment or lifetime. Every GEP coefficient must preserve a complete slot boundary. | [writer_pointer_slots.h](../tools/componentizer/idioms/writer_pointer_slots.h) |
| Test-only separation/reassembly of original bodies and their type metadata. | [writer_unit_test.cpp](../tools/componentizer/idioms/writer_unit_test.cpp) |
| Describe every field overlapped by a fixed object-representation write. Partial fields are reported as partial, never silently dropped. Padding has no field value. Unions, bitfields and unknown extents stay unresolved. Array elements share a declaring-field invariant: the two boundary elements and one complete interior element… | [written_object_fields.h](../tools/componentizer/idioms/written_object_fields.h) |
| MC supplies an exact-width memory XADD without LOCK. Its old word and update come from one machine instruction, not a racing reload or a stronger remote atomic operation. A missing image descriptor stays unbound. | [x86_local_effects.h](../tools/componentizer/idioms/x86_local_effects.h) |
| The MC lifter supplies a validated, naturally aligned 32/64-bit LOCK memory operation and its exact-width operand. Keep the source access as one atomic effect. In particular, flags describe that operation's result, never a second load that could observe another CPU's update. | [x86_locked_effects.h](../tools/componentizer/idioms/x86_locked_effects.h) |

### tools/componentizer/idioms/fixtures

| Job | Module |
|---|---|
| Address identity needs neither a pointee layout nor dereference permission. | [address_equality.c](../tools/componentizer/idioms/fixtures/address_equality.c) |
| Compiler control: a private input backed by a caller's live stack object. | [callsite_contracts.c](../tools/componentizer/idioms/fixtures/callsite_contracts.c) |
| Generic controls: immutable integer cells and pointers to real mutable data. | [constant_data_tables.c](../tools/componentizer/idioms/fixtures/constant_data_tables.c) |
| Generic ABI control: distinct immutable addresses occupy the same formal. | [constant_pointer_inputs.c](../tools/componentizer/idioms/fixtures/constant_pointer_inputs.c) |
| Generic BTF control: a forward enum appears in a nested callback signature. Its complete definition belongs to the matching kernel image. No callback is executed; ordinary scalar field accesses exercise the unchanged body. | [forward_enum_descriptions.c](../tools/componentizer/idioms/fixtures/forward_enum_descriptions.c) |
| Exercise frame address dereference controls; entry points `write_closure_driver`. | [frame_address_dereference.c](../tools/componentizer/idioms/fixtures/frame_address_dereference.c) |
| Exercise frame addresses controls; entry points `write_closure_driver`, `main`. | [frame_addresses.c](../tools/componentizer/idioms/fixtures/frame_addresses.c) |
| GlobalOpt splits this storage; each export still uses ordinary C values. | [global_fragments.c](../tools/componentizer/idioms/fixtures/global_fragments.c) |
| Source global pointer cells retain their loads and ordering. | [global_read_chain.c](../tools/componentizer/idioms/fixtures/global_read_chain.c) |
| A source NULL guard dominates the private callee, which writes its object. | [guarded_callsite.c](../tools/componentizer/idioms/fixtures/guarded_callsite.c) |
| Exercise hardware fences compare controls; entry points `main`. | [hardware_fences_compare.c](../tools/componentizer/idioms/fixtures/hardware_fences_compare.c) |
| Generic unused-input ABI control; operation-table contents are never read. | [identity_only_tables.c](../tools/componentizer/idioms/fixtures/identity_only_tables.c) |
| An address is observed as integer fields; exports build all input storage. | [integer_field_observations.c](../tools/componentizer/idioms/fixtures/integer_field_observations.c) |
| Multiword integer results, including a call that also needs scalar packets. | [integer_result.c](../tools/componentizer/idioms/fixtures/integer_result.c) |
| Keep the complete local object, as an ordinary opaque consumer does. | [integer_stack_observations.c](../tools/componentizer/idioms/fixtures/integer_stack_observations.c) |
| OR with zero changes no value, but the instruction still needs write authority. | [local_bits_readonly.c](../tools/componentizer/idioms/fixtures/local_bits_readonly.c) |
| Admission control: even a failed x86 CMPXCHG requires writable memory. | [local_cmpxchg_readonly.c](../tools/componentizer/idioms/fixtures/local_cmpxchg_readonly.c) |
| Generic ABI control: five aliased memory inputs plus dynamic scalar inputs. | [memory_call_arguments.c](../tools/componentizer/idioms/fixtures/memory_call_arguments.c) |
| Linux arch_raw_cpu_ptr form; current, explicit and GS views share state. | [percpu_current_offset.c](../tools/componentizer/idioms/fixtures/percpu_current_offset.c) |
| A native ELF section named "syscall" would satisfy the unresolved libc syscall symbol with the start of that section, instead of libc's wrapper. | [percpu_effects.c](../tools/componentizer/idioms/fixtures/percpu_effects.c) |
| Test driver; the two scheduler function definitions come from canonical IR. | [percpu_selection.c](../tools/componentizer/idioms/fixtures/percpu_selection.c) |
| Null, alias and distinct-object predicates; no pointer is dereferenced. | [pointer_predicates.c](../tools/componentizer/idioms/fixtures/pointer_predicates.c) |
| Ordinary IPA promotes a private record input and removes an unused input. | [promoted_scalar_args.c](../tools/componentizer/idioms/fixtures/promoted_scalar_args.c) |
| Generic address-offset/encoded-word control; source-owned storage in both VMs. | [read_address_offsets.c](../tools/componentizer/idioms/fixtures/read_address_offsets.c) |
| Exercise read root types controls; entry points `__v_scalar_driver`. | [read_root_types.c](../tools/componentizer/idioms/fixtures/read_root_types.c) |
| Generic read-only address graph with volatile links and full barriers. | [readonly_chain.c](../tools/componentizer/idioms/fixtures/readonly_chain.c) |
| Exercise readonly memory controls; entry points `__v_scalar_driver`. | [readonly_memory.c](../tools/componentizer/idioms/fixtures/readonly_memory.c) |
| Exercise readonly record controls; entry points `__v_scalar_driver`. | [readonly_record.c](../tools/componentizer/idioms/fixtures/readonly_record.c) |
| Exact integer fields of a global record array; inputs use its own exports. | [record_array_reads.c](../tools/componentizer/idioms/fixtures/record_array_reads.c) |
| Exercise run shift bounds controls; entry points `main`. | [run_shift_bounds.c](../tools/componentizer/idioms/fixtures/run_shift_bounds.c) |
| Argument-ABI control: mixed scalar widths, with every tail value observable. | [scalar_arg_packets.c](../tools/componentizer/idioms/fixtures/scalar_arg_packets.c) |
| Generic ABI control: pointers occur after the original register arguments. | [scalar_arg_pointer_tail.c](../tools/componentizer/idioms/fixtures/scalar_arg_pointer_tail.c) |
| Exercise scalar outputs controls; entry points `__attribute__`, `v_scalar_outputs`, `v_scalar_member_update`. | [scalar_outputs.c](../tools/componentizer/idioms/fixtures/scalar_outputs.c) |
| Exercise shift bounds control controls. | [shift_bounds_control.h](../tools/componentizer/idioms/fixtures/shift_bounds_control.h) |
| Generic aligned private-array read control; all input state uses its exports. | [stack_array_reads.c](../tools/componentizer/idioms/fixtures/stack_array_reads.c) |
| Generic integer compiler control; no Linux closure or source replacement. | [wide_integer.c](../tools/componentizer/idioms/fixtures/wide_integer.c) |
| Arithmetic control only: no timers, kernel state or native entry binding. | [wide_product_path.c](../tools/componentizer/idioms/fixtures/wide_product_path.c) |
| Exercise x86 descriptor bindings controls; entry points `cpu_words`, `write_closure_driver`, `main`. | [x86_descriptor_bindings.c](../tools/componentizer/idioms/fixtures/x86_descriptor_bindings.c) |
| Exercise x86 locked effects controls; entry points `write_closure_driver`, `main`. | [x86_locked_effects.c](../tools/componentizer/idioms/fixtures/x86_locked_effects.c) |

### tools/componentizer/imports

| Job | Module |
|---|---|
| Analyze compiled component preemption effects; never manufacture a native caller. | [entry_context.cpp](../tools/componentizer/imports/entry_context.cpp) |
| Read Clang's AST JSON, preserving kernel capability and cleanup metadata. | [semantics.cpp](../tools/componentizer/imports/semantics.cpp) |
| Plain-spin candidate analysis. No native wrappers or semantic replacement. A future lowering must implement the primitive and its full eBPF closure. | [spin_regions.cpp](../tools/componentizer/imports/spin_regions.cpp) |
| Preserve each surviving C definition as a callable BPF global subprogram. | [subprograms.cpp](../tools/componentizer/imports/subprograms.cpp) |

### tools/componentizer/indirect/fixtures

| Job | Module |
|---|---|
| Ordinary C return effect; no kernel function or body is replaced here. | [module_asm.c](../tools/componentizer/indirect/fixtures/module_asm.c) |

### tools/componentizer/indirect

| Job | Module |
|---|---|
| Decode return and register-preserving assembly wrappers with MC before the cut. | [module_asm.cpp](../tools/componentizer/indirect/module_asm.cpp) |
| Linux runtime-const patches an immediate once, before text becomes read-only. Decode its instruction and PC-relative patch record together. A template's initial immediate is a placeholder, never the value of the running image. | [runtime_constants.h](../tools/componentizer/indirect/runtime_constants.h) |
| Check instruction/ABI exclusions through LLVM's AST, then execute the IR. | [test-module-asm.cpp](../tools/componentizer/indirect/test-module-asm.cpp) |
| Exercise test module asm controls; entry points `main`. | [test-module-asm.py](../tools/componentizer/indirect/test-module-asm.py) |
| Native text-patch differential for MC runtime-const lowering (host only). | [test-runtime-constants.py](../tools/componentizer/indirect/test-runtime-constants.py) |
| Exercise test stack calls controls; entry points `main`. | [test-stack-calls.cpp](../tools/componentizer/indirect/test-stack-calls.cpp) |
| Exercise test stack calls controls; entry points `fixture`, `main`. | [test-stack-calls.py](../tools/componentizer/indirect/test-stack-calls.py) |

### tools/componentizer/migrate

| Job | Module |
|---|---|
| Generate a new BTF struct version by appending one unsigned integer field. Growing an embedded value would also require relayout of its parent. | [add_btf_field.c](../tools/componentizer/migrate/add_btf_field.c) |
| Evolve argument-owned field addresses and source metadata using the shared BTF type decoder. | [append_layout.cpp](../tools/componentizer/migrate/append_layout.cpp) |
| Provide build layout fields implementation. | [build-layout-fields.sh](../tools/componentizer/migrate/build-layout-fields.sh) |
| Provide build layout types implementation. | [build-layout-types.sh](../tools/componentizer/migrate/build-layout-types.sh) |
| Provide build layout users implementation. | [build-layout-users.sh](../tools/componentizer/migrate/build-layout-users.sh) |
| Provide build link migration implementation. | [build-link-migration.sh](../tools/componentizer/migrate/build-link-migration.sh) |
| Provide build object fields implementation. | [build-object-fields.sh](../tools/componentizer/migrate/build-object-fields.sh) |
| Provide build owned components implementation. | [build-owned-components.sh](../tools/componentizer/migrate/build-owned-components.sh) |
| Provide build static roots implementation. | [build-static-roots.sh](../tools/componentizer/migrate/build-static-roots.sh) |
| Provide build version pass implementation. | [build-version-pass.sh](../tools/componentizer/migrate/build-version-pass.sh) |
| Migrate a closed, by-value object graph. Pointer equality selects a BTF subobject; no pointer bits, offset integers or unchecked addresses are copied. | [contained_graph.cpp](../tools/componentizer/migrate/contained_graph.cpp) |
| Emit standard field CO-RE relocations for static scalar record users. | [core_fields.cpp](../tools/componentizer/migrate/core_fields.cpp) |
| Provide enum migration compiler interfaces; entry points `bits`. | [enum_migration.h](../tools/componentizer/migrate/enum_migration.h) |
| Standalone epoch comparison, unconnected to native preparation. | [epoch_equivalence.h](../verifier/tools/componentizer/migrate/epoch_equivalence.h) |
| Cold descriptors from the actual fixed-address ELF, BTF and source layouts. | [epoch_metadata.cpp](../tools/componentizer/migrate/epoch_metadata.cpp) |
| One wildcard denotes one fixed-array subscript, never an arbitrary suffix. | [field_paths.h](../tools/componentizer/migrate/field_paths.h) |
| Kernel Native objects cannot use ELF interposition/GOT data references. Preserve their source binding; BPF imports keep their existing convention. | [field_records.h](../tools/componentizer/migrate/field_records.h) |
| Compose supplied live populations into one stopped layout transaction. | [group_migration.h](../tools/componentizer/migrate/group_migration.h) |
| Source facts for layout populations and opaque lifetime calls. No tier choice. | [layout_flow.h](../tools/componentizer/migrate/layout_flow.h) |
| Unit extraction preserves a distinct copy of the original source signature. Evolving the instruction debug scope alone leaves that callable contract at the old layout. Reconcile only complete, structurally identical source types; qualifiers, annotations and different layouts remain distinct contracts. | [layout_metadata.h](../tools/componentizer/migrate/layout_metadata.h) |
| Classify requested source layouts before choosing a physical layout change. | [layout_types.cpp](../tools/componentizer/migrate/layout_types.cpp) |
| Nominal source type users, including interfaces and folded layout constants. | [layout_users.cpp](../tools/componentizer/migrate/layout_users.cpp) |
| Link a BTF-generated conversion into an ordinary BPF epoch callback. | [link_migration.cpp](../tools/componentizer/migrate/link_migration.cpp) |
| Compile a closed native epoch from its actual old/new C frontend inputs. | [native_epoch.cpp](../tools/componentizer/migrate/native_epoch.cpp) |
| Pair nominal C discovery with the actual LLVM global allocation and uses. | [nominal_population.cpp](../tools/componentizer/migrate/nominal_population.cpp) |
| Pair nominal C discovery with the actual LLVM global allocation and uses. | [nominal_population.h](../tools/componentizer/migrate/nominal_population.h) |
| Relocate owner-slot records through a cached view or the original object pointer, generate object-keyed lookup only for added fields, and forget associated side data at configured release-call arguments across the supplied Source module. | [object_fields.cpp](../tools/componentizer/migrate/object_fields.cpp) |
| Discover owner slots, record arguments, loads, factory results and embedded-object parent origins; preserve Native pointers and Source descriptions through field relocation. | [object_roots.h](../tools/componentizer/migrate/object_roots.h) |
| Attach original-source allocation/writer ownership to final components. | [owned_components.cpp](../tools/componentizer/migrate/owned_components.cpp) |
| Upstream BPF's required O0 pipeline lowers preserve-access intrinsics. | [pointer_core.h](../tools/componentizer/migrate/pointer_core.h) |
| Split added scalar fields of static objects from their original storage. Original fields remain native imports; only additions become BPF data. | [side_fields.cpp](../tools/componentizer/migrate/side_fields.cpp) |
| Nominal C records and their users, before LLVM merges equal layouts. | [source_population.cpp](../tools/componentizer/migrate/source_population.cpp) |
| Find the narrow class of layout populations consisting only of private, globals with closed field accesses and two equal-storage fields. This is source discovery; live code bindings and stopped publication remain linker duties. | [static_population.cpp](../tools/componentizer/migrate/static_population.cpp) |
| Bind configured C storage geometry to its original LLVM allocations. | [static_roots.cpp](../tools/componentizer/migrate/static_roots.cpp) |
| Host diagnostics for the BTF generator; KVM execution is recorded by RT. | [test_contained_graph.py](../tools/componentizer/migrate/test_contained_graph.py) |
| Retained union values and typed graph references; persistent make and optional Native KVM witness. | [test_empty_union_graph.py](../tools/componentizer/migrate/test_empty_union_graph.py) |
| Retained source contracts and generated pointer/added-state migration diagnostics. | [test_layout_metadata.py](../tools/componentizer/migrate/test_layout_metadata.py) |
| Test LLVM migration emission against real Clang BTF and native memory. | [test_version_pass.py](../tools/componentizer/migrate/test_version_pass.py) |
| BTF-derived record migration with actual C contracts and checked domains. | [typed_migration.cpp](../tools/componentizer/migrate/typed_migration.cpp) |
| Recursive BTF value correspondence and shared per-object migration-state emission. | [value_layout.h](../tools/componentizer/migrate/value_layout.h) |
| Recompile owned record values and local storage, sharing BTF type metadata with other source-layout tools. | [value_relayout.cpp](../tools/componentizer/migrate/value_relayout.cpp) |
| BTF schema migration emitted as LLVM IR; the native backend owns codegen. | [version_pass.cpp](../tools/componentizer/migrate/version_pass.cpp) |

### tools/componentizer/native_set

| Job | Module |
|---|---|
| Append new substrate interfaces without renumbering retained native contracts. | [append_function_types.cpp](../tools/componentizer/native_set/append_function_types.cpp) |
| Refresh retained image storage without replacing its nominal type graph. | [append_static_vars.cpp](../tools/componentizer/native_set/append_static_vars.cpp) |
| Add allocation descriptions without renumbering an already linked image's function/type IDs. The native machine object and all FUNC graphs stay intact. | [append_storage_views.cpp](../tools/componentizer/native_set/append_storage_views.cpp) |
| Recover omitted static VAR descriptions from actual native IR and encoded complete type graphs. This describes types, not storage or write authority. | [append_variable_types.cpp](../tools/componentizer/native_set/append_variable_types.cpp) |
| Apply stock context/reference contracts to linked registration metadata. Release requires and consumes an already-owned pointer; it creates no new reference. Acquire/nullable results come from the recorded stock contract. Native instructions, prototypes, existing flags and IDs retain. | [apply_context_flags.cpp](../tools/componentizer/native_set/apply_context_flags.cpp) |
| Provide array native fields compiler interfaces. | [array_native_fields.h](../tools/componentizer/native_set/array_native_fields.h) |
| Provide array native reader implementation. | [array_native_reader.c](../tools/componentizer/native_set/array_native_reader.c) |
| Check every actual address in an acyclic source selection. The leaf proof still establishes the allocation, exact member, qualifiers and lifetime; a selection itself supplies none of those facts. Keep the original value and its condition/edges, and never re-read a pointer or select a CPU here. Cycles, variable offsets, NULL and loaded… | [bound_object_consumers.h](../tools/componentizer/native_set/bound_object_consumers.h) |
| Provide build native contexts implementation. | [build-native-contexts.sh](../tools/componentizer/native_set/build-native-contexts.sh) |
| Focused boundary timing diagnostic, not a replacement entry or admission gain. Every target uses this same body. The original symbol is a direct kfunc call. | [call_cost.bpf.c](../tools/componentizer/native_set/call_cost.bpf.c) |
| Warm each loaded copy before collecting paired, alternating trials. | [call_cost.cpp](../tools/componentizer/native_set/call_cost.cpp) |
| Inline assembly does not keep a C declaration alive in LLVM IR. Restore only the missing void(void) declaration of a registered original function from its actual image prototype. Leave all machine instructions, register outputs, DF, memory effects and stack proofs to the existing CALL machinery. | [call_declarations.h](../tools/componentizer/native_set/call_declarations.h) |
| The checked importer validates calls whose called operand strips to this source. Follow that same relation through pointer casts/zero GEPs, rather than scanning every image instruction again for each native symbol. | [call_sites.h](../tools/componentizer/native_set/call_sites.h) |
| LLVM's call merging can drop arbitrary instruction metadata even when both calls carry the same node. Equal call-site attributes survive that merge. Carry the already checked import, never infer an import from .ksyms alone. | [call_witness.h](../tools/componentizer/native_set/call_witness.h) |
| Preserve and import registered native calls in one configured Linux C unit. | [compile_original_unit.py](../tools/componentizer/native_set/compile_original_unit.py) |
| Compiler-created kfunc declarations cross the same native boundary as source imports. Match their source prototype against the actual image; this is metadata for dependency accounting, not registration or pointer authority. | [compiler_imports.h](../tools/componentizer/native_set/compiler_imports.h) |
| Retain missing callable types from actual homogeneous function-pointer tables. Optimized wrappers may carry an inlined callee's debug prototype instead. | [complete_table_entry_types.cpp](../tools/componentizer/native_set/complete_table_entry_types.cpp) |
| Encoded values describe their physical bytes only. Their logical-value contract must be composed before any source allocation can bind to them. | [computed_scalar_vars.h](../tools/componentizer/native_set/computed_scalar_vars.h) |
| Source identity alone misses conditional compilation in unchanged headers. Keep final expanded tokens, resolved expression semantics, kernel configuration and defined inline dependencies. These facts only restrict an existing source substitution; spelling does not determine C semantics. | [configured_source.h](../tools/componentizer/native_set/configured_source.h) |
| Restore the original C call before checking its native prototype. | [constant_formal_calls.h](../tools/componentizer/native_set/constant_formal_calls.h) |
| Fold known bytes from an immutable definition into the original copy. No source address is substituted or compared, and the destination retains its original bounds and write obligations. Mutable/interposable storage, pointer relocations and indeterminate bytes stay untouched. | [constant_local_initializers.h](../tools/componentizer/native_set/constant_local_initializers.h) |
| Recognize an entire native wrapper, not a callee spelling. Its only value operation must be the already checked, indivisible GS pointer producer. | [cpu_pointer_reads.h](../tools/componentizer/native_set/cpu_pointer_reads.h) |
| Only the existing original-layout CPU storage producer participates. Loaded pointers, incoming formals, variable offsets and arbitrary integer addresses keep their existing lifetime/argument obligations. | [cpu_storage_calls.h](../tools/componentizer/native_set/cpu_storage_calls.h) |
| Provide data descriptions compiler interfaces; entry points `scalarDataDescription`, `constantDataDescription`, `sameScalarDataStorage`. | [data_descriptions.h](../tools/componentizer/native_set/data_descriptions.h) |
| Clang describes a C _Bool register through an unsigned i1-to-byte debug conversion. It changes no executable bits: the native register is still i1. | [debug_scalar_arguments.h](../tools/componentizer/native_set/debug_scalar_arguments.h) |
| Parse the shared X-macro list as data; do not generate source/prototypes. | [declarations.h](../tools/componentizer/native_set/declarations.h) |
| Retain source operations before inlining, including operations compiled out by a Linux configuration. This produces facts; it admits no executable code. | [derived_source_cfg.h](../tools/componentizer/native_set/derived_source_cfg.h) |
| Bind source contract expressions to declarations. BTF context tags contain C spelling rather than ASTs when WARN_CONTEXT_ANALYSIS is disabled. Accept the direct identifier form here; complex forms stay explicit, never grants. | [derived_source_effects.h](../tools/componentizer/native_set/derived_source_effects.h) |
| Experimental direct interfaces. These names are ignored without the single kernel ablation Kconfig and arm. Calls terminate the analysis, including callbacks: native safety/progress and Linux lifetime discipline are premises. | [diagnostic_native_contracts.h](../tools/componentizer/native_set/diagnostic_native_contracts.h) |
| Recover omitted direct-location descriptions through the existing native type graph. This creates no type or allocation. Unsupported DWARF forms, annotations and ambiguous nominal records retain their refusal. | [direct_storage_types.h](../tools/componentizer/native_set/direct_storage_types.h) |
| A physical VAR is usable only when source and native value expressions describe the same C declaration and bits. Loads retain the original low source bits; stores explicitly zero-extend to the native storage width. | [encoded_storage_values.h](../tools/componentizer/native_set/encoded_storage_values.h) |
| Provide encoded value driver implementation; entry points `encoded_step`, `main`. | [encoded_value_driver.cpp](../tools/componentizer/native_set/encoded_value_driver.cpp) |
| The same C state transitions are compiled separately for the native oracle. | [encoded_value_fixture.c](../tools/componentizer/native_set/encoded_value_fixture.c) |
| Provide encoded value program implementation; entry points `encoded_step`, `encoded_values`. | [encoded_value_program.c](../tools/componentizer/native_set/encoded_value_program.c) |
| Export the actual optimized Linux body through an ordinary C entry. No missing argument values or function bodies are reconstructed. | [export_body_abi.cpp](../tools/componentizer/native_set/export_body_abi.cpp) |
| Describe real strong ELF objects through their configured C typeof witnesses. COMMON descriptions resolve to those objects; they supply no new storage. | [export_data_descriptions.cpp](../tools/componentizer/native_set/export_data_descriptions.cpp) |
| Retain an init/exit body only when none of its executable dependencies expire. | [export_retained_code.cpp](../tools/componentizer/native_set/export_retained_code.cpp) |
| Give an optimized load projection its own checked C prototype. Original native functions are retained without changing their instructions. | [export_scalar_loads.cpp](../tools/componentizer/native_set/export_scalar_loads.cpp) |
| An existing ksym declaration is already a typed external boundary. Cutting an eBPF body must retain its section, debug prototype and contract metadata. Definitions cut from the closure remain ordinary unresolved eBPF callees. | [extracted_declarations.h](../tools/componentizer/native_set/extracted_declarations.h) |
| A compiler failure selects an existing whole-function native boundary. It supplies no signature, registration, flag or argument contract. Those remain the declared catalog's data and NativeSet's ordinary checked import. | [failed_native_selection.h](../tools/componentizer/native_set/failed_native_selection.h) |
| Provide fence body capture implementation. | [fence_body_capture.c](../tools/componentizer/native_set/fence_body_capture.c) |
| Run after all generated descriptions have been added and before resolving BTF IDs. Generated recursive declarations can otherwise retain duplicate encodings of the same named type. Keep ordinary libbpf equivalence rules; the runtime still compares the resulting nominal IDs and full prototypes. No caller may retain numeric type IDs or… | [finalize_btf.h](../tools/componentizer/native_set/finalize_btf.h) |
| Rebind allocation coordinates after the final kallsyms link, without changing nominal IDs, adding storage, or moving the allocated native BTF section. | [finalize_linked_storage.cpp](../tools/componentizer/native_set/finalize_linked_storage.cpp) |
| Provide flexible native driver implementation; entry points `prepare`, `main`, `input`. | [flexible_native_driver.cpp](../tools/componentizer/native_set/flexible_native_driver.cpp) |
| Provide flexible native fields compiler interfaces. | [flexible_native_fields.h](../tools/componentizer/native_set/flexible_native_fields.h) |
| Native differential oracle only; no hook or extra call in compiled code. | [flexible_native_oracle.c](../tools/componentizer/native_set/flexible_native_oracle.c) |
| Provide flexible native program implementation; entry points `flexible_storage`. | [flexible_native_program.c](../tools/componentizer/native_set/flexible_native_program.c) |
| Provide flexible native reader implementation. | [flexible_native_reader.c](../tools/componentizer/native_set/flexible_native_reader.c) |
| A static flexible-array initializer enlarges the allocation, not its C record type. Keep that distinction in DATASEC and never resize the record. Elements must have a complete, fixed stride. Pointer pointees do not affect that stride; by-value records and arrays must themselves be complete. | [flexible_storage_extent.h](../tools/componentizer/native_set/flexible_storage_extent.h) |
| Parse with the matching kernel configuration and format_contracts.cpp. | [format_contract_capture.c](../tools/componentizer/native_set/format_contract_capture.c) |
| Global arg:address accepts user address bits, never kernel-memory authority. Every executable use must pass this exact value to an imported native parameter whose matching image carries the same address-only contract. | [forwarded_addresses.h](../tools/componentizer/native_set/forwarded_addresses.h) |
| A checked imported bound becomes an ordinary global-call precondition. This changes no instructions and supplies no range without the loader's paired caller check. Only unchanged formal operands carry the precondition. | [forwarded_scalar_bounds.h](../tools/componentizer/native_set/forwarded_scalar_bounds.h) |
| Native arguments have independent contracts. A size/address/reference tag on another formal must not erase this formal's nominal object obligation. Function-wide and unknown annotations remain conservative; each actual native call still checks every original argument contract. | [forwarded_trusted_arguments.h](../tools/componentizer/native_set/forwarded_trusted_arguments.h) |
| Native user pointers supply address bits, never kernel-memory authority. Propagate a leaf's checked address contract only through an exact pointer or representation cast. Integer computations may feed local comparisons; loading, storing, returning or otherwise escaping address bits is refused. | [forwarded_user_contracts.h](../tools/componentizer/native_set/forwarded_user_contracts.h) |
| Provide function static driver implementation; entry points `main`. | [function_static_driver.cpp](../tools/componentizer/native_set/function_static_driver.cpp) |
| Provide function static program implementation; entry points `function_static`. | [function_static_program.c](../tools/componentizer/native_set/function_static_program.c) |
| Provide function static reader implementation. | [function_static_reader.c](../tools/componentizer/native_set/function_static_reader.c) |
| Clang omits extern VAR debug records. Reuse a complete, retained source record only when its name and physical LLVM storage match the unique persistent image VAR, and either its full source graph matches or every use is a fixed scalar read with its complete enclosing layout checked. This emits metadata, not an import, allocation,… | [global_declarations.h](../tools/componentizer/native_set/global_declarations.h) |
| Only the containing allocation is observed. Reuse the complete scalar/ pointer-cell layout comparison; pointee graphs are not accessed or called. Nested aggregates and bitfields remain outside this address-only rule. | [global_identities.h](../tools/componentizer/native_set/global_identities.h) |
| Mixed field accesses and native calls must refer to the same original allocation. Only fixed, described scalar accesses and ordinary embedded object addresses participate. Loaded pointer bits may be compared, never dereferenced, stored or forwarded by this rule. | [global_object_uses.h](../tools/componentizer/native_set/global_object_uses.h) |
| A C typedef changes a name, not the allocated object. A structure VAR must name the same record used by pointer prototypes: the verifier retains the VAR's type ID when it creates the symbol pointer. Do not cross qualifiers, type tags or declaration contracts while resolving aliases. | [global_storage_views.h](../tools/componentizer/native_set/global_storage_views.h) |
| Provide header prototype capture implementation. | [header_prototype_capture.c](../tools/componentizer/native_set/header_prototype_capture.c) |
| Infer native address contracts from image source bodies and checked leaves. No executable IR, image type ID, prototype or native binding is changed. | [infer_user_contracts.cpp](../tools/componentizer/native_set/infer_user_contracts.cpp) |
| Linux's __ADDRESSABLE emits retention storage in this linker-discarded section. A missing symbol alone proves nothing about allocation: inspect the linked executable's sections, then retain every source runtime use. | [initializer_references.h](../tools/componentizer/native_set/initializer_references.h) |
| Provide inline body capture implementation. | [inline_body_capture.c](../tools/componentizer/native_set/inline_body_capture.c) |
| Record arguments are outside the single-register result change. | [integer_record_argument.c](../tools/componentizer/native_set/integer_record_argument.c) |
| Clang already splits x86 INTEGER record results across RAX and RDX. Recognize that physical result while retaining the logical BTF record. Pointer and floating fields do not become untyped scalar capabilities. | [integer_record_result.h](../tools/componentizer/native_set/integer_record_result.h) |
| Provide integer record test.bpf implementation; entry points `probe`, `indirect`, `scalar_address`. | [integer_record_test.bpf.c](../tools/componentizer/native_set/integer_record_test.bpf.c) |
| Provide integer record test compiler interfaces. | [integer_record_test.h](../tools/componentizer/native_set/integer_record_test.h) |
| Provide integer record test module implementation. | [integer_record_test_module.c](../tools/componentizer/native_set/integer_record_test_module.c) |
| Diagnostic readback only. Call once after admission, outside the call path. | [jit_readback.h](../tools/componentizer/native_set/jit_readback.h) |
| Storage needs the executable's allocation and DWARF records as well as its BTF. A detached type graph alone has no local-symbol inventory. Read all binding facts from the explicitly supplied native image; other compiler passes can keep using the detached type input. | [kernel_global_storage_pass.cpp](../tools/componentizer/native_set/kernel_global_storage_pass.cpp) |
| Linker boundaries are not allocations. Resolve a persistent, gap-free run of complete native objects, then index those objects rather than dereferencing a fabricated boundary VAR or walking beyond the first object's BTF extent. | [kernel_linker_arrays.h](../tools/componentizer/native_set/kernel_linker_arrays.h) |
| Select the same original CPU instance as Linux's offset-array expression. The source array must already be bound to immutable native storage. Neither its numeric contents nor a cast can manufacture the selected capability. | [kernel_percpu_storage.h](../tools/componentizer/native_set/kernel_percpu_storage.h) |
| The const-void ksym form denotes address bits without any memory extent or callable contract. All native address producers share this description. | [kernel_symbol_addresses.h](../tools/componentizer/native_set/kernel_symbol_addresses.h) |
| Provide kernel symbol driver implementation; entry points `main`. | [kernel_symbol_driver.cpp](../tools/componentizer/native_set/kernel_symbol_driver.cpp) |
| Provide kernel symbol fixture implementation; entry points `label_address`, `label_delta`, `label_store`. | [kernel_symbol_fixture.c](../tools/componentizer/native_set/kernel_symbol_fixture.c) |
| Provide local initializer driver implementation; entry points `main`. | [local_initializer_driver.cpp](../tools/componentizer/native_set/local_initializer_driver.cpp) |
| A compiler escape keeps the real automatic-object initialization in IR. | [local_initializer_fixture.c](../tools/componentizer/native_set/local_initializer_fixture.c) |
| Provide local initializer program implementation; entry points `local_initializer`. | [local_initializer_program.c](../tools/componentizer/native_set/local_initializer_program.c) |
| This is used only while proving an entire original body read-only, never to recover addresses after changing a segment base. In particular it must not refine per-CPU spans in the general inline-assembly effect analysis. | [memory_effects.h](../tools/componentizer/native_set/memory_effects.h) |
| Replay generated exports into their owning native LLVM unit before final optimization. Import no second copy of the unit's original code or data. | [merge_provider_exports.cpp](../tools/componentizer/native_set/merge_provider_exports.cpp) |
| Provide named alias driver implementation; entry points `main`. | [named_alias_driver.cpp](../tools/componentizer/native_set/named_alias_driver.cpp) |
| Provide named alias fixture implementation; entry points `main`. | [named_alias_fixture.c](../tools/componentizer/native_set/named_alias_fixture.c) |
| Provide named alias program implementation; entry points `named_alias`. | [named_alias_program.c](../tools/componentizer/native_set/named_alias_program.c) |
| Give retained original private C bodies unique linker/BTF names. No call, parameter, instruction or type is reconstructed; all owning-unit references follow the same LLVM Function value. | [namespace_private_bodies.cpp](../tools/componentizer/native_set/namespace_private_bodies.cpp) |
| Read the physical native entries after LTO. This is an inventory, not a registration decision: debug information alone does not prove an ABI. | [native_abi_inventory.cpp](../tools/componentizer/native_set/native_abi_inventory.cpp) |
| Inspect a direct, identically typed C alias without resolving interposition. Taking source addresses may retain a weak fallback; binding or renaming it still requires the non-interposable public alias below. | [native_alias.h](../tools/componentizer/native_set/native_alias.h) |
| Native instructions stay intact. This only checks whether an instruction template needs symbols beyond its typed LLVM operands. Register allocation can affect assembler conditionals, which remain unresolved. Fixed section records retain normal native module assembly and relocation handling. | [native_asm_imports.h](../tools/componentizer/native_set/native_asm_imports.h) |
| BTF ID assembly does not expose a function address to native LTO. Retain every declared definition's address independently of whether an ordinary checked callback may call it. This preserves ABI liveness, not permission. | [native_boundary_addresses.h](../tools/componentizer/native_set/native_boundary_addresses.h) |
| A pure constant body can leave its result in callers despite noinline. ABI users still check the actual image signature and scalar result below. | [native_constant_entry.h](../tools/componentizer/native_set/native_constant_entry.h) |
| Positive source effects become stock kfunc checks. Absence of an effect is never a proof of atomic safety, locking, RCU protection or reference ownership. | [native_context_contracts.cpp](../tools/componentizer/native_set/native_context_contracts.cpp) |
| These are entry preconditions only. A positive stock registration can require a task context before the ordinary verifier checks the call. It grants no argument, result, memory, reference or RCU capability. | [native_context_contracts.h](../tools/componentizer/native_set/native_context_contracts.h) |
| A source storage description, not effects or write authority. Compare field names/types as well as actual allocated cells: a same-sized field permutation must not silently bind a changed definition to a different original field. | [native_data.h](../tools/componentizer/native_set/native_data.h) |
| Direct entry-body aliases let a transaction include its resident providers. An alias skips only the existing ENDBR and reserved NOP, never a body operation. | [native_entry_bodies.cpp](../tools/componentizer/native_set/native_entry_bodies.cpp) |
| On Linux x86-64 a zero-argument fastcc integer/void function uses the same return register and stack call/return convention as C. There are no argument registers to remap. Retain fastcc on the body and all its native callers; the normal entry importer still checks the complete actual image prototype. Physical arity alone is… | [native_entry_convention.h](../tools/componentizer/native_set/native_entry_convention.h) |
| Compile resident native versions from source IR, sharing the original data and calling unchanged kernel symbols. No runtime generator or code cache. | [native_image_versions.cpp](../tools/componentizer/native_set/native_image_versions.cpp) |
| Source dependencies for trusted native versions, not shared-state effects. Stop at unchanged native functions: their storage stays in the original image. Traverse helpers that have no native body so normal LLVM inlining can retain them in the selected unit; extraction still refuses residual privates. | [native_import_plan.h](../tools/componentizer/native_set/native_import_plan.h) |
| Make selected original C functions callable by ordinary GPL modules. | [native_imports.cpp](../tools/componentizer/native_set/native_imports.cpp) |
| LLD's stock LTO resolution: p = prevailing, l = final definition within the linkage unit. A weak source body is usable only when both are true. | [native_link_resolution.h](../tools/componentizer/native_set/native_link_resolution.h) |
| Register the LLVM pass that infers native memory contracts through inferNativeMemoryContracts. | [native_memory_contracts.cpp](../tools/componentizer/native_set/native_memory_contracts.cpp) |
| Provide native memory contracts compiler interfaces; entry points `describeUnusedNativeAddresses`, `inferNativeMemoryContracts`, `tooManyUses`. | [native_memory_contracts.h](../tools/componentizer/native_set/native_memory_contracts.h) |
| Import an existing ordinary definition before optimization. This compares both physical storage and the complete C type, including union alternatives, bitfields and opaque-pointer pointees. It grants no new memory authority. | [native_public_data.h](../tools/componentizer/native_set/native_public_data.h) |
| LLVM permits a source global unnamed_addr constant to merge into an equal constant whose address is significant. ConstantMerge then keeps the latter's address property. Only the source must promise address insignificance; requiring it again on the original rejects that ordinary LLVM result. This applies only to complete equal byte… | [native_public_initializer.h](../tools/componentizer/native_set/native_public_initializer.h) |
| Only gaps between complete, nonoverlapping C record members are padding. Treat each member's entire extent as live, including unions and nested records. No union alternative or missing type description establishes a gap. | [native_public_padding.h](../tools/componentizer/native_set/native_public_padding.h) |
| An ordinary export names the original C allocation. Records, unions and per-CPU sections retain their normal Kbuild relocation handling. | [native_public_storage.h](../tools/componentizer/native_set/native_public_storage.h) |
| One source-scope/reference family. It uses the actual configured Linux primitive definitions; the compiler must retain their stock scope calls. | [native_rcu_source_family.c](../tools/componentizer/native_set/native_rcu_source_family.c) |
| An unaligned ordinary scalar makes the aggregate MEMORY. Bitfields have their separate declared-interval proof below. | [native_record_words.h](../tools/componentizer/native_set/native_record_words.h) |
| Inherit existing stock reference contracts only through an exact forwarding body and the image's complete logical prototype. A pointee type alone does not identify the reference-count domain. | [native_reference_contracts.cpp](../tools/componentizer/native_set/native_reference_contracts.cpp) |
| A two-word native result can bind only through the checked entry service. | [native_result_attach.c](../tools/componentizer/native_set/native_result_attach.c) |
| A declaration tag cannot grant a second native result register. | [native_result_negative.bpf.c](../tools/componentizer/native_set/native_result_negative.bpf.c) |
| Volatile targets preserve real native calls through Linux LTO. | [native_result_workload.c](../tools/componentizer/native_set/native_result_workload.c) |
| Provide native retention.bpf implementation; entry points `probe`. | [native_retention.bpf.c](../tools/componentizer/native_set/native_retention.bpf.c) |
| Keep declared native entries callable with their original source C ABI. The initialized address table prevents native IPO from dropping argument slots. It adds no call, body adapter, dispatcher or executed check. | [native_retention.cpp](../tools/componentizer/native_set/native_retention.cpp) |
| Fixture for a private native body whose unused first C formal is removed. | [native_retention_module.c](../tools/componentizer/native_set/native_retention_module.c) |
| Join source definitions by their declaration and compilation unit, not a linker-assigned numeric suffix. All renaming precedes native code generation. | [native_source_names.cpp](../tools/componentizer/native_set/native_source_names.cpp) |
| A missing typed view is not a compilation failure. Use the upstream const-void ksym form: it relocates an address without claiming a memory extent, pointee type or lifetime. The normal verifier decides whether its uses verify; the trusted path and final linker can still consume the body. Linux owns every original initializer,… | [native_symbol_relocations.h](../tools/componentizer/native_set/native_symbol_relocations.h) |
| Follow a real typed data alias, or the existing original-data export when LLVM retains its public name as the allocation's name. Never shorten names or reinterpret an offset/cast as the original table. | [native_table_entry.h](../tools/componentizer/native_set/native_table_entry.h) |
| Retain actual C declaration types without recompiling existing native code. | [native_type_witnesses.cpp](../tools/componentizer/native_set/native_type_witnesses.cpp) |
| Preserve Clang's x86 value ABI. Logical BTF records keep their identity; byval and sret attributes describe storage, not executable adapters. | [native_value_abi.h](../tools/componentizer/native_set/native_value_abi.h) |
| Preserve a source function's completed BTF prototype on identical native IR. | [native_version_btf.cpp](../tools/componentizer/native_set/native_version_btf.cpp) |
| Report the existing native manager's BTF name requirement before a batch. | [native_version_names.cpp](../tools/componentizer/native_set/native_version_names.cpp) |
| Reverse only the complete decoder emitted by lowerFiniteSymbolResults. The native pointer replaces that pointer view directly; no integer becomes an address, and no selector value is guessed when an actual argument is NULL. The caller must separately check the matching native result and arguments. | [nullable_result_calls.h](../tools/componentizer/native_set/nullable_result_calls.h) |
| An allocated original object's address can cross a checked native boundary. No field access, offset, pointer storage or unknown call is authorized here. The stock loader resolves its actual VAR, and the verifier checks the native prototype and argument contracts. Source storage stays external and mutable. | [object_arguments.h](../tools/componentizer/native_set/object_arguments.h) |
| Exact allocated cells and padding, with run-length compression. This is a physical storage contract, not a hash or a pointer/provenance permission. | [object_formals.h](../tools/componentizer/native_set/object_formals.h) |
| Provide pointer argument layout compiler interfaces; entry points `checkedNativePointerArgument`. | [pointer_argument_layout.h](../tools/componentizer/native_set/pointer_argument_layout.h) |
| Provide pooled static reader implementation. | [pooled_static_reader.c](../tools/componentizer/native_set/pooled_static_reader.c) |
| Keep generated VAR/DATASEC descriptions consistent with the actual ELF. | [prepare_global_vars.cpp](../tools/componentizer/native_set/prepare_global_vars.cpp) |
| Upstream BPF consumes these scalar declarations as CO-RE relocation constants. They name no Linux allocation and allocate no program memory. | [program_storage.h](../tools/componentizer/native_set/program_storage.h) |
| Anonymous immutable byte strings have no C variable identity. LLVM's global unnamed-address promise permits their private constant storage. Named variables, mutable data and instruction-capture cells do not qualify. | [program_string_storage.h](../tools/componentizer/native_set/program_string_storage.h) |
| Load-only callers of the declared original native bodies. Never execute. | [protocol_controls.c](../tools/componentizer/native_set/protocol_controls.c) |
| Opens and loads one caller; never attaches or calls BPF_PROG_TEST_RUN. | [protocol_load.c](../tools/componentizer/native_set/protocol_load.c) |
| Provide prototype capture implementation. | [prototype_capture.c](../tools/componentizer/native_set/prototype_capture.c) |
| Compare the source layout along a read, including every enclosing member's name/offset/extent. Unread pointer fields supply no capability and their pointee prototypes are not part of this read interface. | [read_globals.h](../tools/componentizer/native_set/read_globals.h) |
| One image-driven logical C adapter for every declared native boundary. Generated source is an input to ABI/layout checking, not registration proof. | [record_adapters.cpp](../tools/componentizer/native_set/record_adapters.cpp) |
| Native backing for generated, image-typed call frames. Only the generated typed acquire/release entries are kfuncs; these untyped internals are not. | [record_frame_memory.c](../tools/componentizer/native_set/record_frame_memory.c) |
| Bulk native registration metadata from a generated boundary and original BTF. No bodies, prototypes, parameter tags or indirect target sets are invented. | [register_boundary.cpp](../tools/componentizer/native_set/register_boundary.cpp) |
| Relink retained Linux objects and provide the shared pahole/storage wrapper, including completion of an already emitted nominal graph. | [relink_registered_image.py](../tools/componentizer/native_set/relink_registered_image.py) |
| Replay complete export classes on a consumer's native IR and catalogs. | [replay_exports.py](../tools/componentizer/native_set/replay_exports.py) |
| Preserve source addresses and proven native call ABIs, without entry padding. | [reserve_entry_slots.cpp](../tools/componentizer/native_set/reserve_entry_slots.cpp) |
| Keep native source initcall order when only standalone objects are rebuilt. | [retained_initcalls.py](../tools/componentizer/native_set/retained_initcalls.py) |
| Load scoped native-set callers in KVM and retain compressed verifier evidence. | [run_kvm.py](../tools/componentizer/native_set/run_kvm.py) |
| Build native-set load-only protocol callers; optionally run the loader in a guest. | [run_protocol_controls.py](../tools/componentizer/native_set/run_protocol_controls.py) |
| Provide runtime constant driver implementation; entry points `run`, `main`. | [runtime_constant_driver.cpp](../tools/componentizer/native_set/runtime_constant_driver.cpp) |
| Provide runtime constant program implementation; entry points `p_runtime_native_shift`, `p_runtime_change_source`, `runtime_change`. | [runtime_constant_program.c](../tools/componentizer/native_set/runtime_constant_program.c) |
| A source-less linker declaration can still read the exact bits of a uniquely allocated native integer. This imports no pointer or write role. | [scalar_linker_aliases.h](../tools/componentizer/native_set/scalar_linker_aliases.h) |
| Recognize one scalar read followed by affine value operations, modeled modulo the DWARF stack width. No second read, address offset or branch fits. A logical source value may bind directly only through the identity check; a different encoding describes physical bytes with an unresolved contract. | [scalar_storage_expression.h](../tools/componentizer/native_set/scalar_storage_expression.h) |
| Registration can retain several exports; compiler source lookup is unique. | [select_compiler_catalog.cpp](../tools/componentizer/native_set/select_compiler_catalog.cpp) |
| Provide side storage compiler interfaces; entry points `isSideStorage`, `bindSideStorage`, `bindSideWrites`. | [side_storage.h](../tools/componentizer/native_set/side_storage.h) |
| Provide sleepable registration delta implementation; entry points `ebpfos_sleepable_delta_filter`. | [sleepable_registration_delta.c](../tools/componentizer/native_set/sleepable_registration_delta.c) |
| A saved compiler selection can describe IPO's scalar projection rather than a fresh C call. An explicit full registry may also retain the original ABI. Select that original only on a physical mismatch, with identical effects and no additional declaration contracts to translate. NativeSet and the ordinary verifier subsequently check… | [source_abi_views.h](../tools/componentizer/native_set/source_abi_views.h) |
| An extern array's element comes from C. Its unspecified outer bound comes from the actual ELF allocation; an explicit bound must agree with it. | [source_array_storage.h](../tools/componentizer/native_set/source_array_storage.h) |
| Preserve declared C call boundaries before source optimization in the eBPF preparation build. The ordinary native image does not use this plugin. This does not import a function: the later NativeSet pass still checks the matching image FUNC_PROTO, contracts and outgoing calls before importing it. | [source_boundaries.cpp](../tools/componentizer/native_set/source_boundaries.cpp) |
| Resolve a frontend's opaque call declaration only through the current native selection. This adds no registration: NativeSet checks the declaration, image prototype, contracts and call arguments in its ordinary import loop. | [source_boundary_calls.h](../tools/componentizer/native_set/source_boundary_calls.h) |
| Preserve a declared native interface while its ordinary checked import is deferred. Specializing its body makes an unregistered outside function and loses the original call ABI. This only inhibits source transformations: the image prototype, argument contracts and actual import still need checking. | [source_call_boundaries.h](../tools/componentizer/native_set/source_call_boundaries.h) |
| Harvest positive source effects even when diagnostics are compiled out. Selected exact macro scopes retain their original bodies until the LLVM importer can bind an existing stock operation; unselected builds stay intact. | [source_context_effects.cpp](../tools/componentizer/native_set/source_context_effects.cpp) |
| Provide source declaration debug compiler interfaces; entry points `sourceDeclarationDebug`; function typedef/qualifier wrappers resolve to the declared source prototype, and malformed function diagnostics identify the declaration. | [source_declaration_debug.h](../tools/componentizer/native_set/source_declaration_debug.h) |
| Preserve actual extern C types which Clang omits from DWARF. The LLVM source pass consumes these compile-time witnesses before lowering. Fixed-signature imports need the same source evidence as variadic imports: a reconstructed image type cannot recover C flexible-array declarations. | [source_declarations.cpp](../tools/componentizer/native_set/source_declarations.cpp) |
| A source-defined helper can preserve the incoming scope without exposing its implementation at each caller. Prove balanced scopes on every CFG edge and exclude opaque calls, assembly and writes outside automatic variables. This grants no pointer fact; the emitted calls still use stock checking. | [source_rcu_calls.h](../tools/componentizer/native_set/source_rcu_calls.h) |
| A concrete native IR fragment still denotes its original C member when DWARF omits its location. Check the complete native parent layout and the existing integer projection before describing the separately allocated cell. | [source_scalar_vars.h](../tools/componentizer/native_set/source_scalar_vars.h) |
| An exact stock source wrapper establishes the primitive's semantics. Bind only that actual static-inline source definition, before optimization can erase its scope. The ordinary kfunc checker still checks every emitted call. | [source_scope_calls.h](../tools/componentizer/native_set/source_scope_calls.h) |
| LTO ordinals belong to one compilation, not to a C declaration. Recover the actual ELF spelling through the source declaration and native DWARF. An absent or ambiguous match leaves the ordinary unresolved relocation; this lookup never rejects a body or changes its prototype or instructions. | [source_static_functions.h](../tools/componentizer/native_set/source_static_functions.h) |
| Compiler-local symbol suffixes are not C declaration identities. Match only a static declaration with its source identity, C name and line, including its enclosing function or retained native linkage. Typed binding separately checks the allocation, complete BTF/source type and extent. Calls, stores and escaping addresses do not change… | [source_static_variables.h](../tools/componentizer/native_set/source_static_variables.h) |
| Resolve file-local allocation identity once per compiler invocation. C visibility changes no lifetime, but duplicate ELF names cannot be bound through a name-based typed ksym. Keep the existing extent/section checks. | [static_data_identity.h](../tools/componentizer/native_set/static_data_identity.h) |
| Use the stock typed helper only for the exact read performed by the selected kernel's helper body. A matching GS opcode alone says nothing about the selected object, its layout, or the instruction's effects. | [stock_current_task_reads.h](../tools/componentizer/native_set/stock_current_task_reads.h) |
| Read-only differential: emitted CPU/task helpers versus getcpu/getpid. | [stock_helper_cpu_execute.c](../tools/componentizer/native_set/stock_helper_cpu_execute.c) |
| Captured images retain their source IR in the existing link recipe even after the original per-TU Kbuild objects are retired. Both stock readers use that owner record; their body/type/effect proofs below remain unchanged. | [stock_helper_reads.h](../tools/componentizer/native_set/stock_helper_reads.h) |
| Read the verifier's existing special-protocol identities, not a copied function-name classifier. BTF_ID_LIST labels in Linux have zero ELF size; generated per-ID labels are elements, while the next owner bounds the list. | [stock_kfuncs.h](../tools/componentizer/native_set/stock_kfuncs.h) |
| Exact source forwarding to an already registered stock scope kfunc. This generates compiler aliases, never registrations or pointer permissions. | [stock_scope_aliases.cpp](../tools/componentizer/native_set/stock_scope_aliases.cpp) |
| Provide storage array driver implementation; entry points `main`. | [storage_array_driver.cpp](../tools/componentizer/native_set/storage_array_driver.cpp) |
| Provide storage array fixture implementation; entry points `main`. | [storage_array_fixture.c](../tools/componentizer/native_set/storage_array_fixture.c) |
| Provide storage array program implementation; entry points `storage_array`. | [storage_array_program.c](../tools/componentizer/native_set/storage_array_program.c) |
| Native type vocabulary; allocation coordinates come from the fixture ELF. | [test_aggregate_storage.cpp](../tools/componentizer/native_set/test_aggregate_storage.cpp) |
| Native child IDs are fixed by matched field and named-alias edges. | [test_anchored_storage.cpp](../tools/componentizer/native_set/test_anchored_storage.cpp) |
| Native type vocabulary; allocations and DWARF come from real C objects. | [test_anonymous_storage.cpp](../tools/componentizer/native_set/test_anonymous_storage.cpp) |
| Host fixture BTF for test_append_static_vars.py; never loaded or executed. | [test_append_static_vars.cpp](../tools/componentizer/native_set/test_append_static_vars.cpp) |
| Differential fixture only: retain a proved native array's initializer in independent map storage. This does not demonstrate in-place Linux access. | [test_array_private_storage.cpp](../tools/componentizer/native_set/test_array_private_storage.cpp) |
| Native record vocabulary for bitfield storage, without variable entries. | [test_bitfield_storage.cpp](../tools/componentizer/native_set/test_bitfield_storage.cpp) |
| Exercise test bound object consumers controls; entry points `main`. | [test_bound_object_consumers.cpp](../tools/componentizer/native_set/test_bound_object_consumers.cpp) |
| Host binding controls only: original native functions are never executed. | [test_call_declarations.cpp](../tools/componentizer/native_set/test_call_declarations.cpp) |
| Differential enumeration against the original complete-module predicate. | [test_call_sites.cpp](../tools/componentizer/native_set/test_call_sites.cpp) |
| Exercise test call witness controls; entry points `optimize`, `write`, `main`. | [test_call_witness.cpp](../tools/componentizer/native_set/test_call_witness.cpp) |
| Exercise test compiler imports controls; entry points `main`. | [test_compiler_imports.cpp](../tools/componentizer/native_set/test_compiler_imports.cpp) |
| Exercise test constant formals controls; entry points `main`, `out`. | [test_constant_formals.cpp](../tools/componentizer/native_set/test_constant_formals.cpp) |
| Exercise test constant local initializers controls; entry points `main`. | [test_constant_local_initializers.cpp](../tools/componentizer/native_set/test_constant_local_initializers.cpp) |
| Controls on measured native calls, using the actual image's BTF contracts. | [test_cpu_storage_calls.cpp](../tools/componentizer/native_set/test_cpu_storage_calls.cpp) |
| Exercise test current task.bpf controls; entry points `compare_current`. | [test_current_task.bpf.c](../tools/componentizer/native_set/test_current_task.bpf.c) |
| Only the small generic test input is completed, never a canonical image. | [test_discarded_addressability.cpp](../tools/componentizer/native_set/test_discarded_addressability.cpp) |
| KVM differential fixture only: replace already-bound native imports with independent map cells. Native allocation identity is tested by the binder; this fixture tests executable normalization, not in-place Linux binding. | [test_encoded_private_storage.cpp](../tools/componentizer/native_set/test_encoded_private_storage.cpp) |
| Native vocabulary and complete retained-type comparison for encoded cells. | [test_encoded_storage.cpp](../tools/componentizer/native_set/test_encoded_storage.cpp) |
| Describe compressed native integer cells without inventing source decoding. | [test_encoded_storage.py](../tools/componentizer/native_set/test_encoded_storage.py) |
| Execute storage-width normalization against separate native C in KVM. | [test_encoded_value_guest.py](../tools/componentizer/native_set/test_encoded_value_guest.py) |
| Metadata controls, not an execution fixture or an alternative type checker. | [test_finalize_btf.cpp](../tools/componentizer/native_set/test_finalize_btf.cpp) |
| Exercise test flexible kernel uses controls; entry points `main`. | [test_flexible_kernel_uses.cpp](../tools/componentizer/native_set/test_flexible_kernel_uses.cpp) |
| Read an initialized Linux flexible allocation in place, against native C. | [test_flexible_native_guest.py](../tools/componentizer/native_set/test_flexible_native_guest.py) |
| Keep original IR storage when present and the configured C declaration. Assembly-defined objects need only the declaration; storage stays native. | [test_flexible_native_input.cpp](../tools/componentizer/native_set/test_flexible_native_input.cpp) |
| Host BTF vocabulary and exact ELF coordinates; no kernel execution. | [test_flexible_storage.cpp](../tools/componentizer/native_set/test_flexible_storage.cpp) |
| A stored callback's nominal enum is not an enum value or a call ABI. | [test_forward_enum_storage.cpp](../tools/componentizer/native_set/test_forward_enum_storage.cpp) |
| Host fixture vocabulary: actual native ELF/DWARF supplies the allocations. | [test_fresh_storage.cpp](../tools/componentizer/native_set/test_fresh_storage.cpp) |
| Renamed C statics bind to and read the real native allocation. | [test_function_static_guest.py](../tools/componentizer/native_set/test_function_static_guest.py) |
| Fixture only: retain one real source declaration under a different LLVM spelling, and link a reader against it. The production binder must recover the actual native allocation; the test creates no replacement storage. | [test_function_static_input.cpp](../tools/componentizer/native_set/test_function_static_input.cpp) |
| Complete stored function-pointer prototypes without variable descriptions. | [test_function_storage.cpp](../tools/componentizer/native_set/test_function_storage.cpp) |
| Host compiler controls, with no verifier or execution claim. | [test_global_identities.cpp](../tools/componentizer/native_set/test_global_identities.cpp) |
| Exercise test global storage views controls; entry points `main`. | [test_global_storage_views.cpp](../tools/componentizer/native_set/test_global_storage_views.cpp) |
| Preserve C-produced type IDs; omit only fixture variable descriptions. | [test_graph_storage.cpp](../tools/componentizer/native_set/test_graph_storage.cpp) |
| Generate storage-liveness fixtures without modifying selected Linux bodies. | [test_inert_storage.cpp](../tools/componentizer/native_set/test_inert_storage.cpp) |
| Exercise test integer record kvm controls; entry points `main`. | [test_integer_record_kvm.cpp](../tools/componentizer/native_set/test_integer_record_kvm.cpp) |
| Exercise test integer record result controls; entry points `main`. | [test_integer_record_result.cpp](../tools/componentizer/native_set/test_integer_record_result.cpp) |
| Host BTF fixture and standalone-header build check, not a kernel image. | [test_kernel_symbol_addresses.cpp](../tools/componentizer/native_set/test_kernel_symbol_addresses.cpp) |
| Exercise live address observations and publication refusals on host inputs. | [test_kernel_symbol_addresses.py](../tools/componentizer/native_set/test_kernel_symbol_addresses.py) |
| Keep linker addresses scalar while compiling all source uses unchanged. | [test_kernel_symbol_guest.py](../tools/componentizer/native_set/test_kernel_symbol_guest.py) |
| Compile a local constant record without importing a nonexistent object. | [test_local_initializer_guest.py](../tools/componentizer/native_set/test_local_initializer_guest.py) |
| Exercise test memory effects controls; entry points `main`. | [test_memory_effects.cpp](../tools/componentizer/native_set/test_memory_effects.cpp) |
| Test the actual ConstantMerge result after compiler-local symbol renaming. | [test_merged_storage.cpp](../tools/componentizer/native_set/test_merged_storage.cpp) |
| Fixed byte packets keep their own checked span beside a kernel object. | [test_mixed_storage_calls.cpp](../tools/componentizer/native_set/test_mixed_storage_calls.cpp) |
| Bind a named object retained with anonymous ConstantMerge debug data. | [test_named_alias_guest.py](../tools/componentizer/native_set/test_named_alias_guest.py) |
| One native boundary family. Unsafe-context controls are load-only; the separate source lifetime/copy families execute their valid contexts. | [test_native_context_family.c](../tools/componentizer/native_set/test_native_context_family.c) |
| Exercise test native entry convention controls; entry points `main`. | [test_native_entry_convention.cpp](../tools/componentizer/native_set/test_native_entry_convention.cpp) |
| Link against the generated native padding family. The C callers deliberately have no LLVM visibility of the fastcc bodies: this checks the machine ABI. | [test_native_entry_conventions.c](../tools/componentizer/native_set/test_native_entry_conventions.c) |
| Fixture vocabulary only; the allocations and source types come from C/DWARF. | [test_native_enum_storage.cpp](../tools/componentizer/native_set/test_native_enum_storage.cpp) |
| Native provider facts follow the complete body and preserve machine code. | [test_native_memory_contracts.py](../tools/componentizer/native_set/test_native_memory_contracts.py) |
| Pick a real private constant with a file-static C declaration for the compiler fixture. This reads source metadata; it grants no storage rights. | [test_native_pool_input.cpp](../tools/componentizer/native_set/test_native_pool_input.cpp) |
| One real native RCU lookup family. Invalid lifetime controls are load-only. | [test_native_rcu_family.c](../tools/componentizer/native_set/test_native_rcu_family.c) |
| Generic class PoC executor; loads and runs the generated BPF entry. | [test_record_frames_execute.c](../tools/componentizer/native_set/test_record_frames_execute.c) |
| Mutate the real native guard unit/aggregate, never replacement kernel bodies. | [test_refresh_internal_unit.cpp](../tools/componentizer/native_set/test_refresh_internal_unit.cpp) |
| Retained type vocabulary with one existing allocation and a checked FUNC. | [test_retained_storage.cpp](../tools/componentizer/native_set/test_retained_storage.cpp) |
| Native and compiled readers use the same original boot capture cells. | [test_runtime_constant_guest.py](../tools/componentizer/native_set/test_runtime_constant_guest.py) |
| Exercise test scalar storage expression controls; entry points `main`. | [test_scalar_storage_expression.cpp](../tools/componentizer/native_set/test_scalar_storage_expression.cpp) |
| Bind an original source import against a real kernel and record both loads. | [test_source_static_function_guest.py](../tools/componentizer/native_set/test_source_static_function_guest.py) |
| Focused compiler fixture: the production declaration binder, without storage. | [test_source_static_functions.cpp](../tools/componentizer/native_set/test_source_static_functions.cpp) |
| Read-only allocation metadata for test_static_storage_encoding.py. | [test_static_storage_vars.cpp](../tools/componentizer/native_set/test_static_storage_vars.cpp) |
| Bind split array storage and compare mutable fixture cells in KVM. | [test_storage_array_guest.py](../tools/componentizer/native_set/test_storage_array_guest.py) |
| Native type vocabulary; allocation extents come only from the fixture ELF. | [test_unsized_storage.cpp](../tools/componentizer/native_set/test_unsized_storage.cpp) |
| One boundary family: native Linux's existing syscall caller versus verified eBPF's direct native put_timespec64 call, including complete accessible bytes. | [test_user_contract_family.c](../tools/componentizer/native_set/test_user_contract_family.c) |
| Native vocabulary for C void pointer declarations and their qualifiers. | [test_void_storage.cpp](../tools/componentizer/native_set/test_void_storage.cpp) |
| One stock timed-loop family; no kernel function replacement. | [timed_loop.bpf.c](../tools/componentizer/native_set/timed_loop.bpf.c) |
| Compare the complete loop result/store prefix, including a timed escape. | [timed_loop.cpp](../tools/componentizer/native_set/timed_loop.cpp) |
| Keep the historical flag as a driver-compatible request for production binding, not a pre-verifier refusal based on missing type descriptions. | [typed_kernel_globals.cpp](../tools/componentizer/native_set/typed_kernel_globals.cpp) |
| Publication cannot turn a Linux allocation into private program state. Follow executable operands and every live initializer, excluding debug witnesses. Unknown source assembly prevents proving that an allocation is dead. An unreferenced external declaration allocates no program memory; unresolved assembly still has to pass ordinary… | [typed_kernel_globals.h](../tools/componentizer/native_set/typed_kernel_globals.h) |

### tools/componentizer/plan

| Job | Module |
|---|---|
| User addresses describe scalar representations. Only the kernel-buffer role carries a span, copied from the caller's already-described ABI. | [asm_argument_roles.h](../tools/componentizer/plan/asm_argument_roles.h) |
| An empty source template emits no machine instruction. Operand flow, clobbers, branches and the consumer's proof domain remain separate facts. | [asm_barrier.h](../tools/componentizer/plan/asm_barrier.h) |
| Recover the unspecified high halves of narrow register constraints only from the original native callers. A 32-bit constraint by itself is not a MOV32 instruction and establishes no such fact. | [asm_caller_registers.h](../tools/componentizer/plan/asm_caller_registers.h) |
| This source ABI fact survives removal of a callee's body/debug scope during unit extraction. It concerns DF only, not LLVM argument register placement. | [asm_direction_abi.h](../tools/componentizer/plan/asm_direction_abi.h) |
| Facts about native source state, not an instruction lowering. In particular this analysis neither replaces GS accesses nor grants pointer provenance. | [asm_direction_flag.h](../tools/componentizer/plan/asm_direction_flag.h) |
| Provide asm fault lifter compiler interfaces; entry points `liftFaultLoad`. | [asm_fault_lifter.h](../tools/componentizer/plan/asm_fault_lifter.h) |
| Standalone batch and a module-pass entry point for WK's preparation stage. | [asm_file_batch.cpp](../tools/componentizer/plan/asm_file_batch.cpp) |
| Memory intrinsics retain the runtime C ABI even when LTO has removed the original library declaration. Recover that prototype, not an implementation: the selected ELF body still goes through the ordinary MC translator. TLI supplies the target's library names; arbitrary assembly entries acquire no convention from this rule, and… | [asm_file_batch.h](../tools/componentizer/plan/asm_file_batch.h) |
| Provide asm file binding compiler interfaces; entry points `fullRegister`, `inlineABI`, `cABI`. | [asm_file_binding.h](../tools/componentizer/plan/asm_file_binding.h) |
| Read-only join of the saved M2 graph and the configured machine image. | [asm_file_census.cpp](../tools/componentizer/plan/asm_file_census.cpp) |
| M2's direct-call structural measurement. This does not establish that a body compiles, that its inline assembly is lowered, or that it verifies. | [asm_file_closure.h](../tools/componentizer/plan/asm_file_closure.h) |
| Lift saved native assembly objects into LLVM IR with symbol and machine-feature inputs. | [asm_file_lift.cpp](../tools/componentizer/plan/asm_file_lift.cpp) |
| Source-machine CFG check only. The stock verifier still checks the actual acquired token and its release after ordinary instruction lowering. | [asm_file_user_window.h](../tools/componentizer/plan/asm_file_user_window.h) |
| Provide asm function lifter compiler interfaces; entry points `registerPortWidth`, `stringPortWidth`, `trapContextRequirement`. | [asm_function_lifter.h](../tools/componentizer/plan/asm_function_lifter.h) |
| Select an immediate only when the source x86 constraint permits it. Otherwise an allowed register alternative retains the full input value. | [asm_immediate_constraints.h](../tools/componentizer/plan/asm_immediate_constraints.h) |
| LLVM represents an indirect output as a pointer argument even when the constraint permits a register. Select that register allocation and expose its scalar result. Operand numbers and the source template stay unchanged; the selected instructions still go through MC and FunctionEmitter. | [asm_indirect_outputs.h](../tools/componentizer/plan/asm_indirect_outputs.h) |
| Provide asm inline constraints compiler interfaces; entry points `bind`. | [asm_inline_constraints.h](../tools/componentizer/plan/asm_inline_constraints.h) |
| Decode unique inline-assembly expansions in parallel and count exact templates, constraints, MC opcodes and owning source sites; retain undecoded forms explicitly. | [asm_inline_inventory.h](../tools/componentizer/plan/asm_inline_inventory.h) |
| Bind the source's LLVM constraints, assemble with MC, and reuse the same register/flags translator as file assembly. Ordinary memory reads can feed that computation; ordinary scalar MOV stores are IR assignments. Atomics and machine contexts need their effect lowerings. No instruction with an unsupported effect is dropped. | [asm_inline_lifter.h](../tools/componentizer/plan/asm_inline_lifter.h) |
| The object decoder sees instruction bytes emitted by assembler directives, which the recording parser does not report as MCInsts. Keep the failed lifting attempt's diagnosis when that second parser has no instructions. | [asm_inline_requirements.h](../tools/componentizer/plan/asm_inline_requirements.h) |
| Exact instruction-effect leaves retain their original function, pointer argument and linkage. Only caller-context stock verification can establish that this pointer denotes an IRQ-token slot and that restoration is owed. | [asm_irq_exports.h](../tools/componentizer/plan/asm_irq_exports.h) |
| Provide asm lifter compiler interfaces; entry points `emitSymbolAttribute`, `emitCommonSymbol`, `emitZerofill`. | [asm_lifter.h](../tools/componentizer/plan/asm_lifter.h) |
| Assemble original module-level assembly, without compiling or rewriting C. | [asm_module_object.cpp](../tools/componentizer/plan/asm_module_object.cpp) |
| Read module-level assembler definitions structurally. An assignment is not a function prototype, and a weak alias can be overridden by the link. | [asm_module_symbols.h](../tools/componentizer/plan/asm_module_symbols.h) |
| Own the MCContext for the whole decoding/lifting operation. MCInst operands must never outlive it, including operands supplied by symbolization. | [asm_object.h](../tools/componentizer/plan/asm_object.h) |
| Assemble a complete LLVM inline template, including Linux metadata, in memory. The resulting bytes/relocations, not template spelling, establish the instructions executed around a literal call. | [asm_object_assembler.h](../tools/componentizer/plan/asm_object_assembler.h) |
| A private frame is a constant allocation below the caller's stack. Entry stacks, saved-register slots and frame addresses escaping into other state are deliberately outside this model. Alignment creates a private object; its padding is never guessed from the native caller's address. | [asm_private_frames.h](../tools/componentizer/plan/asm_private_frames.h) |
| Keep the CALL target in the bytecode relocation and its fault continuation in ordinary CFG. The annotation owns neither the callee nor its execution. | [asm_protected_call.h](../tools/componentizer/plan/asm_protected_call.h) |
| Prove address + remaining = entry address + entry remaining, modulo the machine word. Match PHIs by predecessor, never by operand position. Cycles must return to the same pair with the same displacement; every other leaf must be the two entry operands. This is an SSA induction, not a loop bound. | [asm_register_progress.h](../tools/componentizer/plan/asm_register_progress.h) |
| Original result positions: a proven input identity, constant, or retained result. | [asm_register_results.h](../tools/componentizer/plan/asm_register_results.h) |
| These PC-relative records patch instruction immediates at boot. They do not make the assembly-time value a constant of the running kernel. Linked images merge the records into init data; retain the group extents from their linker symbols as well as named sections in relocatable input. | [asm_runtime_sites.h](../tools/componentizer/plan/asm_runtime_sites.h) |
| Resolve the relative fields of Linux's packed records. ET_REL coordinates include the target section; a section-relative offset alone is ambiguous. | [asm_sections.h](../tools/componentizer/plan/asm_sections.h) |
| Bind a CALL's SP identity, without interpreting a template's spelling. The whole-module MC pass supplies its independently decoded callee ABI. | [asm_stack_call.h](../tools/componentizer/plan/asm_stack_call.h) |
| Native C entry has DF clear. REP STOS writes AX's low word, decrements CX to zero and advances DI; it does not change SP or the condition flags. The constraint-bound SP value is passed through, never read from BPF's SP. | [asm_string_store.h](../tools/componentizer/plan/asm_string_store.h) |
| A result may be absent on an asm-goto successor. Ignore it only if the source caller cannot observe this dynamic result there, including PHI edges. | [asm_successor_results.h](../tools/componentizer/plan/asm_successor_results.h) |
| These records can change trap dispatch or supply a returning continuation. Their binding is a separate rule; a no-return annotation cannot replace it. | [asm_terminal_trap.h](../tools/componentizer/plan/asm_terminal_trap.h) |
| Decode the configured alternative, including empty originals. Template spelling cannot establish whether this CPU actually executes STAC/CLAC. | [asm_user_window.h](../tools/componentizer/plan/asm_user_window.h) |
| LLVM MC can omit ignored legacy prefixes from MCInst flags. Source STAC and CLAC use their exact three-byte forms before acquiring/releasing a token. | [asm_user_window_opcode.h](../tools/componentizer/plan/asm_user_window_opcode.h) |
| Scalar qwords hold pairs of dwords in overlapping XMM/YMM/ZMM registers. Legacy SSE writes preserve upper tasks; VEX/EVEX writes zero them. No LLVM vector operation is needed by the BPF backend. Unbound tasks are frozen unknowns and participate in the function emitter's ordinary live-state rejection. | [asm_vector_state.h](../tools/componentizer/plan/asm_vector_state.h) |
| Compare one ops-slot BTF prototype with its named function in one vmlinux. | [btf_entry_compare.c](../tools/componentizer/plan/btf_entry_compare.c) |
| Report a named BTF FUNC parameter's pointer target in one ELF image. | [btf_function_arg.c](../tools/componentizer/plan/btf_function_arg.c) |
| Report same-image BTF FUNC prototype IDs and their coarse LLVM ABI shape. | [btf_function_probe.c](../tools/componentizer/plan/btf_function_probe.c) |
| Report same-size BTF struct members at an LLVM GEP byte offset. | [btf_member_at_offset.c](../tools/componentizer/plan/btf_member_at_offset.c) |
| Report named aggregate availability in one same-image BTF read. | [btf_named_type_probe.c](../tools/componentizer/plan/btf_named_type_probe.c) |
| Audit provider BTF IDs against resolved set8 data in the same vmlinux. | [btf_set8_membership.py](../tools/componentizer/plan/btf_set8_membership.py) |
| Provide buffer mov data compiler interfaces; entry points `emitBufferMovData`. | [buffer_mov_data.h](../tools/componentizer/plan/buffer_mov_data.h) |
| r1..r5 use the ordinary x86 call ABI: RDI, RSI, RDX, RCX, R8. Check the complete window before making any address or memory access. All branches restore the original flags. DF is local to this operation. | [buffer_stos_data.h](../tools/componentizer/plan/buffer_stos_data.h) |
| Inventory BUG/WARN callsite flags in saved component LLVM IR. | [bug_flags_round.py](../tools/componentizer/plan/bug_flags_round.py) |
| Provide build implementation. | [build.sh](../tools/componentizer/plan/build.sh) |
| List IR calls above the five-register BPF call limit without changing IR. | [call_abi_audit.cpp](../tools/componentizer/plan/call_abi_audit.cpp) |
| Audit over-limit IR calls in saved BPF codegen failures. | [call_abi_frontier.py](../tools/componentizer/plan/call_abi_frontier.py) |
| Pack direct internal calls above BPF's five-register ABI into an IR frame. | [call_abi_pack.cpp](../tools/componentizer/plan/call_abi_pack.cpp) |
| Try the optional direct-call frame pass on saved call ABI failures. | [call_abi_pack_trial.py](../tools/componentizer/plan/call_abi_pack_trial.py) |
| Rank all observed machine-operation blockers in a saved codegen round. | [closure_frontier.py](../tools/componentizer/plan/closure_frontier.py) |
| Provide constructor execute fixture implementation; entry points `original_constructor`, `bound_constructor`, `constructor_effect`. | [constructor_execute_fixture.c](../tools/componentizer/plan/constructor_execute_fixture.c) |
| Provide constructor fixture compiler interfaces; entry points `constructor_effect`. | [constructor_fixture.h](../tools/componentizer/plan/constructor_fixture.h) |
| Provide constructor lens fixture implementation. | [constructor_lens_fixture.c](../tools/componentizer/plan/constructor_lens_fixture.c) |
| Provide constructor source fixture implementation; entry points `original_constructor`. | [constructor_source_fixture.c](../tools/componentizer/plan/constructor_source_fixture.c) |
| Rerun the four ownership cuts with scaled measured execution weights. | [cut_sensitivity.py](../tools/componentizer/plan/cut_sensitivity.py) |
| Vary one matched dynamic field key at a time in a combined cut. | [cut_site_influence.py](../tools/componentizer/plan/cut_site_influence.py) |
| Drop stack save/restore pairs after inlining removes all dynamic allocas. | [dead_stackframes.cpp](../tools/componentizer/plan/dead_stackframes.cpp) |
| Audit which earlier E2 dynamic field keys match the planner's exact IR sites. | [dynamic_key_audit.py](../tools/componentizer/plan/dynamic_key_audit.py) |
| Typed proof services require a readable scalar source and writable status. Linux's original exception handler supplies the emitted MOV's recovery. | [fault_load_data.h](../tools/componentizer/plan/fault_load_data.h) |
| Provide fault rep data compiler interfaces; entry points `emitFaultRepData`. | [fault_rep_data.h](../tools/componentizer/plan/fault_rep_data.h) |
| Provide fault store data compiler interfaces; entry points `emitFaultStoreData`. | [fault_store_data.h](../tools/componentizer/plan/fault_store_data.h) |
| Compare direct type targets named by matched callback typedefs. | [import_callback_target_compare.py](../tools/componentizer/plan/import_callback_target_compare.py) |
| Compare consumer and provider C prototypes in same-build object DWARF. | [import_dwarf_compare.py](../tools/componentizer/plan/import_dwarf_compare.py) |
| Compare direct aggregate pointee layouts in same-build object DWARF. | [import_layout_compare.py](../tools/componentizer/plan/import_layout_compare.py) |
| Compare the next named pointer targets of matching one-hop import layouts. | [import_second_hop_compare.py](../tools/componentizer/plan/import_second_hop_compare.py) |
| Compare typedef pointer members of already-matched direct pointee layouts. | [import_typedef_member_compare.py](../tools/componentizer/plan/import_typedef_member_compare.py) |
| Record typed callback tables and inline assembly beside E2's in-Kbuild IR. | [inventory_pass.cpp](../tools/componentizer/plan/inventory_pass.cpp) |
| Resolve the local branch through MC's object layout. The instruction-only encoder cannot resolve labels and must not discard a pending fixup. | [irq_restore_data.h](../tools/componentizer/plan/irq_restore_data.h) |
| Produced from the matching image by ebpfos-koperation-bindings. A present table is authoritative, including missing descriptors; stale environment IDs must not turn an unsupported image into a call to a different function. | [koperation_binding.h](../tools/componentizer/plan/koperation_binding.h) |
| Small bootstrap entry for image-ID discovery before a pass plugin exists. The LLVM pass and this entry use the same MC-encoded C++ recipe catalog. | [koperation_bindings.cpp](../tools/componentizer/plan/koperation_bindings.cpp) |
| Provide koperation btf id implementation; entry points `integer_size`, `is_void_type`, `matches_type`. | [koperation_btf_id.c](../tools/componentizer/plan/koperation_btf_id.c) |
| Shared by the instruction lifter and its data-emission pass. Runtime descriptor expansion and native emission remain in the L1 substrate. | [koperation_data.h](../tools/componentizer/plan/koperation_data.h) |
| Provide koperation emitter compiler interfaces; entry points `koperationAssembly`. | [koperation_emitter.h](../tools/componentizer/plan/koperation_emitter.h) |
| Report C++ provider inventories against saved lowering/operation metadata. | [koperation_frontier.py](../tools/componentizer/plan/koperation_frontier.py) |
| Provide koperation image ids implementation. | [koperation_image_ids.sh](../tools/componentizer/plan/koperation_image_ids.sh) |
| Discovery must not register an absent metadata kind in LLVMContext. Inspect the instruction's actual tags, including when unrelated source metadata is present; getMetadata(StringRef) can change serialized input. | [koperation_result.h](../tools/componentizer/plan/koperation_result.h) |
| Compile every ready x86 asm form through the IR pass to BPF ELF. | [koperation_smoke.py](../tools/componentizer/plan/koperation_smoke.py) |
| Include after asm_lifter.h. Non-LOCK x86 bit-string updates, decoded by MC. | [mc_bit_update.h](../tools/componentizer/plan/mc_bit_update.h) |
| Called while MCContext and expression operands are alive. P can pass the already-parsed instruction directly, after normalizing its operand ABI. | [mc_instruction_stream.h](../tools/componentizer/plan/mc_instruction_stream.h) |
| LOCK BTS/BTR/BTC change one naturally aligned word. CF is that same atomic operation's old bit, not a reload that can race another CPU. | [mc_locked_bit_update.h](../tools/componentizer/plan/mc_locked_bit_update.h) |
| A LOCK byte update inside one proved integer region has a word-atomic representation. Shift the byte mask; OR/XOR leave every other bit alone, and AND sets every other mask bit. The same atomic linearization and full ordering apply, including concurrent writes to neighboring bytes. Require the containing field and its alignment rather… | [mc_narrow_locked_bits.h](../tools/componentizer/plan/mc_narrow_locked_bits.h) |
| Integer-capacity s/t min-cut for the ownership graph. Input: N E, then E directed edges (from, to, capacity). Nodes 0/1 are source/sink. | [mincut.cpp](../tools/componentizer/plan/mincut.cpp) |
| Report executable module assembly retained by U's linked C closures. | [module_machine_frontier.py](../tools/componentizer/plan/module_machine_frontier.py) |
| Lower explicit typed export bindings to construction-time operations stores. This does not infer that an object owns its table or a reference to its view. | [ops_bindings.cpp](../tools/componentizer/plan/ops_bindings.cpp) |
| Host diagnostic only: view ownership/publication are exercised in KVM. | [ops_bindings_fixture.c](../tools/componentizer/plan/ops_bindings_fixture.c) |
| Retarget an original operations-table store through an owner's typed lens. | [ops_constructor.cpp](../tools/componentizer/plan/ops_constructor.cpp) |
| Host reference-accounting diagnostic; Linux file/VMA ownership runs in KVM. | [ops_owned_fixture.c](../tools/componentizer/plan/ops_owned_fixture.c) |
| Discover a source allocation/table/publication association, not its lifetime. | [ops_owner_path.h](../tools/componentizer/plan/ops_owner_path.h) |
| Compile an owner's declared BTF field path to a read-only LLVM projection. | [ops_projection.cpp](../tools/componentizer/plan/ops_projection.cpp) |
| Discover a constant record table published into a declared argument field. | [ops_publication.h](../tools/componentizer/plan/ops_publication.h) |
| Provide owner publication fixture implementation; entry points `observe_operations`, `owner_factory`. | [owner_publication_fixture.c](../tools/componentizer/plan/owner_publication_fixture.c) |
| Inventory low pointer-tag masks in defined roots, preserving origin limits. | [pointer_tag_inventory.cpp](../tools/componentizer/plan/pointer_tag_inventory.cpp) |
| Provide publication source fixture implementation; entry points `original_constructor`, `other_constructor`. | [publication_source_fixture.c](../tools/componentizer/plan/publication_source_fixture.c) |
| Type 9 retains Linux's shared once-warning and original stack handler. A private status distinguishes the fault edge without assigning a source error register. MOV and balanced stack packing preserve arithmetic flags. | [rdmsr_data.h](../tools/componentizer/plan/rdmsr_data.h) |
| Classify first BPF register-constraint failures from a whole-tree round. | [register_frontier.py](../tools/componentizer/plan/register_frontier.py) |
| A compiled cell replaces a group of once-patched instruction immediates. Its only writer is the original boot patch loop, at the same source point. The mutable variable which supplied that value is never read by consumers. | [runtime_capture.h](../tools/componentizer/plan/runtime_capture.h) |
| Bounded same-TU trace from a caller-output pointer slot to direct load uses. This identifies candidate paths; it does not prove intervening memory effects. | [table_output_slots.cpp](../tools/componentizer/plan/table_output_slots.cpp) |
| Bounded, same-build LLVM IR trace from a pointer parameter to direct stores. Only SSA forwarding and direct calls are followed; aliases through memory, indirect calls, PHIs and selects are deliberately outside this analysis. | [table_parameter_flow.cpp](../tools/componentizer/plan/table_parameter_flow.cpp) |
| Report immediate SSA uses of calls receiving a typed ops-table global. Stops when the returned pointer enters memory or another call. | [table_return_uses.cpp](../tools/componentizer/plan/table_return_uses.cpp) |
| Replay saved Kbuild compile commands with the planner inventory plugin. | [table_use_replay.py](../tools/componentizer/plan/table_use_replay.py) |
| Exercise test asm adc controls; entry points `run`, `main`. | [test_asm_adc.py](../tools/componentizer/plan/test_asm_adc.py) |
| Exercise test asm cmpxchg controls; entry points `run`, `main`. | [test_asm_cmpxchg.py](../tools/componentizer/plan/test_asm_cmpxchg.py) |
| A decoded native DF summary survives extraction without its hidden callee. | [test_asm_direction_extraction.py](../tools/componentizer/plan/test_asm_direction_extraction.py) |
| Compiler diagnostics for source DF facts; no Linux/KVM coverage claim. | [test_asm_direction_flag.py](../tools/componentizer/plan/test_asm_direction_flag.py) |
| Compare the MC DIV64r lift with native x86 divq on its defined domain. | [test_asm_div64.py](../tools/componentizer/plan/test_asm_div64.py) |
| Exercise test asm lifter controls; entry points `run`, `main`. | [test_asm_lifter.py](../tools/componentizer/plan/test_asm_lifter.py) |
| Locked memory arithmetic stays atomic and preserves source barriers. | [test_asm_locked_rmw.py](../tools/componentizer/plan/test_asm_locked_rmw.py) |
| Exercise test asm memory move controls; entry points `run`, `main`. | [test_asm_memory_move.py](../tools/componentizer/plan/test_asm_memory_move.py) |
| Exercise test asm mul64 controls; entry points `run`, `main`. | [test_asm_mul64.py](../tools/componentizer/plan/test_asm_mul64.py) |
| Host diagnostics only: real execution evidence comes from WK/KVM. | [test_asm_runtime_sites.cpp](../tools/componentizer/plan/test_asm_runtime_sites.cpp) |
| Host query of source DF facts; no machine instruction is executed. | [test_asm_source_direction.cpp](../tools/componentizer/plan/test_asm_source_direction.cpp) |
| Native differentials for MC-bound REP STOS and its returned operands. | [test_asm_string_store.py](../tools/componentizer/plan/test_asm_string_store.py) |
| Exercise test asm xadd controls; entry points `run`, `main`. | [test_asm_xadd.py](../tools/componentizer/plan/test_asm_xadd.py) |
| Exercise test asm xchg controls; entry points `run`, `main`. | [test_asm_xchg.py](../tools/componentizer/plan/test_asm_xchg.py) |
| Check frame-packed direct calls preserve values and emit BPF ELF. | [test_call_abi_pack.py](../tools/componentizer/plan/test_call_abi_pack.py) |
| Construct test BTF metadata with libbpf; this fixture emits no program code. | [test_koperation_btf.c](../tools/componentizer/plan/test_koperation_btf.c) |
| Compare LLVM memcpy loop expansion with native C, including guard bytes. | [test_memcpy_loops.py](../tools/componentizer/plan/test_memcpy_loops.py) |
| Compare native memset with the C++ LLVM loop lowering, including guards. | [test_memset_loops.py](../tools/componentizer/plan/test_memset_loops.py) |
| Test input transformation: removing inbounds weakens an optimization promise without changing any address computed by this instruction-family program. | [test_narrow_offsets_fixture.cpp](../tools/componentizer/plan/test_narrow_offsets_fixture.cpp) |
| Build BTF fixtures; the driver also compiles and executes the emitted C. | [test_ops_bindings.cpp](../tools/componentizer/plan/test_ops_bindings.cpp) |
| Boot capture and MC consumer contracts; host diagnostics only. | [test_runtime_capture.py](../tools/componentizer/plan/test_runtime_capture.py) |
| Provide ud2 terminal data compiler interfaces; entry points `emitUd2TerminalData`. | [ud2_terminal_data.h](../tools/componentizer/plan/ud2_terminal_data.h) |
| Provide user window data compiler interfaces; entry points `emitUserWindowData`. | [user_window_data.h](../tools/componentizer/plan/user_window_data.h) |
| Split the scalar input with MOVs through a balanced private stack slot. SHR would change the source arithmetic flags before the faulting opcode. | [wrmsr_data.h](../tools/componentizer/plan/wrmsr_data.h) |
| Inventory target-dependent calls in normal x86 Kbuild IR. | [x86_ir_pass.cpp](../tools/componentizer/plan/x86_ir_pass.cpp) |

### tools/componentizer/plan/fixtures

| Job | Module |
|---|---|
| Exercise asm call effect controls; entry points `call_effect`, `call_reset`. | [asm_call_effect.c](../tools/componentizer/plan/fixtures/asm_call_effect.c) |
| Exercise step entry controls; entry points `retry`, `step_fixture_entry`. | [step_entry.c](../tools/componentizer/plan/fixtures/step_entry.c) |
| Host model storage, supplied directly by the differential harness. | [step_entry.h](../tools/componentizer/plan/fixtures/step_entry.h) |

### tools/componentizer/scope

| Job | Module |
|---|---|
| Invoke the measured C++ argument rules without generating source code. | [argument_preparation.py](../tools/componentizer/scope/argument_preparation.py) |
| Experimental argument contracts for the approved verifier scopes. This tool does not change the default compiler pipeline or insert executable checks. | [arguments.cpp](../tools/componentizer/scope/arguments.cpp) |
| A read-only sufficient class for an empty emitted-body scope. Ordinary verifier admission still proves stack bounds, initialization and control. Reject unknown calls and memory rather than guessing from LLVM attributes. | [body_scope.h](../tools/componentizer/scope/body_scope.h) |
| Provide build implementation. | [build.sh](../tools/componentizer/scope/build.sh) |
| Provide build callx implementation. | [build_callx.sh](../tools/componentizer/scope/build_callx.sh) |
| Provide build loops implementation. | [build_loops.sh](../tools/componentizer/scope/build_loops.sh) |
| Provide build read contracts implementation. | [build_read_contracts.sh](../tools/componentizer/scope/build_read_contracts.sh) |
| Preserve indirect calls in BPF. The verifier checks the actual producer of every target and the field's BTF prototype; the compiler need not find or enumerate targets. No source instruction or argument is rewritten. | [callx.cpp](../tools/componentizer/scope/callx.cpp) |
| Preserve indirect calls in BPF. The verifier checks the actual producer of every target and the field's BTF prototype; the compiler need not find or enumerate targets. No source instruction or argument is rewritten. | [callx.h](../tools/componentizer/scope/callx.h) |
| Provide callx test.bpf implementation; entry points `scalar_ok`, `native_oracle`, `pointer_argument`. | [callx_test.bpf.c](../tools/componentizer/scope/callx_test.bpf.c) |
| Test inputs and a native oracle, not a dispatcher on the compiler path. | [callx_test_module.c](../tools/componentizer/scope/callx_test_module.c) |
| Provide callx test types compiler interfaces; entry points `long`. | [callx_test_types.h](../tools/componentizer/scope/callx_test_types.h) |
| Ordinary kfunc registration for compiler-generated native field entries. scope-fields.def lists entries, never possible callback targets. | [field_registry.c](../tools/componentizer/scope/field_registry.c) |
| Provide fixture.bpf implementation; entry points `scope_fixture_reset`, `scope_case`. | [fixture.bpf.c](../tools/componentizer/scope/fixture.bpf.c) |
| Synthetic callback objects for the scope-C compiler control, never Linux replacement functions. scope-fields.def comes from the C++ compiler. | [fixture.c](../tools/componentizer/scope/fixture.c) |
| A component owns its maps. Keep this observation readable by lookup, without an external writable mmap held by libbpf during program load. | [fixture_load.c](../tools/componentizer/scope/fixture_load.c) |
| Experimental source-loop contract selection. No executable instruction edit. | [loops.cpp](../tools/componentizer/scope/loops.cpp) |
| Provide narrow calls implementation. | [narrow_calls.c](../tools/componentizer/scope/narrow_calls.c) |
| Compile approved verifier scopes at the measured image stage. | [prepare.py](../tools/componentizer/scope/prepare.py) |
| Reporting only; an exit in a known loop does not explain an unknown one. | [protocol_loops.h](../tools/componentizer/scope/protocol_loops.h) |
| Diagnose function annotations blocking ordinary address-result analysis. The annotation-free view exists only in this process; emit no IR or object. | [read_contracts.cpp](../tools/componentizer/scope/read_contracts.cpp) |
| Inspect existing A argument records using the compiler's read-use analysis. No contracts, instructions or option records are changed. | [read_uses.cpp](../tools/componentizer/scope/read_uses.cpp) |
| Compare serialized compiler inputs, including ordinary SSA use-list order. Detailed LLVM hashes are diagnostics, not an equivalence proof or admission. | [roundtrip.cpp](../tools/componentizer/scope/roundtrip.cpp) |
| Existing per-CPU operations keep their typed instruction proofs. Their native CPU selection and preemption discipline come from Linux's source; metadata records this D reliance without altering instructions or checks. | [source_context.h](../tools/componentizer/scope/source_context.h) |
| Check source NULL paths and unchanged instructions in candidate contracts. | [test_arguments.py](../tools/componentizer/scope/test_arguments.py) |
| Exercise closed scalar/stack scope facts using real LLVM inputs. | [test_body_scope.py](../tools/componentizer/scope/test_body_scope.py) |
| Exercise test callx controls; entry points `main`. | [test_callx.cpp](../tools/componentizer/scope/test_callx.cpp) |
| Exercise test callx kvm controls; entry points `write`, `run`, `main`. | [test_callx_kvm.cpp](../tools/componentizer/scope/test_callx_kvm.cpp) |
| Complete loop forests must support the experimental E declaration. | [test_loops.py](../tools/componentizer/scope/test_loops.py) |
| Scope metadata is not an admission verdict or a proof of absent options. | [test_records.py](../tools/componentizer/scope/test_records.py) |
| Check D reports, real helper IDs and propagation without rewriting inputs. | [test_source_context.py](../tools/componentizer/scope/test_source_context.py) |
| A merged LLVM record name cannot establish a source write's nominal type. | [test_write_type_aliases.py](../tools/componentizer/scope/test_write_type_aliases.py) |
| Preparation metadata only. An absent record does not mean fully proven. | [tiers.h](../tools/componentizer/scope/tiers.h) |
| Report equal-sized source/IR record-name mismatches at writes. Explicit source casts can also differ; a mismatch alone proves no error. This reader emits no authority, annotations, bitcode or admission decision. | [write_type_aliases.cpp](../tools/componentizer/scope/write_type_aliases.cpp) |

### tools/componentizer/sections

| Job | Module |
|---|---|
| Provide capture features implementation. | [capture-features.sh](../tools/componentizer/sections/capture-features.sh) |
| Provide guest features.bpf implementation; entry points `capture_features`. | [guest_features.bpf.c](../tools/componentizer/sections/guest_features.bpf.c) |
| Provide guest features implementation; entry points `main`. | [guest_features.c](../tools/componentizer/sections/guest_features.c) |
| The BPF load section describes a program type, not the native lifetime. Attributes survive cloning and physical ABI changes independently of it. | [native_sections.h](../tools/componentizer/sections/native_sections.h) |
| Interpret x86 metadata-only sections before the instruction lifter runs. | [pass.cpp](../tools/componentizer/sections/pass.cpp) |
| Differential test for the section-convention pass (U). | [test.py](../tools/componentizer/sections/test.py) |
| Exercise x86 alt_instr feature and inverted-feature selection natively. | [test_alternative.py](../tools/componentizer/sections/test_alternative.py) |

### tools/componentizer/tests/callx

| Job | Module |
|---|---|
| Compile ordinary indirect calls and execute their field prototypes in KVM. | [test_guest.py](../tools/componentizer/tests/callx/test_guest.py) |

### tools/componentizer/tests

| Job | Module |
|---|---|
| A negative control removes only the compiler's loop declaration. | [default_scope_entry.cpp](../tools/componentizer/tests/default_scope_entry.cpp) |
| Import the fixture's original native getter after source range analysis. | [field_native_entry.cpp](../tools/componentizer/tests/field_native_entry.cpp) |
| Load-only harness: no generated program is attached or executed. | [owned_native_entry.cpp](../tools/componentizer/tests/owned_native_entry.cpp) |
| Original finite index ranges describe checked read-only argument regions. | [test_bounded_readonly_arguments.py](../tools/componentizer/tests/test_bounded_readonly_arguments.py) |
| Exercise test btf array layout controls; entry points `main`. | [test_btf_array_layout.cpp](../tools/componentizer/tests/test_btf_array_layout.cpp) |
| Exercise test btf storage arrays controls; entry points `main`. | [test_btf_storage_arrays.cpp](../tools/componentizer/tests/test_btf_storage_arrays.cpp) |
| A larger alternative contains pointers in the proposed byte tail. | [test_btf_storage_tails.cpp](../tools/componentizer/tests/test_btf_storage_tails.cpp) |
| Whole-image caller facts and scalar byte profiles settle in one emission. | [test_readonly_profile_fixedpoint.py](../tools/componentizer/tests/test_readonly_profile_fixedpoint.py) |
| Exercise test stored pointer arrays controls; entry points `main`. | [test_stored_pointer_arrays.cpp](../tools/componentizer/tests/test_stored_pointer_arrays.cpp) |

### tools/componentizer/tests/frames

| Job | Module |
|---|---|
| Exercise driver controls; entry points `main`. | [driver.cpp](../tools/componentizer/tests/frames/driver.cpp) |
| Exercise program controls; entry points `name`, `nested`, `nested_over_budget`. | [program.c](../tools/componentizer/tests/frames/program.c) |
| Execute native-stack frames and retain precision and budget refusals. | [test_guest.py](../tools/componentizer/tests/frames/test_guest.py) |

### tools/componentizer/tests/native_abi

| Job | Module |
|---|---|
| Exercise aggregate calls controls. | [aggregate_calls.h](../tools/componentizer/tests/native_abi/aggregate_calls.h) |
| Exercise aggregate driver controls; entry points `main`. | [aggregate_driver.cpp](../tools/componentizer/tests/native_abi/aggregate_driver.cpp) |
| Exercise aggregate module controls. | [aggregate_module.c](../tools/componentizer/tests/native_abi/aggregate_module.c) |
| Exercise aggregate program controls; entry points `native_pair`, `native_wide`, `native_rollback`. | [aggregate_program.c](../tools/componentizer/tests/native_abi/aggregate_program.c) |
| Exercise count calls controls. | [count_calls.h](../tools/componentizer/tests/native_abi/count_calls.h) |
| Exercise count driver controls; entry points `main`. | [count_driver.cpp](../tools/componentizer/tests/native_abi/count_driver.cpp) |
| Exercise count module controls. | [count_module.c](../tools/componentizer/tests/native_abi/count_module.c) |
| Exercise count program controls; entry points `global_count7`, `native_count7`, `indirect_count7`. | [count_program.c](../tools/componentizer/tests/native_abi/count_program.c) |
| Exercise driver controls; entry points `save`, `main`. | [driver.cpp](../tools/componentizer/tests/native_abi/driver.cpp) |
| Exercise module controls. | [module.c](../tools/componentizer/tests/native_abi/module.c) |
| Exercise native record controls. | [native_record.h](../tools/componentizer/tests/native_abi/native_record.h) |
| Exercise native record driver controls; entry points `main`. | [native_record_driver.cpp](../tools/componentizer/tests/native_abi/native_record_driver.cpp) |
| Exercise native record module controls. | [native_record_module.c](../tools/componentizer/tests/native_abi/native_record_module.c) |
| Exercise native record program controls; entry points `native_first`, `indirect_first`, `native_second`. | [native_record_program.c](../tools/componentizer/tests/native_abi/native_record_program.c) |
| Exercise pointer calls controls. | [pointer_calls.h](../tools/componentizer/tests/native_abi/pointer_calls.h) |
| Exercise pointer driver controls; entry points `main`. | [pointer_driver.cpp](../tools/componentizer/tests/native_abi/pointer_driver.cpp) |
| Exercise pointer module controls. | [pointer_module.c](../tools/componentizer/tests/native_abi/pointer_module.c) |
| Exercise pointer program controls; entry points `global_pointer`, `native_pointer`, `indirect_pointer`. | [pointer_program.c](../tools/componentizer/tests/native_abi/pointer_program.c) |
| Exercise program controls; entry points `direct_pair`, `native_pair`, `indirect_pair`. | [program.c](../tools/componentizer/tests/native_abi/program.c) |
| Exercise record pointer controls. | [record_pointer.h](../tools/componentizer/tests/native_abi/record_pointer.h) |
| Exercise record pointer driver controls; entry points `check_record_entry`, `main`. | [record_pointer_driver.cpp](../tools/componentizer/tests/native_abi/record_pointer_driver.cpp) |
| A different original body makes an unintended native-entry binding visible. | [record_pointer_module.c](../tools/componentizer/tests/native_abi/record_pointer_module.c) |
| Exercise record pointer program controls; entry points `global_pair`, `native_pair`, `indirect_pair`. | [record_pointer_program.c](../tools/componentizer/tests/native_abi/record_pointer_program.c) |
| Exercise record result controls. | [record_result.h](../tools/componentizer/tests/native_abi/record_result.h) |
| Exercise record result driver controls; entry points `module_btf`, `main`. | [record_result_driver.cpp](../tools/componentizer/tests/native_abi/record_result_driver.cpp) |
| Exercise record result module controls. | [record_result_module.c](../tools/componentizer/tests/native_abi/record_result_module.c) |
| Exercise record result program controls; entry points `ro_wide`, `ro_array`, `entry_wide`. | [record_result_program.c](../tools/componentizer/tests/native_abi/record_result_program.c) |
| Exercise scalar calls controls. | [scalar_calls.h](../tools/componentizer/tests/native_abi/scalar_calls.h) |
| Exercise scalar driver controls; entry points `main`. | [scalar_driver.cpp](../tools/componentizer/tests/native_abi/scalar_driver.cpp) |
| Exercise scalar module controls. | [scalar_module.c](../tools/componentizer/tests/native_abi/scalar_module.c) |
| Exercise scalar program controls; entry points `native7`, `native10`, `native7zero`. | [scalar_program.c](../tools/componentizer/tests/native_abi/scalar_program.c) |
| Exercise stack controls; entry points `compiled_int_result`, `compiled_void`, `native_int_result`. | [stack.c](../tools/componentizer/tests/native_abi/stack.c) |
| Shared eBPF instruction constructor for native ABI guest drivers. | [stack_controls.h](../tools/componentizer/tests/native_abi/stack_controls.h) |
| Exercise stack driver controls; entry points `main`. | [stack_driver.cpp](../tools/componentizer/tests/native_abi/stack_driver.cpp) |
| Exercise stack link controls. | [stack_link.c](../tools/componentizer/tests/native_abi/stack_link.c) |
| Exercise stack link driver controls; entry points `prepare_native_frames`, `module_btf`, `atomic_load`. | [stack_link_driver.cpp](../tools/componentizer/tests/native_abi/stack_link_driver.cpp) |
| Separate native bodies make an unchanged/fallback entry observable. | [stack_module.c](../tools/componentizer/tests/native_abi/stack_module.c) |
| Result lies in the component context output region. | [stack_types.h](../tools/componentizer/tests/native_abi/stack_types.h) |
| Execute aggregate stack arguments through native kfunc and callx calls. | [test_aggregate_guest.py](../tools/componentizer/tests/native_abi/test_aggregate_guest.py) |
| Execute count stack arguments through native kfunc and callx calls. | [test_count_guest.py](../tools/componentizer/tests/native_abi/test_count_guest.py) |
| Execute the sixth native argument across compiled, kfunc and field calls. | [test_guest.py](../tools/componentizer/tests/native_abi/test_guest.py) |
| Execute prototype-typed native record results through kfuncs and callx in KVM. | [test_native_record_guest.py](../tools/componentizer/tests/native_abi/test_native_record_guest.py) |
| Execute pointer stack arguments through native kfunc and callx calls. | [test_pointer_guest.py](../tools/componentizer/tests/native_abi/test_pointer_guest.py) |
| Execute record_pointer stack arguments through native kfunc and callx calls. | [test_record_pointer_guest.py](../tools/componentizer/tests/native_abi/test_record_pointer_guest.py) |
| Execute checked pointer fields in native record results in KVM. | [test_record_result_guest.py](../tools/componentizer/tests/native_abi/test_record_result_guest.py) |
| Execute scalar stack arguments through native kfunc and callx calls. | [test_scalar_guest.py](../tools/componentizer/tests/native_abi/test_scalar_guest.py) |
| Execute native stack arguments and hidden result buffers in a real guest. | [test_stack_guest.py](../tools/componentizer/tests/native_abi/test_stack_guest.py) |
| Link native stack-value entries and call their original symbols in KVM. | [test_stack_link_guest.py](../tools/componentizer/tests/native_abi/test_stack_link_guest.py) |
| Exercise types controls. | [types.h](../tools/componentizer/tests/native_abi/types.h) |

### tools/componentizer/tests/percpu

| Job | Module |
|---|---|
| Exercise driver controls; entry points `main`. | [driver.cpp](../tools/componentizer/tests/percpu/driver.cpp) |
| Exercise program controls; entry points `existing`, `selected`. | [program.c](../tools/componentizer/tests/percpu/program.c) |
| Execute the production per-CPU lowering on each of four guest CPUs. | [test_guest.py](../tools/componentizer/tests/percpu/test_guest.py) |

### tools/componentizer/tests/protocol_loops

| Job | Module |
|---|---|
| Exercise driver controls; entry points `cpu_pid`, `cpu`, `execution`. | [driver.c](../tools/componentizer/tests/protocol_loops/driver.c) |
| Exercise observe controls; entry points `observe`. | [observe.h](../tools/componentizer/tests/protocol_loops/observe.h) |
| Exercise program controls; entry points `entry`. | [program.c](../tools/componentizer/tests/protocol_loops/program.c) |
| Paired KVM diagnostics for the proposed generic protocol-loop contract. | [test_guest.py](../tools/componentizer/tests/protocol_loops/test_guest.py) |

### tools/componentizer/whole_kernel

| Job | Module |
|---|---|
| MC calls and runtime patch records are not LLVM operand uses. Retain their existing source declarations so ordinary lowering sees their ABI or original boot-capture binding. This discovers names only: unknown symbols and local labels gain no ABI, and alternatives still need configured instruction/effect lowering. | [assembly_declarations.h](../tools/componentizer/whole_kernel/assembly_declarations.h) |
| Classify first BPF call-ABI codegen failures in a whole-kernel census. | [audit_call_abi.py](../tools/componentizer/whole_kernel/audit_call_abi.py) |
| Classify libbpf's missing extern BTF symbols against the matching LTO IR. | [audit_externs.py](../tools/componentizer/whole_kernel/audit_externs.py) |
| Extract the failing register state from verifier invalid-access rows. | [audit_invalid_access.py](../tools/componentizer/whole_kernel/audit_invalid_access.py) |
| Match first unknown-opcode failures to the saved whole-kernel guest logs. | [audit_unknown_opcodes.py](../tools/componentizer/whole_kernel/audit_unknown_opcodes.py) |
| Expose native C entries with their original prototypes and contexts; retain the separate diagnostic load-entry interface for compiler controls. | [batch_driver.cpp](../tools/componentizer/whole_kernel/batch_driver.cpp) |
| Measurement loader: libbpf and the guest's unmodified BPF_PROG_LOAD path. | [batch_load.cpp](../tools/componentizer/whole_kernel/batch_load.cpp) |
| Bounded per-function extraction for the whole-image measurement. | [batch_units.cpp](../tools/componentizer/whole_kernel/batch_units.cpp) |
| Compare bit counts, constant 32-bit quotient/remainder results and immediate/register bit-mask branches with Native C, optionally including original signed-IR controls alongside the Source fallback; entry points `main`. | [bit_count_driver.cpp](../tools/componentizer/whole_kernel/bit_count_driver.cpp) |
| Provide bit count, constant 32-bit quotient/remainder and 32/64-bit mask-branch fixtures, including a noncontiguous sign-extended immediate; entry points `clz32_zero`, `ctz32_zero`, `clz64_zero`. | [bit_count_fixture.c](../tools/componentizer/whole_kernel/bit_count_fixture.c) |
| Provide bit count fixture compiler interfaces; entry points `clz32_zero`, `ctz32_zero`, `clz64_zero`. | [bit_count_fixture.h](../tools/componentizer/whole_kernel/bit_count_fixture.h) |
| Provide bit count program implementation; entry points `bit_counts`. | [bit_count_program.c](../tools/componentizer/whole_kernel/bit_count_program.c) |
| Emit BPF with image-dependent operation IDs and nonallocated symbolic operation records for final load relocation, source-use invariants with finite recursive field-path expressions and stock nonnull argument annotations; forward upstream LLVM backend options for focused register-allocation comparisons. | [bpf_codegen.cpp](../tools/componentizer/whole_kernel/bpf_codegen.cpp) |
| Pack isolated four-byte BPF scalar spills after wide frame objects. | [bpf_spill_layout.h](../tools/componentizer/whole_kernel/bpf_spill_layout.h) |
| Measurement names distinguish LTO functions whose source debug names collide. | [btf_function_names.h](../tools/componentizer/whole_kernel/btf_function_names.h) |
| Provide build native backend implementation. | [build-native-backend.sh](../tools/componentizer/whole_kernel/build-native-backend.sh) |
| Provide build native linkage implementation. | [build-native-linkage.sh](../tools/componentizer/whole_kernel/build-native-linkage.sh) |
| Provide build native targets implementation. | [build-native-targets.sh](../tools/componentizer/whole_kernel/build-native-targets.sh) |
| Provide build source image implementation. | [build-source-image.sh](../tools/componentizer/whole_kernel/build-source-image.sh) |
| Provide build trusted component implementation. | [build-trusted-component.sh](../tools/componentizer/whole_kernel/build-trusted-component.sh) |
| Provide build implementation. | [build.sh](../tools/componentizer/whole_kernel/build.sh) |
| Build configured source with parallel disjoint-ID readers feeding the shared unit store and compiler workers. | [compile_source.py](../tools/componentizer/whole_kernel/compile_source.py) |
| Retain direct-call and hardware-event dependencies introduced by compilation. | [compiled_calls.cpp](../tools/componentizer/whole_kernel/compiled_calls.cpp) |
| Select a whole-image source class for rebuilding retained component outputs. | [component_rebuild_inventory.cpp](../tools/componentizer/whole_kernel/component_rebuild_inventory.cpp) |
| Select source protocols before extraction or native imports remove their original loops. E assumes native progress; it proves no termination theorem and changes no executable instruction. F is the verifier's default policy, recorded separately from options actually used by this function. | [default_scope.h](../tools/componentizer/whole_kernel/default_scope.h) |
| Classify first missing BTF symbols by their exact linked-IR uses. | [extern_use_audit.cpp](../tools/componentizer/whole_kernel/extern_use_audit.cpp) |
| During extraction a retained global's declaration may not yet be listed in its compile unit. Walk its real attachment too, before dead-debug cleanup. | [field_ranges.h](../tools/componentizer/whole_kernel/field_ranges.h) |
| Enumerate fixed alternatives and bounded induction offsets for observations. This describes the diagnostic's private input domain, not a production contract. Cyclic, NULL, integer and loaded addresses remain unsupported. Keep roots separate when a diagnostic observes several independently owned objects. | [fixed_writer_addresses.h](../tools/componentizer/whole_kernel/fixed_writer_addresses.h) |
| Provide frame probe implementation; entry points `frame_probe`. | [frame_probe.c](../tools/componentizer/whole_kernel/frame_probe.c) |
| Provide frame probe compiler interfaces; entry points `frame_probe`. | [frame_probe.h](../tools/componentizer/whole_kernel/frame_probe.h) |
| Provide frame probe driver implementation; entry points `main`. | [frame_probe_driver.cpp](../tools/componentizer/whole_kernel/frame_probe_driver.cpp) |
| Find how a function uses a global whose initializer references a callback. | [global_ref_audit.cpp](../tools/componentizer/whole_kernel/global_ref_audit.cpp) |
| Describe this function's actual fixed stores to native symbols. Bounds, storage writability and scalar layout remain verifier obligations. A tag on a caller never authorizes a callee, and an unknown destination grants nothing. Recompute after lowering so repeated emission cannot retain stale source permissions or change executable IR. | [global_writes.h](../tools/componentizer/whole_kernel/global_writes.h) |
| Calls outside this cut keep the native ABI. The kernel stack walk follows local calls and function addresses, including callbacks passed to native iterators. Cycles among these bodies cannot form a finite BPF stack walk. | [local_recursion.h](../tools/componentizer/whole_kernel/local_recursion.h) |
| Expand LLVM zero counts to integer operations for the BPF v3 backend. | [lower_cttz.cpp](../tools/componentizer/whole_kernel/lower_cttz.cpp) |
| Recover optimized LLVM IR for every module in an LTO kernel build. | [modules.py](../tools/componentizer/whole_kernel/modules.py) |
| Provide native call clobber driver implementation; entry points `prepare`, `main`, `input`. | [native_call_clobber_driver.cpp](../tools/componentizer/whole_kernel/native_call_clobber_driver.cpp) |
| Provide native call clobber fixture implementation; entry points `native_call_clobber`. | [native_call_clobber_fixture.c](../tools/componentizer/whole_kernel/native_call_clobber_fixture.c) |
| Provide native call clobber fixture compiler interfaces. | [native_call_clobber_fixture.h](../tools/componentizer/whole_kernel/native_call_clobber_fixture.h) |
| Native tracing arguments occupy aligned u64 slots. Retain a full slot load through code generation: byte expansion would erase the verifier's typed pointer result. This is an entry ABI fact, not an ordinary pointer promise. | [native_context_alignment.h](../tools/componentizer/whole_kernel/native_context_alignment.h) |
| Keep native linkage names and original boot captures for compiled readers. | [native_linkage_names.cpp](../tools/componentizer/whole_kernel/native_linkage_names.cpp) |
| Test inputs use the configured native headers, including generated config. | [native_record_extent.c](../tools/componentizer/whole_kernel/native_record_extent.c) |
| Provide native record extent driver implementation; entry points `main`. | [native_record_extent_driver.cpp](../tools/componentizer/whole_kernel/native_record_extent_driver.cpp) |
| Provide native record extent program implementation; entry points `native_record_extent`. | [native_record_extent_program.c](../tools/componentizer/whole_kernel/native_record_extent_program.c) |
| A C bool/char/short result defines only its low return-register bits. LLVM's BPF call lowering otherwise permits a wider test of that register. Keep the logical result type and prototype; materialize its width at the physical call boundary, where InstCombine cannot erase the narrowing. Compiled globals need this at address or extent… | [native_scalar_results.h](../tools/componentizer/whole_kernel/native_scalar_results.h) |
| Source assembly reaching this point has survived the checked IR lifter. Earlier target-assembly producers must identify BPF with bpf.asm. This is needed even for data directives accepted by both assemblers. KOperations and protected BPF calls already have their own structured descriptions. | [native_sequence_inputs.h](../tools/componentizer/whole_kernel/native_sequence_inputs.h) |
| Emit shared Source allocations required by native assembly | [source_native_storage.h](../tools/componentizer/whole_kernel/source_native_storage.h) preserves aggregate bytes and pointer initializers, emits the existing NativeSequence allocation program and cold symbol metadata, and materializes ordinary references to the shared native address. BPF codegen also carries logical Source SCT declarations to registered ordinary direct-call sites through the existing NativeSequence backend, resolving the actual machine CALL to its Source body without exporting an alias entry or trampoline body. |
| Focused native/BPF comparisons using shared C and LLVM assembly inputs. | [native_sequence_kvm.py](../tools/componentizer/whole_kernel/native_sequence_kvm.py) |
| A load-test caller may borrow an actual, permanently allocated kernel object. A byte-map allocation never establishes this object identity. Select only complete mutable globals or original-layout CPU-area members; pointer cells, init/exit allocations and duplicate names supply no input. | [native_storage_inputs.h](../tools/componentizer/whole_kernel/native_storage_inputs.h) |
| Resolve source component entries against the execution image's real BTF. | [native_targets.cpp](../tools/componentizer/whole_kernel/native_targets.cpp) |
| Provide native va list driver implementation; entry points `prepare`, `main`. | [native_va_list_driver.cpp](../tools/componentizer/whole_kernel/native_va_list_driver.cpp) |
| The fixture constructs the same INTEGER-only SysV list as the native variadic caller, including transitions from saved registers to stack. | [native_va_list_fixture.c](../tools/componentizer/whole_kernel/native_va_list_fixture.c) |
| Provide native va list fixture compiler interfaces. | [native_va_list_fixture.h](../tools/componentizer/whole_kernel/native_va_list_fixture.h) |
| Provide native varargs driver implementation; entry points `prepare`, `main`, `input`. | [native_varargs_driver.cpp](../tools/componentizer/whole_kernel/native_varargs_driver.cpp) |
| Provide native varargs fixture implementation; entry points `native_varargs`. | [native_varargs_fixture.c](../tools/componentizer/whole_kernel/native_varargs_fixture.c) |
| Provide native varargs fixture compiler interfaces. | [native_varargs_fixture.h](../tools/componentizer/whole_kernel/native_varargs_fixture.h) |
| Describe a NULL-only result without changing the source instructions. This is an obligation: the verifier checks every exit before any caller uses it. | [null_results.h](../tools/componentizer/whole_kernel/null_results.h) |
| Provide owned types compiler interfaces; entry points `analyze`, `sameLayout`, `emit`. | [owned_types.h](../tools/componentizer/whole_kernel/owned_types.h) |
| IPO can remove an unused formal from a private function while its source debug prototype keeps that slot. BTF must describe the actual calls, or the JIT's incoming stack area disagrees with the source prototype. Native entries are excluded by the caller; address escapes refuse this cut. | [private_parameter_abi.h](../tools/componentizer/whole_kernel/private_parameter_abi.h) |
| Provide readonly results compiler interfaces; entry points `readonlyScalarStorage`, `readonlyScalarDescription`, `describeReadonlyResults`. | [readonly_results.h](../tools/componentizer/whole_kernel/readonly_results.h) |
| Follow the source record's occupied x86 INTEGER words. The backend retains that logical record in BTF while Clang supplies one or two physical results. | [record_readonly_results.h](../tools/componentizer/whole_kernel/record_readonly_results.h) |
| Compress completed experiment records; never changes BPF code or verdicts. | [result_codec.cpp](../tools/componentizer/whole_kernel/result_codec.cpp) |
| Provide scalar context compiler interfaces; entry points `requireScalarContextOutputs`, `mandatoryScalarContextStore`. | [scalar_context.h](../tools/componentizer/whole_kernel/scalar_context.h) |
| Signature-based differential driver. Source bodies and storage are cloned; the driver supplies scalar values, unobserved pointers or source-described storage for constant-offset integer and pointer-field reads, and records results. | [scalar_test_driver.cpp](../tools/componentizer/whole_kernel/scalar_test_driver.cpp) |
| Diagnostic writer driver: clone one real direct-call unit unchanged, supply private source-sized records, and observe scalar fields / within-record link identity. Absolute addresses from independently owned guests are never compared. | [scalar_writer_test_driver.cpp](../tools/componentizer/whole_kernel/scalar_writer_test_driver.cpp) |
| Archived source-control check, removed from the compiler and excluded from builds. | [source_control.cpp](../archive/tests/source-control/source_control.cpp) |
| Read original debug source ownership without changing bodies. | [source_ownership.cpp](../tools/componentizer/whole_kernel/source_ownership.cpp) |
| Per-function compilation units, or complete source closures for diagnostics. | [split.cpp](../tools/componentizer/whole_kernel/split.cpp) |
| Run the existing compiler rule, then name measurement BTF functions uniquely. | [subprograms.cpp](../tools/componentizer/whole_kernel/subprograms.cpp) |
| Per-function/source-closure extraction and compiled linking; focused Source storage and mutable direct-call KVM controls use the existing initializer and NativeSequence paths, including [source_static_calls.c](../runtime/tests/fixtures/source_static_calls.c). | [test-function-units.py](../tools/componentizer/whole_kernel/test-function-units.py) |
| Compare BPF scalar counts, signed/unsigned constant arithmetic and immediate/register mask branches with Native C inside KVM; retain actual branch instruction forms and streamed-unit equivalence. | [test_bit_count_guest.py](../tools/componentizer/whole_kernel/test_bit_count_guest.py) |
| Exercise test code dependencies controls; entry points `controls`, `main`, `roots`. | [test_code_dependencies.cpp](../tools/componentizer/whole_kernel/test_code_dependencies.cpp) |
| Exercise test compiled calls controls; entry points `CompiledCalls`. | [test_compiled_calls.py](../tools/componentizer/whole_kernel/test_compiled_calls.py) |
| Host controls: one library retains every load root and real direct call. | [test_component_driver.py](../tools/componentizer/whole_kernel/test_component_driver.py) |
| Original frame observations compile through existing KOperations in KVM. | [test_frame_probe_guest.py](../tools/componentizer/whole_kernel/test_frame_probe_guest.py) |
| A changed source body must not inherit an earlier emission's permission. | [test_global_writes.cpp](../tools/componentizer/whole_kernel/test_global_writes.cpp) |
| Native symbol write facts stay local to actual source stores. | [test_global_writes.py](../tools/componentizer/whole_kernel/test_global_writes.py) |
| Lazy extraction byte/metadata controls, plus real Source-window comparison against retained serial units. | [test_lazy_units.py](../tools/componentizer/whole_kernel/test_lazy_units.py) |
| Exact linker aliases keep one mutable object across extraction and O2. | [test_linker_data_aliases.py](../tools/componentizer/whole_kernel/test_linker_data_aliases.py) |
| A sixth argument survives a nested call that changes its native register. | [test_native_call_clobber_guest.py](../tools/componentizer/whole_kernel/test_native_call_clobber_guest.py) |
| Native C parameters carry their actual alignment, even when the program is loaded through the tracing replacement carrier or can sleep. | [test_native_context_alignment.cpp](../tools/componentizer/whole_kernel/test_native_context_alignment.cpp) |
| Execute the retained native-source layout expressions as ordinary BPF. | [test_native_record_extent_guest.py](../tools/componentizer/whole_kernel/test_native_record_extent_guest.py) |
| Exercise test native scalar results controls; entry points `main`. | [test_native_scalar_results.cpp](../tools/componentizer/whole_kernel/test_native_scalar_results.cpp) |
| Exercise test native storage inputs controls; entry points `main`. | [test_native_storage_inputs.cpp](../tools/componentizer/whole_kernel/test_native_storage_inputs.cpp) |
| Exercise test native storage members controls; entry points `main`. | [test_native_storage_members.cpp](../tools/componentizer/whole_kernel/test_native_storage_members.cpp) |
| Compare lowered native va_list operations with a real variadic C caller. | [test_native_va_list_guest.py](../tools/componentizer/whole_kernel/test_native_va_list_guest.py) |
| Native x86 value arguments retain logical BTF with the register filter enabled; encoder selected through guest config. | [test_native_value_encoder.py](../tools/componentizer/whole_kernel/test_native_value_encoder.py) |
| Real source va_start, va_arg and va_copy agree across GP/stack boundaries. | [test_native_varargs_guest.py](../tools/componentizer/whole_kernel/test_native_varargs_guest.py) |
| Native scalar accesses retain their width at an honest alignment of one; target selected through guest config. | [test_native_word_memory.py](../tools/componentizer/whole_kernel/test_native_word_memory.py) |
| Exercise test null results controls; entry points `code`, `main`. | [test_null_results.cpp](../tools/componentizer/whole_kernel/test_null_results.cpp) |
| NULL contracts preserve source instructions and do not erase other results. | [test_null_results.py](../tools/componentizer/whole_kernel/test_null_results.py) |
| Exercise test primitive readers controls; entry points `main`. | [test_primitive_readers.cpp](../tools/componentizer/whole_kernel/test_primitive_readers.cpp) |
| Original primitive reader contracts remain read-only and preserve source roles. | [test_primitive_readers.py](../tools/componentizer/whole_kernel/test_primitive_readers.py) |
| Generated input maps cannot exempt an original Linux allocation. | [test_program_storage.cpp](../tools/componentizer/whole_kernel/test_program_storage.cpp) |
| Source ownership is compiler bookkeeping, separate from executable IR. | [test_readonly_kernel_results.cpp](../tools/componentizer/whole_kernel/test_readonly_kernel_results.cpp) |
| Permanent result descriptions preserve the existing program-lifetime ABI. | [test_readonly_kernel_results.py](../tools/componentizer/whole_kernel/test_readonly_kernel_results.py) |
| Production exposes the actual C entry. Restore only this fixture's program section; retain its source bodies, prototypes and metadata. | [test_record_readers.cpp](../tools/componentizer/whole_kernel/test_record_readers.cpp) |
| Read-only record arguments retain layout and never gain write authority. | [test_record_readers.py](../tools/componentizer/whole_kernel/test_record_readers.py) |
| Exercise test scalar context controls; entry points `main`. | [test_scalar_context.cpp](../tools/componentizer/whole_kernel/test_scalar_context.cpp) |
| Only an original mandatory scalar output access supplies a source assumption. | [test_scalar_context.py](../tools/componentizer/whole_kernel/test_scalar_context.py) |
| Check complete integer-result observations against the existing ABI fixture. | [test_scalar_result_driver.py](../tools/componentizer/whole_kernel/test_scalar_result_driver.py) |
| Keep real C caller interfaces through extraction; invent none for externs. | [test_source_call_prototypes.py](../tools/componentizer/whole_kernel/test_source_call_prototypes.py) |
| Archived source-control fixture, excluded from current test discovery. | [test_source_control.py](../archive/tests/source-control/test_source_control.py) |
| A lazy function must retain its real compilation unit; unknowns stay unknown. | [test_source_ownership.py](../tools/componentizer/whole_kernel/test_source_ownership.py) |
| Exercise test typed readonly results controls; entry points `code`, `show`, `main`. | [test_typed_readonly_results.cpp](../tools/componentizer/whole_kernel/test_typed_readonly_results.cpp) |
| Typed permanent results describe source storage without rewriting its uses. | [test_typed_readonly_results.py](../tools/componentizer/whole_kernel/test_typed_readonly_results.py) |
| Unrelated LLVMContext metadata registrations must not invalidate a unit. | [test_unit_context.py](../tools/componentizer/whole_kernel/test_unit_context.py) |
| Exercise test verifier successes controls; entry points `json`, `result`, `main`. | [test_verifier_successes.cpp](../tools/componentizer/whole_kernel/test_verifier_successes.cpp) |
| Cut a discovered component from native source IR. Calls leaving the group keep their original ABI and bind to the native entry, not a per-call adapter. | [trusted_component.cpp](../tools/componentizer/whole_kernel/trusted_component.cpp) |
| Expose the actual C function as the program entry. Its BTF prototype and native frame describe the arguments and results; there is no synthetic context reader or load-only caller between the entry and its body. | [trusted_entry.h](../tools/componentizer/whole_kernel/trusted_entry.h) |
| One ordinary field of the real producer. This does not promise trust or non-nullness: the load retains its verifier type and the global call must accept that actual value. Qualified pointers need their own producer scope. | [trusted_field_inputs.h](../tools/componentizer/whole_kernel/trusted_field_inputs.h) |
| Describe complete core records without erasing their pointer fields. NULL is allowed; every non-NULL exit must prove the exact core BTF type and lifetime. The description changes no instruction and supplies no assumed provenance. | [typed_readonly_results.h](../tools/componentizer/whole_kernel/typed_readonly_results.h) |
| One instance belongs to one loader invocation: every retry uses the same ELF and field authority. Keep only explicit independent global successes; assumed-valid calls and the final program load result mean different things. | [verifier_successes.h](../tools/componentizer/whole_kernel/verifier_successes.h) |

### tools/componentizer/whole_kernel/koperation-inputs-fixture/recorded

| Job | Module |
|---|---|
| Generated by the C++ p-x86-koperation-data pass. kop-atomic32-v1:xchg:seqcst:old=atomic_exchange_u32(ptr,value) kop-atomic32-v1:cmpxchg:seqcst:old=atomic_cmpxchg_u32(ptr,expected,value) kop-atomic32-v1:add:seqcst:old=atomic_fetch_add_u32(ptr,value) | [koperation_atomic32.generated.h](../tools/componentizer/whole_kernel/koperation-inputs-fixture/recorded/koperation_atomic32.generated.h) |
| Generated by the C++ p-x86-koperation-data pass. kop-atomic64-v1:xchg:seqcst:old=atomic_exchange_u64(ptr,value) kop-atomic64-v1:cmpxchg:seqcst:old=atomic_cmpxchg_u64(ptr,expected,value) kop-atomic64-v1:add:seqcst:old=atomic_fetch_add_u64(ptr,value) | [koperation_atomic64.generated.h](../tools/componentizer/whole_kernel/koperation-inputs-fixture/recorded/koperation_atomic64.generated.h) |
| Generated by the C++ p-x86-koperation-data pass. kop-bit64-v1:test:old=bit_load_u64(base,index) kop-bit64-v1:set:old=atomic_bit_set_u64(base,index) kop-bit64-v1:reset:old=atomic_bit_reset_u64(base,index) kop-bit64-v1:reset_nolock:non_atomic_bit_reset_u64(base,index) | [koperation_bit64.generated.h](../tools/componentizer/whole_kernel/koperation-inputs-fixture/recorded/koperation_bit64.generated.h) |
| Generated by the C++ p-x86-koperation-data pass. kop-cmp-mask32-v1:result=-1-if-unsigned-right-less-than-left-else-0 kop-cmp-mask64-v1:result=-1-if-unsigned-right-less-than-left-else-0 | [koperation_cmp_mask.generated.h](../tools/componentizer/whole_kernel/koperation-inputs-fixture/recorded/koperation_cmp_mask.generated.h) |
| Generated by the C++ p-x86-koperation-data pass. kop-compiler-barrier-v1:compile-order-only kop-pause-v1:no-architectural-state-change;spin-wait-hint | [koperation_compiler_barrier.generated.h](../tools/componentizer/whole_kernel/koperation-inputs-fixture/recorded/koperation_compiler_barrier.generated.h) |
| Generated by the C++ p-x86-koperation-data pass. kop-current-task-v1:trusted-task-ptr=get-current-task-btf() | [koperation_current_task.generated.h](../tools/componentizer/whole_kernel/koperation-inputs-fixture/recorded/koperation_current_task.generated.h) |
| Generated by the C++ p-x86-koperation-data pass. kop-load32-v1:value=load-u32(ptr) | [koperation_load32.generated.h](../tools/componentizer/whole_kernel/koperation-inputs-fixture/recorded/koperation_load32.generated.h) |
| Generated by the C++ p-x86-koperation-data pass. Include after linux/bpf.h and crypto/sha2.h. | [koperation_opcode.generated.h](../tools/componentizer/whole_kernel/koperation-inputs-fixture/recorded/koperation_opcode.generated.h) |
| Generated by the C++ p-x86-koperation-data pass. kop-tzcnt64-v1:zero=64;otherwise=trailing-zero-count-u64 | [koperation_tzcnt64.generated.h](../tools/componentizer/whole_kernel/koperation-inputs-fixture/recorded/koperation_tzcnt64.generated.h) |
| Generated by the C++ p-x86-koperation-data pass. kop-xadd64-v1:seqcst:old=atomic_fetch_add_u64(ptr,delta) | [koperation_xadd64.generated.h](../tools/componentizer/whole_kernel/koperation-inputs-fixture/recorded/koperation_xadd64.generated.h) |
| Generated by the C++ p-x86-koperation-data pass. | [pointer_tag.generated.h](../tools/componentizer/whole_kernel/koperation-inputs-fixture/recorded/pointer_tag.generated.h) |

### tools/eval

| Job | Module |
|---|---|
| Run census and evaluation subcommands with python3 -m tools.eval. | [__main__.py](../tools/eval/__main__.py) |
| Census and evaluation command; optional `--function-events FILE` prefix selects recording context while calculation and orchestration stay in libraries. Command construction remains unchanged unless the caller explicitly supplies that context. | [cli.py](../tools/eval/cli.py) |
| Library handlers exposed by the evaluation command. | [commands.py](../tools/eval/commands.py) |
| Generate the documented function table from receipts without executing checks. | [function_table.py](../tools/eval/function_table.py) |
| Record pytest function checks in each worker; refresh the table once in the controller after all session writers finish. | [function_receipts.py](../tools/eval/function_receipts.py) |
| Use the eval libraries' command-line module names in pytest too. | [conftest.py](../tools/eval/conftest.py) |
| Measure one AOT image or republish its retained report without rerunning stages; fresh configuration comes from the tree, retained publication from its own saved label. | [measure.py](../tools/eval/measure.py) |
| Run and extract the focused L8 KVM comparison; share explicit launch options through the pytest guest config. Raw output stays in results/. | [ptview.py](../tools/eval/ptview.py) |
| L8b capability-labelled microbenchmarks and concurrent read(2) controls. | [ptview_pcid.py](../tools/eval/ptview_pcid.py) |
| Inventory final refusal diagnostics and native-sequence source forms; rank retained compiled Source without load verdicts; signatures partition definitions, and family/template/opcode rankings distinguish overlapping incidence from sole-family candidates and final marker diagnostics. | [refusals.py](../tools/eval/refusals.py) |
| Counts use original definitions and failed evidence stays unknown. | [test_measure.py](../tools/eval/test_measure.py) |
| Share private result-I/O assertions within the existing measurement node, with no separately collected test item. | [test_measure_io.py](../tools/eval/test_measure_io.py) |

### tools/eval/baselines

| Job | Module |
|---|---|
| A measurement caller, identical in every baseline arm. | [call_probe.c](../tools/eval/baselines/call_probe.c) |
| Report retained native/livepatch/ftrace call samples. | [calls.py](../tools/eval/baselines/calls.py) |
| Retain retired baseline build, replay and guest handlers with a live pointer. | [archive](../archive/tools/eval/baselines/README.md) |
| Report retained upstream sched_ext workload samples. | [sched_ext.py](../tools/eval/baselines/sched_ext.py) |
| Observe upstream sched_ext attachment and retirement from user space. | [sched_ext_switch.cpp](../tools/eval/baselines/sched_ext_switch.cpp) |
| Summarize retained baseline windows without mixing their timing scopes. | [summary.py](../tools/eval/baselines/summary.py) |
| Report retained native/livepatch/ftrace TTY samples. | [tty.py](../tools/eval/baselines/tty.py) |
| Comparison fixture: ftrace IP redirection to the unchanged configured C. | [tty_trampoline.c](../tools/eval/baselines/tty_trampoline.c) |

### tools/eval/whole_image

| Job | Module |
|---|---|
| Named loss triage from completed, comparable original-function tables. | [admission_losses.py](../tools/eval/whole_image/admission_losses.py) |
| Keep admitted typed IR as compressed runtime inputs, separate from build units. | [admitted_sources.py](../tools/eval/whole_image/admitted_sources.py) |
| Join canonical BusyBox trace names to measured whole-image closure flags. | [busybox_coverage.py](../tools/eval/whole_image/busybox_coverage.py) |
| Collect selected call-free-source ELF and receipt observations without a closure proof. | [call_free_closure.py](../tools/eval/whole_image/call_free_closure.py) |
| Compare immutable named prefixes, preserving own and complete-load stops. | [checkpoint_delta.py](../tools/eval/whole_image/checkpoint_delta.py) |
| Short canonical census headline; counts and cause examples live in CSV. | [closed_status.py](../tools/eval/whole_image/closed_status.py) |
| Inventory declared exception-entry obligations without inferring reachability. | [closure_events.py](../tools/eval/whole_image/closure_events.py) |
| Provide compile queue driver implementation; entry points `main`. | [compile_queue_driver.cpp](../tools/eval/whole_image/compile_queue_driver.cpp) |
| Provide compile queue fixture implementation; entry points `queued0`, `queued1`, `queued2`. | [compile_queue_fixture.c](../tools/eval/whole_image/compile_queue_fixture.c) |
| Retain emitted call data for historical diagnostics without load screening. | [compiled_calls.py](../tools/eval/whole_image/compiled_calls.py) |
| Publish joined compiler outcomes before load preparation, without new tools. | [compiler_checkpoint.py](../tools/eval/whole_image/compiler_checkpoint.py) |
| Compile and measure the compiler's components in KVM; the matching recipe's `libbpf` field supplies the loader archive. | [component_census.py](../tools/eval/whole_image/component_census.py) |
| Provide component load implementation; entry points `main`. | [component_load.c](../tools/eval/whole_image/component_load.c) |
| Replace rebuilt component records and prepare one whole-image transaction. | [component_replay.py](../tools/eval/whole_image/component_replay.py) |
| Use the shared source pipeline to distinguish body admission from entry refusal. | [context_admit.py](../tools/eval/whole_image/context_admit.py) |
| Report retained context artifacts and current shared-reader observations. | [context_finish.py](../tools/eval/whole_image/context_finish.py) |
| Read saved context-repair preparation outcomes without a private compiler copy. | [context_readmission.py](../tools/eval/whole_image/context_readmission.py) |
| Summarize actual host entry refusals and separately attributed KVM body loads. | [context_report.py](../tools/eval/whole_image/context_report.py) |
| Record retained context artifacts without deleting builds or replaying source copies. | [context_retire.py](../tools/eval/whole_image/context_retire.py) |
| Retain reusable compiler inputs independently of the disposable node cache. | [durable_inputs.py](../tools/eval/whole_image/durable_inputs.py) |
| Build the existing component entry tools; retain their small source closure. | [entry_tools.py](../tools/eval/whole_image/entry_tools.py) |
| Keep the census sections of STATUS on one published measurement cohort. | [epoch_status.py](../tools/eval/whole_image/epoch_status.py) |
| Publish the batch's measured analysis and small CSV before raw cleanup. | [evidence.py](../tools/eval/whole_image/evidence.py) |
| Retain C++ source-write and field-invariant metadata in normal builds. | [field_metadata.py](../tools/eval/whole_image/field_metadata.py) |
| Compare the completed epoch, without rerunning compilation or verification. | [full_comparison.py](../tools/eval/whole_image/full_comparison.py) |
| Extract completed-epoch closure, cache and link-gap tables from frozen data. | [full_detail.py](../tools/eval/whole_image/full_detail.py) |
| Select diagnostic roots with their real eBPF callee closure. | [function_selection.py](../tools/eval/whole_image/function_selection.py) |
| Freeze the maintainer's observed headline drop and subsequent checked gains. | [headline_attribution.py](../tools/eval/whole_image/headline_attribution.py) |
| Explain named link and witness gains/losses against published headline values. | [headline_changes.py](../tools/eval/whole_image/headline_changes.py) |
| Shared BPF instruction traversal and collection of emitted helper bodies and saved load observations. | [helper_closure.py](../tools/eval/whole_image/helper_closure.py) |
| Classify saved open-census stops; never assert facts or issue verifier loads. | [hint_triage.py](../tools/eval/whole_image/hint_triage.py) |
| Keep scoped hub measurements beside, and distinct from, full-run totals. | [hub_board.py](../tools/eval/whole_image/hub_board.py) |
| Scoped hub libraries, configuration adapters and retained reports; legacy watch/CLI entry archived. | [hub_checks.py](../tools/eval/whole_image/hub_checks.py), [retired entry](../archive/tools/eval/whole_image/hub_checks_entry.py) |
| Adapt scoped tool builds to existing recipes; bind an explicit legacy archive getter only within the independent runner's build context, restoring it on exit. No source capture is run by the configuration controls. | [hub_sources.py](../tools/eval/whole_image/hub_sources.py) |
| Prepare a verifier-first image transaction in bounded component batches. | [image_tiers.py](../tools/eval/whole_image/image_tiers.py) |
| Compare workloads in separate native, AOT or entry-linked KVM boots. | [image_workloads.py](../tools/eval/whole_image/image_workloads.py) |
| Join reported stock/L1 measurements without reusing image-local bindings. | [kernel_comparison.py](../tools/eval/whole_image/kernel_comparison.py) |
| Keep the maintainer's link headline independent of application trial counts. | [link_headline.py](../tools/eval/whole_image/link_headline.py) |
| Declare source writes after linking, scoped to the actual loaded object. | [linked_authority.py](../tools/eval/whole_image/linked_authority.py) |
| Read saved KVM verdicts and a read-only canonical LLVM module census. | [module_readiness.py](../tools/eval/whole_image/module_readiness.py) |
| Cause-first feedback for original callers of compiler-marked kfunc imports. | [native_callers.py](../tools/eval/whole_image/native_callers.py) |
| Account for actual compiler-marked native kfunc edges, per caller. | [native_dependencies.py](../tools/eval/whole_image/native_dependencies.py) |
| Audit emitted call closures using exact P9 objects and actual kernel receipts. | [object_closure.py](../tools/eval/whole_image/object_closure.py) |
| Reparse only published open-image batches; do not run a compiler or guest. | [open_image_frontier.py](../tools/eval/whole_image/open_image_frontier.py) |
| Share retained census receipt and completion-report helpers; the old unregistered supervisor entry is in [archive](../archive/tools/eval/whole_image/README.md). | [open_image_watch.py](../tools/eval/whole_image/open_image_watch.py) |
| Commit explicit evidence paths and owned table rows without foreign hunks. | [owned_rows.py](../tools/eval/whole_image/owned_rows.py) |
| Refresh named deltas and emitted closure using existing P9 artifacts only. | [prefix_refresh.py](../tools/eval/whole_image/prefix_refresh.py) |
| Derive cause-first clusters and matched closure movement from frozen snapshots. | [prefix_report.py](../tools/eval/whole_image/prefix_report.py) |
| One durable WK publication phase across all background publishers; upstream integration preserves tracked draft layers and incoming-path untracked additions through Git's normal merge. | [publication.py](../tools/eval/whole_image/publication.py) |
| Publish an explicit verified WK selection through the shared Git workflow. | [publish_step.py](../tools/eval/whole_image/publish_step.py) |
| Reuse source-graph closures across mutually recursive functions. | [reachability.py](../tools/eval/whole_image/reachability.py) |
| Report saved closure claims and LLVM metadata disagreements without an admission verdict. | [read_call_free_closure.py](../tools/eval/whole_image/read_call_free_closure.py) |
| Report captured helper-body and load observations without a closure verdict. | [read_helper_closure.py](../tools/eval/whole_image/read_helper_closure.py) |
| Keep the retired snapshot-cleanup CLI compatible without queue exports, source copies or deletion of raw/build products. | [rebuild_snapshot.py](../tools/eval/whole_image/rebuild_snapshot.py); historical compiler-command replay is retired under [archive/tools/rebuild_compiler.py](../archive/tools/rebuild_compiler.py). |
| Qualify rung-unit identity across a tracked verifier edit through shared Native builds and the production extractor/cache recipes. | [incremental_source.py](../archive/experiments/pipeline/incremental_source.py), [incremental-config.json](../archive/experiments/pipeline/incremental-config.json). |
| Cross retained compiler snapshots with the historical and current recipes; keep controller temporary paths in child environments, with explicit propagation to supervisor, recipe and census commands. | [regression_matrix.py](../tools/eval/whole_image/regression_matrix.py) |
| Retain actual typed inputs for regressions before generated-unit retirement. | [regression_sources.py](../tools/eval/whole_image/regression_sources.py) |
| Reports only: join M2 idiom candidates and derive current-batch closures. | [report.py](../tools/eval/whole_image/report.py) |
| Historical frozen-census recovery handler; retired source preserved. | [resume_open_image.py](../archive/tools/eval/whole_image/resume_open_image.py) |
| Keep generated compressed phase inputs ahead of legacy source pruning. | [retain_link_inputs.py](../tools/eval/whole_image/retain_link_inputs.py) |
| Retain consumed comparison/cache inputs after published raw retirement. | [retention.py](../tools/eval/whole_image/retention.py) |
| Shared whole-image compiler-stage and retained-result library APIs; the unregistered parser/watch entry is preserved in [archive](../archive/tools/eval/whole_image/README.md). | [run.py](../tools/eval/whole_image/run.py) |
| Attribute recorded running-image tiers; never decide whether code may load. | [running_coverage.py](../tools/eval/whole_image/running_coverage.py) |
| Attribute verifier-used options to named functions in each loaded program. | [runtime_scopes.py](../tools/eval/whole_image/runtime_scopes.py) |
| Join the complete current scheduler verdict cut to checked historical link names. | [scheduler_current_gap.py](../tools/eval/whole_image/scheduler_current_gap.py) |
| Reporting categories for original scheduler functions, not verifier causes. | [scheduler_kinds.py](../tools/eval/whole_image/scheduler_kinds.py) |
| Find changed load inputs from real ELF imports, retaining source closure. | [scope_affected.py](../tools/eval/whole_image/scope_affected.py) |
| Report available compiler-owned argument profiles, unmatched identities, unobserved source rows and actual tier projection differences. | [scope_argument_records.py](../tools/eval/whole_image/scope_argument_records.py) |
| Read and summarize saved argument-contract observations; historical compiler scan archived. | [scope_arguments.py](../tools/eval/whole_image/scope_arguments.py), [retired builder](../archive/tools/eval/whole_image/scope_arguments.py) |
| Read emitted-body scope facts over complete, saved compiled populations. | [scope_body_records.py](../tools/eval/whole_image/scope_body_records.py) |
| Compare emitted BTF graphs, retaining every type, name and annotation. | [scope_btf_compare.py](../tools/eval/whole_image/scope_btf_compare.py) |
| Read actual BTF function interfaces for compiler/import diagnostics. | [scope_btf_interfaces.py](../tools/eval/whole_image/scope_btf_interfaces.py) |
| Historical register-call ABI compiler replay; retired builder preserved. | [scope_callx_replay.py](../archive/tools/eval/whole_image/scope_callx_replay.py) |
| Report the complete indirect-call class and retained compiler controls. | [scope_callx_report.py](../tools/eval/whole_image/scope_callx_report.py) |
| Historical selected-class compiler comparison; retired builder preserved, outside the current command registry. | [scope_class_compile.py](../archive/tools/eval/whole_image/scope_class_compile.py) |
| Historical two-compiler class loader; retired builder preserved, outside the current command registry. | [scope_class_load.py](../archive/tools/eval/whole_image/scope_class_load.py) |
| Read saved ELF sections for retained object/BTF/trusted-tier comparisons; historical compiler-variant builder archived. | [scope_codegen.py](../tools/eval/whole_image/scope_codegen.py), [retired builder](../archive/tools/eval/whole_image/scope_codegen.py) |
| Rank a completed compiler checkpoint separately from pending admission. | [scope_compile_failures.py](../tools/eval/whole_image/scope_compile_failures.py) |
| Count scope compiler deltas over the complete baseline, not selected pairs. | [scope_compiler_report.py](../tools/eval/whole_image/scope_compiler_report.py) |
| Historical C/E preparation and source-contract comparison; retired builder preserved. | [scope_composition.py](../archive/tools/eval/whole_image/scope_composition.py) |
| Measure positive CPU/context scope observations over all compiled functions. | [scope_context_inventory.py](../tools/eval/whole_image/scope_context_inventory.py) |
| Historical prepared-function extraction; retired builder preserved. | [scope_extract_variants.py](../archive/tools/eval/whole_image/scope_extract_variants.py) |
| Rank saved whole-image first failures; never infer an option's gain. | [scope_failures.py](../tools/eval/whole_image/scope_failures.py) |
| Provide scope field bindings implementation; entry points `main`. | [scope_field_bindings.c](../tools/eval/whole_image/scope_field_bindings.c) |
| Stage shared or smaller field tables with identical bound permissions. | [scope_fields.py](../tools/eval/whole_image/scope_fields.py) |
| Read saved C-interface fixture outcomes; historical builder/guest launcher archived. | [scope_fixture.py](../tools/eval/whole_image/scope_fixture.py), [retired builder](../archive/tools/eval/whole_image/scope_fixture.py) |
| Publish retained finite scope-load batches; historical worker supervisor archived. | [scope_follow.py](../tools/eval/whole_image/scope_follow.py), [retired supervisor](../archive/tools/eval/whole_image/scope_follow.py) |
| Historical header-consumer rebuild from retained commands; retired builder preserved. | [scope_header_rebuild.py](../archive/tools/eval/whole_image/scope_header_rebuild.py) |
| Build and compare single-register C record calls in real KVM guests. | [scope_integer_record.py](../tools/eval/whole_image/scope_integer_record.py) |
| Extract compiler, tier and KVM results for the C record result class. | [scope_integer_record_report.py](../tools/eval/whole_image/scope_integer_record_report.py) |
| Read finished scope intervals without changing workers, verdicts or tiers. | [scope_interval.py](../tools/eval/whole_image/scope_interval.py) |
| Load scope variants with the existing census loader in a shared KVM guest. | [scope_load.py](../tools/eval/whole_image/scope_load.py) |
| Report cold-loader transport observations, writer return codes, missing rows and actual byte differences; the synthetic writer loads no eBPF program. | [scope_log_storage.py](../tools/eval/whole_image/scope_log_storage.py) |
| Read native registration and compiler-class observations; share partial-cohort formatting with the record-result report. | [scope_native_report.py](../tools/eval/whole_image/scope_native_report.py) |
| Compare complete per-function compiler output; infer no verifier gain. | [scope_object_report.py](../tools/eval/whole_image/scope_object_report.py) |
| Rank available A-D observations; unavailable outcomes remain unranked. | [scope_rank.py](../tools/eval/whole_image/scope_rank.py) |
| Verify finished scope load objects while their preparation continues. | [scope_ready.py](../tools/eval/whole_image/scope_ready.py) |
| Read compiler scope metadata without assigning admission or final tiers. | [scope_records.py](../tools/eval/whole_image/scope_records.py) |
| Join scope candidates and frozen names without inventing final tiers. | [scope_report.py](../tools/eval/whole_image/scope_report.py) |
| Historical native-result normalization/codegen comparison; retired builder preserved. | [scope_result_width.py](../archive/tools/eval/whole_image/scope_result_width.py) |
| Reuse compiler observations only across load retries of unchanged units. | [scope_results.py](../tools/eval/whole_image/scope_results.py) |
| Recover complete records from an interrupted finite scope loader session. | [scope_saved.py](../tools/eval/whole_image/scope_saved.py) |
| Snapshot finished, separate scope cohorts without assigning whole-image gains. | [scope_snapshot.py](../tools/eval/whole_image/scope_snapshot.py) |
| Inspect A/B before preparation, retaining previously uncompiled originals. | [scope_source_arguments.py](../tools/eval/whole_image/scope_source_arguments.py) |
| Compare source-authority collectors on a class of saved terminal units. | [scope_terminal_authority.py](../tools/eval/whole_image/scope_terminal_authority.py) |
| Place regenerable compilation work beside an explicitly relocated cache. | [scratch.py](../tools/eval/whole_image/scratch.py) |
| WK's regenerable node-disk storage; compressed evidence stays durable. | [scratch_space.py](../tools/eval/whole_image/scratch_space.py) |
| Sequential full-image single-pass replay after the first cache bootstrap. | [single_pass_benchmark.py](../tools/eval/whole_image/single_pass_benchmark.py) |
| Rank original-IR dependencies without changing open-boundary verdicts. | [source_dependency_frontier.py](../tools/eval/whole_image/source_dependency_frontier.py) |
| Attribute stock global-function checks separately from the whole load. | [subprograms.py](../tools/eval/whole_image/subprograms.py) |
| Supplement source write declarations with checked terminal-source footprints. | [terminal_authority.py](../tools/eval/whole_image/terminal_authority.py) |
| Observed batch hazards: closure propagation, diagnostic attribution, extraction. | [test_batch.py](../tools/eval/whole_image/test_batch.py) |
| Preserve selected current-image and historical canonical compiler inputs, including the explicit component-loader library recipe. | [test_cache.py](../tools/eval/whole_image/test_cache.py) |
| Execute real compiler outputs made through the cancellable compilation queue. | [test_compile_queue_guest.py](../tools/eval/whole_image/test_compile_queue_guest.py) |
| Component failures, private copies and tier attribution use real products. | [test_component_census.py](../tools/eval/whole_image/test_component_census.py) |
| Real local-Git controls for the observed concurrent shared-row trap. | [test_owned_rows.py](../tools/eval/whole_image/test_owned_rows.py) |
| Project saved census outcomes by explicitly recorded verifier options A-F; read retained census diagnostic notes per entry and combination without turning missing success traces or source-invariant metadata into observed reliance. | [tiers.py](../tools/eval/whole_image/tiers.py) |
| Publish saved M10 control durations, application-gap distributions and delayed program-ID/vmalloc reclamation observations without another guest. | [scoped.py](../tools/eval/composition/scoped.py) `--report-only` |
| Compare retained final image sizes and guest boot accounting; keep missing post-boot meminfo separate from Linux's early Memory line and host QEMU usage. | [live_memory.py](../experiments/measure/live_memory.py) `--boot-records` |
| Prepare trusted bytecode and compare optional LLVM frame metadata. | [trusted.py](../tools/eval/whole_image/trusted.py) |
| Scope offline verdict receipts to authority rows named by the loaded ELF. | [verdict_protocol.py](../tools/eval/whole_image/verdict_protocol.py) |
| Classify retained verifier diagnostics and trace producers in parallel; join observed field-load bases to BTF field types and retain unresolved groups, without changing load policy. | [verifier_diagnostics.py](../tools/eval/whole_image/verifier_diagnostics.py) |
| Stream the independent-body census to real KVM and RT, retaining named artifacts. | [whole_open.py](../tools/eval/whole_image/whole_open.py) |
| Bound unfinished work and retire intermediates even on input loss. | [work_pool.py](../tools/eval/whole_image/work_pool.py) |

### tools/kvm_guest

| Job | Module |
|---|---|
| Bound a Linux test guest independently of its Python controller; pass export transport explicitly across launcher links and share guest-config writing, node/file/directory lookup and typed case options. | [__init__.py](../tools/kvm_guest/__init__.py) |
| Launch a bounded guest: python3 -m tools.kvm_guest. | [__main__.py](../tools/kvm_guest/__main__.py) |
| Share untimed JIT instruction-pointer observations over QEMU RSP; discover register numbers from target XML and observe current_task through GS for application attribution. | [observation.py](../tools/kvm_guest/observation.py) |
| Sample guest vCPU instruction pointers through QMP; optionally pause each round to resolve one ordinary kernel caller from the same image's ORC table and associate current task PID/TGID/comm/cgroup through image BTF and GS. The RSP observer and sampler share the task-memory decoder. Preserve unsupported/interrupted frames, unreadable contexts and observation time explicitly; task association is not causal interrupt or deferred-work attribution. The attribution driver and standalone symbolizer share `symbol_counts`, using the caller's existing loaded map. | [rip_sampler.py](../tools/kvm_guest/rip_sampler.py); [observation.py](../tools/kvm_guest/observation.py) |
| Stage the one shared userspace syscall, key-value and exec helpers through incremental parallel make; paired measurements and mapped-page profiles can consume them without an implicit build. Guest commands, helper C bodies and optimization/link flags stay the same. | [syscalls.py](../tools/eval/workloads/syscalls.py), [perf.mk](../experiments/perf/attribution/perf.mk), [body.c](../experiments/perf/attribution/body.c) |
| Profile fork and the original file-stat workload for longer diagnostic windows, record raw per-vCPU/caller samples and host contention, and vary touched anonymous pages in a separate fork diagnostic. These controls rebuild no kernel or Source unit and do not change official paired benchmark settings. | [run.py](../tools/eval/workloads/attribution.py), [syscall-bench.c](../experiments/perf/attribution/syscall-bench.c) |
| Compare retained symbol histograms and optional resolved caller pairs, or report one captured image with its original sampler and contention diagnostics. Preserve unresolved coverage and distinct all-vCPU/busy denominators; sample shares are not per-call costs, and unmatched histograms do not imply code absent from the other image. | [compare.py](../tools/eval/workloads/compare.py) |
| Compare a 1 kHz cyclictest control loop under PostgreSQL and stress-ng, run the standard ROS 2 controller manager with its simulated-hardware plugin in pilots or alternating loaded pairs, report command statuses separately from returned joint positions and replay the same pair reducer on retained captures, and run PostgreSQL's standard parallel integrity tool in a separate diagnostic; retain guest steal counters, host load, vCPU scheduling delays and visible co-running jobs with each window. Keep paired timing and sampled attribution separate. | [run.py](../tools/eval/workloads/realtime.py) also runs concurrent nginx/PostgreSQL or nginx/CockroachDB under default, globally replaced and per-cgroup scheduler bodies in one boot; scheduler-scopes-report reduces every retained phase without a guest. It reuses the shared application builder, ELF closure mapper, database launch, guest runner and QMP observer; its optional `report --report-plot` renders retained arm maxima, pair gaps and host observations without a guest; the tools-only pilot omits unused loopback setup. [ros2_statistics.py](../tools/eval/workloads/ros2_statistics.py), enabled by `--ros2-statistics`, records the installed controller statistics and introspection topics with their actual schemas and QoS; discovery, samples and missing topics stay raw observations. [config.json](../experiments/perf/realtime/config.json) records the baseline inputs. Its --scheduler-config selects another existing three-phase service comparison, including WAKEUP_PREEMPTION, through the same workload and report path. |
| Attribute native/compiled frame traffic and allocator-introduced objects on source-origin-selected read definitions; reuse retained MIR for parallel symbolic-address def/use and physical allocation diagnostics. Inspect matched image calls and jumps outside symbol extents; retain source/lowered LLVM call and return lines separately from execution, inlining evidence or timing. | [stackuse.py](../tools/eval/specialization/stackuse.py) |
| Hold an immutable result archive while QEMU exports its physical pages. | [export.c](../tools/kvm_guest/export.c) |
| QEMU physical-memory result export; no guest disk or network driver. | [memory.py](../tools/kvm_guest/memory.py) |

- `tools/toolchain/`: the shared CMake/Ninja host-tool targets and `path(name)` locator; repeated `--target NAME` builds a selected group under one configuration lock and publishes each shared artifact. Backend source selection uses `--bpf-source` (default `auto`), then the existing CMake `LLVM_BPF_SOURCE` input. `--jobs` and the Python APIs' `jobs` select the existing child CMake parallel setting, retaining inherited/default behavior when omitted. Every configure command explicitly selects the current C/C++ launcher, including an empty value when ccache is unavailable, so mutable configurations clear a stale cached launcher. `download.cmake` retains failed transport output and installs successful downloads atomically; tool installation likewise retains failed copies. Field-authority object publication uses one incremental copy recipe for both outputs. The modified BPF target remains in `tools/componentizer/whole_kernel/llvm_bpf/`. The unused historical migration diagnostic is retained in [archive/tools/toolchain](../archive/tools/toolchain/README.md), with a pointer in the live package.

The enum header/source-graph control lives in [verifier/test_btf_c_enums.py](../verifier/test_btf_c_enums.py).
Its standalone [enum_types.cpp](../verifier/enum_types.cpp) calls the existing
full source-type comparator, disconnected from product compilation. Actual
production import outcomes are recorded separately; equal-name imports do
not establish full type rejection. The prior expectation and fixture remain
in [the archive](../archive/tests/enum-import/README.md).

Standalone loader obligation reporting lives in
[loader.py](../verifier/tools/componentizer/effects/loader.py), the package and
binding-state mode of the existing
[obligations.py](../verifier/tools/componentizer/effects/obligations.py).
It reads producer entry maps, dependency/type/effect contracts and current
rules/providers/decisions/journals, reporting ten independent obligations;
no pipeline calls it. Small-package host controls live in
[test_loader.py](../verifier/tools/componentizer/effects/test_loader.py).
The same command's retained-evidence mode uses
[receipts.py](../verifier/tools/componentizer/effects/receipts.py) to select
committed transaction/verdict rows by explicit package and cohort, retain
protocol subpremises, and batch reports; it performs no image operations.
Standalone site evidence for item19 lives in
[sites.py](../verifier/tools/componentizer/effects/sites.py). It reuses
combine_load_files and the unchanged normal-load syscall logger to replay
retained packages at level15, preserving per-note attribution limits.
Its explicit replay `--prepare-only` mode retains the same inputs and planned
normal-load command without a guest; review reports missing normal captures
as open. It makes no new admission decision from a host ELF inspection.
The manual high-frequency operation reader is
[switch_records.py](../verifier/tools/componentizer/effects/switch_records.py).
It joins task/file entry/return records, scoped policy transitions and
generation-specific work completions, preserving loss/unknown observations.
Its per-CPU export mode reuses the shared native_trace parallel decoder and
gzip framing, merges probes by integer time and retains explicit controller
windows; compressed per-CPU loss snapshots remain independent evidence.
The manual [callback_release.py](../verifier/tools/componentizer/effects/callback_release.py)
surveys function-address relocations and supported same-block stores/call
arguments in retained component ELF archives, reusing the ELF, BTF line and
BPF readers. It preserves unresolved materializations and missing IR; it
neither establishes complete escape coverage nor changes code retirement.
The standalone loader report joins stored-address sites to actual containing
program bindings and observed holder FDs, writing per-site coverage separately
from full physical-retirement premises. The experiment controller's optional
version holder forks before its first detach and preserves the loaded
program references until guest shutdown; it does not retain an attached
rule/link and does not change image-link or the kernel release path.
[high_frequency.py](../tools/eval/composition/high_frequency.py) uses the frozen fixed-prototype `bpf_trace_vprintk` formatter for the same task/PID/TGID/pipe records, enabling its existing trace event;
prepares the two filemap source versions through the existing source producer;
its `run` action reuses the shared service runner with selected/peer nginx,
PostgreSQL, streamed trace/probe records and the handed-off guest controller.
That controller reuses the existing kernel-rule library and retained program
IDs. Neither the experiment reader nor controller is a pipeline step.
The case5 [view.py](../tools/eval/views.py) prepares a
definition-name publication request from the existing service-path census
table and joins candidate reproducers to compiled image definitions through
the common paginated reader. Its optional guest arms reuse the shared service
runner, mount/UTS/IPC container setup, retained selftest binary and byte checks.
Its explicit `--build-reproducers` action uses the upstream overlayfs selftest
Makefile to compile two userland programs in one canonical output set. The
`memory-splice` group compiles the tracked cow, gup_longterm and splice_read
userspace sources concurrently, keeping optional-library configuration outside
the kernel tree. Compiler and ELF receipts remain separate from guest results;
guest arms stage the binaries with their dynamic dependencies. A supplied data
disk and prepared view package can be reused after restoration. Census-view
arms use `--prepare-view` to reuse the shared retained-map adapter and request
verified tiers for the exact census-selected names, and the existing loader's
`--load-verified-tiers` option through the shared
application runner. No kernel image is built. Requested definitions, actual bound entries
and runtime verified-tier enforcement remain distinct.
Its `--upstream-index` action retains upstream patches and joins changed function
contexts to the actual 1622 publication, without compiling or running a guest.
It is invoked manually and is outside the product pipeline.
The case2 will [source.py](../tools/eval/composition/source.py)
splices its profiled kernel_init_pages proposal into one flat component input
and calls the shared source producer, binder and packager. It builds no image
and makes no admission or publication decision. The shared application runner's
`profile-summarize` action symbolizes retained samples without another guest.
Its [site_load.py](../verifier/tools/componentizer/effects/site_load.py)
adapter observes copied syscall buffers while delegating to the unchanged
census logger. An explicit `mount_bpffs` report input adds only the minimal
guest bpffs mount needed by ordinary libbpf pinned maps, retaining its result
without changing program bytes, load flags or verifier inputs.
The adapter can also read map IDs from the already duplicated syscall FDs;
for its named Redis state map it records whether the zero-key value is still
zero before loading, without writing it or making an admission decision.
[bytecode.py](../verifier/tools/componentizer/effects/bytecode.py)
reads existing ELF/BTF, computes CFG stack-byte initialization, and records
typed writes/guards for standalone site comparison. Neither is a build stage.
The existing obligations.py --config route also accepts site_review to call
this comparison; sites.py inspect is a read-only retained-ELF diagnostic.
The same module's self_census reader exercises original-site inheritance on
each existing census entry's unchanged ELF/BTF, preserving ordinary controls
and incomplete verbose records as distinct evidence.
Its fix_note_deltas reader joins retained old/new reports to actual Git diff
lines, requiring unique source-statement correspondence for projected debug
coordinates and retaining missing/incomplete pair records.
Reached-source records distinguish the static normalized listing from the
prefix actually visited. Refusal/truncated prefixes can contribute bounded
note observations when both fixed-line correspondences are available.
The same reader recovers retained kernel logs and partial worker receipts
from the existing serial archive framing, and lists causes for each earlier
rejected/open legitimate comparison.
Its source anchors can also match a unique direct constant assignment by
BTF parameter name, complete field chain and literal value, within the
patch's named function, with a visited store on each required side. Other
hunks and ambiguous expressions retain their separate open status.
Retained reverse-projection receipts also join complete patch contexts to
the producer Git revision, in memory, to report visited changed/context
lines even when a second normalized body is missing. Source-zero option
notes retain an explicit alignment gap. Transported guest completion files
are compared with their serial archive members; each ordinary load is
listed as completed, started-uncompleted or unstarted, separately from its
direct log15 verdict.
Later retained replays replace only explicitly incomplete direct records,
joined by stable variant/source-object/function identity across guest-local
basenames and entry numbers. Earlier observations stay in each result.
All Git source reads disable lazy fetching; unavailable local objects stay
explicit evidence gaps rather than starting an implicit network request.
[trace.py](../verifier/tools/componentizer/effects/trace.py) reads the frozen
kernel's numeric normalized listing and source observations, keeping its
expanded instruction indices separate from submitted ABI-marker indices.
[boundary.py](../verifier/tools/componentizer/effects/boundary.py) applies
source-derived return-view premises and annotated protocol events as data;
it reports necessary ordering witnesses and keeps success/pairing separate.

Standalone effects cache selection lives in
[contract.py](../verifier/tools/componentizer/effects/contract.py), forwarded
as `--cache-root`/`cache_root` through its comparison, scalar, history/replay
and standalone runtime batch callers. The existing
[effect control program](../verifier/tools/componentizer/effects/test_contracts.py)
has a configuration-only mode, invoked by the local `verifier/Makefile` target;
it intercepts tools and grants no effect or kernel proof. Product targets do
not depend on it.

Scope result CSV writers in `scope_report`, `scope_records`, `scope_body_records`
and `scope_interval` delegate to the existing `scope_failures.write`. Their
existing empty-table and post-write size/error behavior remains in the caller;
field order, quoting and newline encoding have one implementation.

Saved JSON readers share `hub_checks.read` for binary JSON decoding and
`scope_interval.read` for text decoding. `hint_triage`, `scope_report` and
`scope_rank` delegate rather than repeat decompression/parsing; the pending
exception adapter and the distinct UTF-16/text behavior remain unchanged.

| Assemble an extra ext4 guest data device from installed package files, prebuilt Wine/perf packages, tracked Linux userland sources and pinned LLVM/npm CLI workload sources; compile workloads only inside the unchanged guest. | [data_disk.py](../tools/kvm_guest/data_disk.py); the boot image and its Native base are reused; `--agent-workloads` extends the same data device; `--linux-tools` includes only the additional tracked userland subtree without LLVM/npm downloads. |

| Measure installed-toolchain guest compilation on an extra read-only data disk and writable overlay: retained libbpf controls, Linux tools/lib/api, LLVMCore, and npm CLI tests. Alternating image pairs share host/memory observation; the application case runner can select the same workload beside services. | [compilation.py](../tools/eval/workloads/compilation.py) reuses realtime.execute; its optional extra QEMU device arguments leave existing callers unchanged; scope-plan reuses the same guest builds with separate roots/outputs for concurrent original and per-cgroup phases in one boot. |

The case1 Wine arm reuses the same installed-userland data disk and guest/contention recorder. Its [wine.py](../experiments/case1-per-process-config/wine.py) imports and queries 1,024 registry values under Wine64, with a separate low-address observation and the existing process/cgroup bindings. The case1 runner `debug-component` replays only the saved shmem and list-debug reporter units, joins those two units and uses the shared source producer and image binder for the two existing boot images.

Completed component composition/package/transform scratch can be retained in zstd format by `prepare.py --compress-intermediates`, using the common output module and system libzstd in parallel. Final load IR, per-unit inputs, bound packages and logs remain directly readable; each compression records file sizes and volume free bytes.

The candidate-path identity control selects the image release per file through the normal source producer, then uses `compile_components(compose_only=True)` to run the same compiled-unit source-type comparisons for every selected component. Successful composed IR is retained as zstd before downstream BPF packaging; the control records producer diagnostics and before/after disk usage.

For large prepared versions, `application_cases.py --preload-switch` reuses the retained image-link to load the package into an initially empty cgroup before service warmups. The same controller activates and restores the selected task binding during the original client windows by moving the serving/compiler processes with the common request mover; cold loading and live binding activation remain separate observations.

Its startup scope mode uses the selected application cgroup, moves the
experiment controller into its separate cgroup before spawning work, and
keeps a build version published until compilation and service windows finish.
Its optional serial diagnostic follows build/client exit records without
creating their lifecycle marker files, retaining partial output on a stall.
The workload's existing scope helpers place servers and the build child;
the clients and experiment controller retain the base view.

The cross-component policy [source adapter](../experiments/usecases/cross-component-policies-20261124/prepare.py)
uses tracked source manifests, the shared patch projector and source producer
to lower W2/W3 component inputs in parallel. It retains per-unit failures,
and records projected sources without an available frozen recipe separately;
its project-only action retains source changes without repeating unchanged lowering;
its repeatable --unit selection lowers only the changed translation units;
prepares no layout installation and performs no binding, load or guest run.
The existing [policy packager](../experiments/usecases/cross-component-policies-20261124/w2-package.py)
selects retained W2 or W3b source units,then reuses the canonical-source producer,
frozen-image binder and runtime image preparer. It prepares selected-entry
packages only;it performs no admission,layout installation,load or guest run.

The retained site transport in `paper-host-analyses-20261122/report.py` copies existing plans, origins, full load logs, submitted buffers/BTF and original object data into a relative Git delivery; the standalone checker keeps ownership of interpretation. `runtime/measure/host_contention.py --guest-jit-details` reads actual program info/JIT arrays and BTF through existing BPF info syscalls. The shared optional `JitObservation.on_hit` callback supports the case1 experiment's untimed transient list corruption and explicit debugger repair; ordinary observations and product loading keep their existing behavior. `tools/aot/prepare.py --requests` exposes its existing data-only loader-map/function selection through the CLI.

The realtime runner's `--compare-loop-scopes` reuses `collect_ros2` for one serial cohort alternating the common-workload cgroup and ROS2-only scopes, with per-image retained map-create holders. It exports controller execution and inter-completion distributions, receipts, positions and host scheduling per arm. Restarted invocations reuse existing metrics and retain incomplete attempts identified by the pre-launch inputs record; only unattempted arms launch. `host_contention.loader_progress_script` shares the existing changed loader CPU/state observation with the network runner; it stops before realtime startup. The host analysis reader's `post2400-results` exports retained ROS2 failure classes, list-debug costs/faults, installed-toolchain controls and guest-IP sampling limits; it starts no guest or build.

The same reader's `component-pair-results` accepts `workload: compilation-services` cohorts from `application_cases.switch_pairs`, retaining every pair and per-arm context, actual publication receipts, build/ELF and byte/integrity outcomes. Driver-upgrade cohorts keep their existing transport; compilation cohorts explicitly leave switch-pause observations absent.

The component preparer's `--compress-closed-tree` selects every regular file in a named completed launch payload for the existing alias-aware `compress_retained` codec and byte/volume report. It preserves binary inputs as well as text records; explicit codec, level and minimum-byte options also support `xz -1` for completed producer intermediates. The shared retention helper restores xz bytes and preserves hard-link aliases. Current guests and runtime packages are left outside that selected directory.

`driver-upgrade/network.py --within-boot-switches` reuses its continuous HTTP/Redis clients, adding continuous GET readers, actual vCPU pinning and segment boundary host snapshots. The existing high-frequency controller's `--entry-segments` reopens a loaded entry graph's programs/maps, restores the bootstrap entry link and alternates two constant global policies through the frozen library; the component loads once. Its `--update-stream` mode consumes the ordered retained manifests written by update-stream-20261124/packages.py, stages versions in empty cgroups, retains actual loaded programs, then selects cumulative entry sets in one global rule with one final rollback. Segment CSVs retain missing observations, issue-time assignment and late completions, with every adjacent ratio. Its optional ext4 mix reuses application/compilation setup for PostgreSQL and repeated libbpf builds in one guest output, with per-task ELF receipts. `compilation.guest_build(force=True)` applies only to that repeated guest application workload; normal controls retain their previous commands. `prepare.py --diagnose-register-abi --abi-package` extracts actual retained loaded IR and Native post-LTO evidence through the existing diagnostic, without another Source transformation or image build.

The same `native-source-names` reader's `--read-pointer-abi` reports exact incoming pointer-field observations from retained Native callers through the existing `PointerSourceDescriptions` source-field analysis, including private formal forwarding whose leaves are exact field loads, across requested functions on available CPUs. It changes no IR or admission decision. The ordinary source-identity reader keeps its existing fields and behavior.

The existing `native-source-names --source-native-pointer-fields` consumes the read-only Native caller inventory: when every Native caller loads the same typed pointer field, it projects expressible Source definitions and all their direct calls together, preserves the logical prototype in source.value-abi, and records other body shapes without a loader refusal. This repairs Source entry ABI compatibility; it changes no Native image, verifier, JIT or call-path check.

The Native pointer-field projection reuses exact field observations through private forwarded formals and reaches a fixed point over Source definitions/direct callers, so the result does not depend on inventory order. `source_proposal.prepare(native_pointer_fields=...)` applies it to the shared TU path; `prepare.py --native-pointer-fields` forwards that existing stage for the widened upstream pool. Closed `.log` retention can select `--record-suffix .log`, leaving producer JSON inputs in place. Captured frontend restoration prefers captured-source.bc.zst over a processed source.bc.

The continuous component segments reuse the existing --capture-loader helper before publication, at the bootstrap live checkpoint and after rollback, outside the timed segments. Their Pg parser distinguishes numeric PID/thread transaction logs from status files and retains missing log populations as unavailable; the log prefix is selected before database path relocation.

The segment controller's optional callback witness keeps ten files created while the upstream policy is selected and performs buffered writes/fdatasync only after the original loader has exited. The network runner keeps this untimed phase outside the eleven timed segments; file I/O alone does not count a callback. The separate program FD holder keeps escaped-address graphs alive through guest shutdown; with --stored-site-inventory it keeps only the programs whose plan object carries a stored-address site (381 of 842 on the ext4 plan), joined by object basename because 31 program names repeat. Held-version network runs also record guest meminfo before load, before/after every policy update, at segment ends and after loader exit; this is userspace observation and changes no workload setting. The same segment-window implementation supports `--image-only-segments`: package bytes and common prerequisites are staged as before,while no experimental graph/policy is loaded or published; all-image adjacent windows retain null upstream ratios.

`tools.aot.prepare --files --census` relabels an existing runtime plan from normal-load diagnostics for the explicit verified-tier experiment. It preserves runtime bytes/metadata/binding columns and reports unresolved census rows separately; the stock verifier supplies the actual proof during the requested load.

The standalone upstream effects history module, verifier/tools/componentizer/effects/history.py --inventory, also inventories retained upstream commit patches and their changed function spans using the existing component producer scanner. Pinned release source is parsed in memory in parallel, with selected feature lines and source errors retained; no private kernel tree, compiler, admission or execution is involved.

The item22 experiment's tools/eval/baselines/stock.py reads the Ubuntu mainline archive and the headers package in memory, saving only configuration text and differences. It locates the prebuilt image/modules without retaining another kernel build; --stage-modules extracts only overlay and its recorded dependency closure from that package. Guest workloads continue to use the existing application and KVM runners. The application and compilation runners accept --single-image for repeated stock-slot arms; the application checkpoint emits absolute arm values and no paired ratio. Prebuilt compilation modules load before the original data-disk setup and timed workload.

The callback-release will-20261124/preflight.py experiment prepares a Native boot inventory/trace qualification through the existing Python runtime mapper, loader-capture reader, BTF member reader and generic KVM runner; its --unit-requests action lists retained provider read dependencies and explicit pair instrumentation for selective archived-unit restoration in parallel. It publishes no component and builds no image.

Its --fd-holder-plan maps the frozen table-only map_create object through existing image.prepare metadata handling. fd_holder_control.py calls the existing segment controller's retain_version, then observes actual program/FD liveness after the original loader and child exit; no new retention implementation, component code or replacement is introduced.

The existing component-composition/prepare.py --restore-runtime-parts accepts the earlier transport.csv/files.json.gz directory as well as ordered tar parts. Its optional package-subdirectory selection also restores nested single-component archives; missing producer entry metadata remains absent rather than inventing entries. It preserves source compression bytes, restores data-only maps and joins legacy producer-object metadata to the retained image.tsv load objects; absent Source IR/constant-pool intermediates remain explicit in the report.

The standalone callback_release.py also reads an existing runtime package via --package, using its actual image.tsv load objects and operations.tsv fields through the same ELF/BTF address survey as retained tar parts. It loads no program, runs no producer and asserts no complete IR escape coverage.

Its --retirement-run action reuses receipts.py, the segment controller's object/program binding join, the existing escaped-address obligation and the stock trace-line parser to report current kernel program-owner coverage and paired post-loader work. Current typed program/PID inventory is a held-reference witness independent of a startup FD number; missing constructor joins, full escape coverage and physical reclamation stay explicit. The existing host_contention loader capture also reads process status/fdinfo for program-owner PIDs when cgroupfs is absent. Its tracefs definition writer appends through a raw file descriptor for both release and callback probes. The retained component-application report optionally joins same-boot JIT function inventories to observed program/JIT free addresses using the shared stock trace parser. Stock workqueue queue/start/end pairing lives in runtime/measure/native_trace.py and is shared by this standalone report and the retained component-application report, including explicit unmatched events and write-time correlations. Optional callback queue/return probes retain inode and device fields using offsets read from the frozen image BTF; trace registration failures stay observational records. The shared workqueue parser joins raw work pointers to stock event IDs only within matching queue/return calls, preserving PID/time and inode/device/write correlations as separate fields. The same retained application reader optionally joins the bootstrap load receipt to live repair links and before/live/rollback program inventories, separating reported JIT/memlock bytes from physical reclamation.

The existing high_frequency.py bind action delegates to bind_koperations.prepare to bind the same A/B component IR to a selected frozen Native or AOT image without another C frontend. Its guest staging selects that image's explicit package map; production retains the original AOT binding and records per-image maps beside it.

The existing census_export.py --retry-census selects only retained incomplete/load-infrastructure entries through the same selection routine used by accepted replay. It permits smaller guest partitions for observed transport/guest failures while preserving input program bytes, per-load settings and the original census records; it neither relabels unknown entries as refusals nor changes the six measurement definitions.

The data-only census_tiers helper accepts supplemental-census diagnostics from an unknown-only replay, keeping prior verified/rejected records and recording the selected evidence source per original object/program/target. Runtime plan bytes and binding columns stay unchanged; actual kernel execution tiers are still determined by fresh ordinary loads.

The stock-linux-20261124 prepare.py --run-table installs only the official vmlinuz into the existing Native slot, invokes the existing per-app/compilation table commands, and writes the maintainer restore-native-slot.request on completion or cohort error. The current signed Kilted package mode of component-composition/applications.py resolves the same five names with APT signature verification and records exact candidate/archive versions in the one shared application payload.

The existing realtime will-20261124/component/prepare.py --base-package retains a prepared package's entries and replaces only the proposed targets before the same runtime package generator runs, including the control's compact object packing and Native-BTF operation-provider metadata. --package-only reuses its bound objects for that runtime step without compilation. component/sleeper-expiry.c carries the scoped expired-sleeper implementation and its frozen-LTO callers; scoped-sleeper-20261129 holds the experiment inputs and analysis. Other loop entries and the global publication repair are reused without compilation.

The existing tools.aot.bind_koperations CLI accepts a frozen target image through TargetBindings, restored entry-object paths and a retained single-module LLVM input (including gzip). It invokes the same binding, BPF emission, pool and packaging implementation; it does not rerun the C frontend or build an image.

The HAProxy experiment prepare.py composes its tcp.c roots and tcp_bpf_recvmsg_parser through tools.eval.composition.source and runtime.link.image, producing one package for the existing nginx.py workload controller. Its guest adapter retains partial final-response bytes alongside the existing HTTP oracle.

The switch-under-load-20261202 experiment's prepare.py observes requests in the existing upstream Redis/wrk clients and rebinds job 3417's retained fair component through bind_koperations and runtime.link.image for the frozen AOT image; it builds no kernel or image and starts no guest.
