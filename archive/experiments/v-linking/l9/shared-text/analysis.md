# Share cold ownership of unchanged trace entries

Question: can independent function-entry preparations retain the same original
ftrace instruction while actual text-changing owners remain exclusive?

Setup: extend the existing ftrace/kprobe text-ownership implementation. Its
previous interface represented exclusive patch owners. Independent per-view
preparation also needs readers of unchanged instructions. The same API now
accepts shared readers; the existing entry journal explicitly requests exclusive
ownership. No tracing handler, reserved patch space, NOP padding or invocation
dispatch is added.

Readers can overlap other readers. A writer cannot overlap any owner. Existing
probes and tracing still prevent acquisition. Releasing a reader leaves the
record disabled while another reader owns it, and the last release restores
availability. Kprobe ownership uses the same access mode and checks overlapping
ranges. The implementation stays in the existing upstream ftrace/kprobe modules;
there is no second ownership table in the linker.

The focused host control compiles the actual cold kernel functions with test
allocation and mutex plumbing. It exercises overlapping reader sets, interleaved
release, exclusive writers, a partially failed preparation, an unrelated disabled
record and an existing probe. These host controls do not prove concurrency.

The real KVM control runs retained LINK Linux 7.1.8 #54, built with Ubuntu
Clang/LLD 18.1.3. The existing module fixture's cold initialization acquires
overlapping readers of original Linux work-constructor/callback entries. After
releasing a reader, it checks that a writer and kprobe remain excluded. After
the last release it acquires an exclusive owner and releases it. Original entry
bytes are compared before and after. A successful module initialization records
`shared text ownership passed` in the raw kernel log.

The same guest then runs the existing automatically discovered scalar callback
image and rollback controls. A separate real KVM regression exercises the
legacy exclusive entry journal and its retained constructor graph. The scalar
callback is verified eBPF; the legacy constructor is trusted after its real
normal-verifier rejection. These are separate claims.

The kernel uses the existing prepared LINK source and build directory. Only
function declarations changed in the shared headers; every implementation and
caller of the changed API was rebuilt, with unrelated prepared objects retained.
Exact commands are in `config.json`. This is not a clean-current-HEAD kernel
build, and it retains the compatible loader/compiler-entry protocol. The first
helper-placement edit also matched a forward declaration and failed compilation;
the raw failure is retained, and the corrected placement passes the checks below.

| Focused control | Result | Raw evidence |
|---|---|---|
| Mixed readers, exclusive writers and interleaved release | Pass | `results/autobind-l9/shared-text/final-unit.log` |
| Partial preparation failure and existing tracing/probe ownership | Pass | Same unit log |
| Real overlapping readers and last-reader release | Pass | `results/autobind-l9/shared-text/image-kvm/image/run/kernel.log.gz` |
| Original ftrace instruction bytes | Unchanged | Same guest initialization control |
| Scalar callback image and detach | Verified eBPF; pass | `results/autobind-l9/shared-text/image-kvm/image/run/controller.stdout.gz` |
| Invalid or conflicting table publication | No workload; Native behavior retained | Same image guest |
| Legacy exclusive entry journal and private callbacks | Publish, retain and restore pass | `results/autobind-l9/shared-text/legacy-entry-kvm/dynamic/run/controller.stdout.gz` |

All changed ownership logic runs during cold acquisition or release. Ordinary
Linux calls acquire no handler, check or extra instruction. The instruction-byte
control concerns the selected original entries; it is not a whole-kernel
instruction-parity or performance measurement.

Limits: this supplies a prerequisite for general function-entry views, not their
publication route. The leases protect the requested instruction ranges, not all
mutable bytes of a copied text page. Whole-page consistency must be handled
before general text snapshots can be published. This does not solve
preinitialized/reused work's originating decision, arbitrary mutable bindings,
or complete graph retirement. No full suite or coverage measurement is run.
L9 remains open; L5 remains after L9.

Conclusion: independent cold preparations can now share unchanged trace entries
without sharing write ownership or changing the ordinary call path.
