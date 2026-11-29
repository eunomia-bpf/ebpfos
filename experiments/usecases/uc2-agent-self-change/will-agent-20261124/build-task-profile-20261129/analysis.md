# Build-associated kernel observations

The question is which retained whole-guest hotspots also execute in the full build's own cgroup. Diagnostic2434/trial1795916433524284139 runs once on the frozen c642 Native image,with the existing full-kernel build,data disk,four vCPUs and peer nginx/Redis/PostgreSQL workloads. It publishes no component. The existing QMP observer stops each register round and uses the image's task/cgroup layout and GS displacement;the guest records build cgroup inode73. One ORC CALL-frame lookup records an immediate caller where represented. The generated script and the expanded existing host control pass before the guest runs.

|Observation|Result|
|---|---:|
|Register rounds / all-vCPU RIP samples|2604 /10416|
|Resolved kernel samples|2488|
|Resolved kernel samples with task/cgroup association|2348|
|Resolved kernel samples without cgroup association|140|
|Kernel samples in build cgroup73|903|
|Build-cgroup `kernel_init_pages` samples|297|
|`cc1`: `prep_new_page → kernel_init_pages`|285|
|Sampled BUILD window,s|405.040597|
|QMP observation wall cost,s|143.846870|
|Sampler thread CPU cost,s|4.984098|

`build-context.csv` retains every grouped build-cgroup row,including93 `native_apic_mem_eoi`,67 `clockevents_program_event`,22 IPI-send,14 dentry-lookup,14 VMA-zap,12 PCP-allocation and11 `handle_mm_fault` samples. `build-symbols.csv` aggregates only by symbol;`context.csv` retains all cgroups and unknowns. There is no IRQ-name exclusion or sample weighting. A build task being current at an interrupt does not make that interrupt caused by the compiler;workers and other services are not silently charged to the build. One caller observation is not a complete stack or all-path attribution.

The run reaches BUILD_END with valid collection and symbolization,then completes0. The build,ELF validation,workload validation and recorded service/integrity statuses pass. Its instrumented task wall time is400.605092511s;the repeated guest stops and143.85s of observer cost prevent a benefit comparison with2085 or the completed2397 timing cohort. The original cold-read proposal remains WITHDRAW by its own+32.286604292s median.

The evidence now associates substantial zeroing work with compiler allocation,through `prep_new_page`. The frozen image has transparent hugepages disabled and default initialization-on-allocation/free disabled;the next proposal must retain mandatory user-page clearing and must not enable a new image feature or tune a policy knob. Select population of ordinary writable private anonymous mappings through `vm_mmap_pgoff` and the existing GUP path:populate each successfully added mapping once,using the existing page-fault,permission,charging and initialization work in a batch. This is a new process-wide allocation hypothesis,with possible extra eager allocation and zeroing costs;no gain magnitude follows from these samples. Its own median rule and single five-pair cohort are recorded before timing.

Full context JSONL and application outputs remain gzip-compressed under `/workspaces/store/trees/edit-loop-native/raw/usecase-applications/20261129-usecase-build-task-profile`. Only compact metadata,statuses and grouped CSVs are committed. No kernel,image,benchmark setting,paper or publication decision changes for this diagnostic.
