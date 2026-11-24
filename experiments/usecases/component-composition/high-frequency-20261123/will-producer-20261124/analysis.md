# A/B preparation on will (RQ4)

The five original provider-unit directories are restored individually. The
existing producer completes A1317/trial1795520655077898555 and
B1318/trial1795520655883201515, both return0. It produces the requested
instrumented filemap_splice_read/splice_folio_into_pipe pair. Each label
has one original and one proposed translation-unit frontend capture, four
component C frontend invocations in total. No kernel/Native/image compile
runs: image CC/LD/AR0/0/0. Original producer logs and closed IR remain in
the single tree's raw/m10-high-frequency-will-20261124 directory.

| Label | Prepared roots | Actual BPF entry text bytes |
|---|---|---|
|A|splice_folio_into_pipe; filemap_splice_read|736;8384|
|B|splice_folio_into_pipe; filemap_splice_read|736;8384|

All mapped runtime files are present. These are actual executable bodies,
not symbol-only stubs; parsing their ELF sections is host preparation and
establishes no guest admission or execution tier. Producer metadata requests
verified code, while the eventual kernel receipt determines what tier ran.
Retained path-size sums are31,174,249B for A and31,174,240B for B; shared
inodes and parallel filesystem activity preclude treating them as physical
disk increments.

The existing versions producer binds its initial packages to aot.vmlinux.
The new bind action in the same high_frequency.py delegates to the existing
bind_koperations.prepare and TargetBindings for Native. Job1321/trial
1795521025898518587 returns0 and binds the same two captured IRs per label
to native.vmlinux, with zero further C frontend invocations. The guest
stager now selects explicit per-image package maps. It does not stage AOT
bindings into a Native run. The original AOT packages remain their own
binding products; no image or component source is rebuilt for this step.

The four existing fixed/switch Native/AOT commands pass generated-shell
syntax and CLI dry-runs. Their controller-files maps point Native arms to
A/native and B/native, and AOT arms to the original A/B AOT packages. No
guest arm has run in this preparation. The common application harness's
outer package field is empty because the supplied custom controller owns
both A/B staging loaders and the scoped policy; actual A/B transactions,
policy.json and task/work trace records determine the later result.

Data-only retention jobs1322–1325 preserve the four exact runtime packages
here through the existing retain-runtime-package action. Each has two
entries/five mapped files, with Source constant-pool metadata retained
separately. Each retention job has image CC/LD/AR0/0/0 and guest0.
Native/AOT ordinary-verifier census and the verified-tier replacement come
first; case3 timed arms run alone when their exact workload inputs exist.
These packages require no further component production for the item8 runs.
