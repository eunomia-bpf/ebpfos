# Generated operations-table objects

The existing table-use analysis now supplies named method bindings to minimal components. It retains its refusals for table identity observations, mutable storage and unresolved escapes. Linker-only llvm.used retention is no longer confused with an address observation. Missing debug field identity remains explicit. The component packager emits the same generic BTF map marker for BPF and Native versions; it does not write a Linux structure interface by hand. The runtime obtains the live structure, size, field and callback prototype from the original variable's BTF.

Named fields are resolved against running BTF at load time. The numeric-index API remains available for existing catalogs. The Python and C interfaces share this preparation, and generated marker names avoid collisions with original table imports. Internal component calls and ordinary method dispatch gain no checks.

The real KVM runs load three verified BPF program versions covering two distinct scalar functions, with no trusted or Native program fds in these objects. The original kernel and fixture remain Native; their verification is not claimed. Three generated map objects and their entry link are listed by bpftool. Binding, expected-version update, pin/reopen and detach pass; objects keep the table selected when created, and unchanged methods keep their Native implementations. The final run selects both independent components in turn while earlier objects retain their prior component versions. A missing field refuses before publication. The final Native fixture includes padding and nonmethod fields, so LLVM method indices differ from actual BTF indices; named binding still produces the intended values. Every module unloads after retirement.

`make test` and the focused shared-reader, Native/BPF packager and Python binding tests pass. The initial host preparation exposed the metadata-retention refusal and a namespace ambiguity; both were fixed generically. The first guest stopped at an already-created devtmpfs node; later guests pass. An initial full test run also saw a trusted-component declaration assertion during a WK correction; its current regression and the full rerun pass. Supported creation paths remain as documented in runtime/link/component_version.md. Competing owners of the same original table still refuse, and whole-image component/dependency preparation remains L2/WK work.

The question was whether source-discovered constant operations tables could
be generated as component objects, resolved through actual BTF field names,
selected per object and listed with ordinary bpftool commands, including
Native layouts whose padding changes LLVM member indices.

The setup used the x86-64 KVM image `/workspaces/v-inputs/l3/bzImage`, the
source-built fixtures and inputs in `/workspaces/v-inputs/l4`, Clang/LLVM
18.1.3 and pahole 1.31. Three verified program versions implement two scalar
functions. Each accepted case has three generated map objects and one entry
link. [Configuration](config.json) and [CSV](results.csv) retain these
historical runs; this report executes no new guest. The configuration does
not state guest RAM or vCPU counts, which are not reconstructed here.

| KVM case | Checks | Verified program versions | Trusted / Native program fds | Result |
|---|---:|---:|---:|---|
| Unpadded baseline | 33 | 3 | 0 / 0 | Pass |
| Missing-field refusal | 36 | 3 | 0 / 0 | Pass |
| Native padding | 36 | 3 | 0 / 0 | Pass |
| Independent component generations | 44 | 3 | 0 / 0 | Pass |
| Final make test | 1,563 host; 346 compiler | — | — | Pass; 5 host skips and 201 unsupported compiler cases |

The limits are eligible top-level constant tables and the supported object
creation paths. The underlying kernel and fixture remain Native; three
verified versions are not a Linux whole-image function count. Competing
owners of one original table still refuse. The CSV retains the initial
retention/namespace build problems, devtmpfs setup failure and transient
shared-test failure. The conclusion is that generated named-field table
objects, their per-object lifetimes and bpftool inspection worked in the
reported KVM fixtures; complete source closure and whole-image execution
remain separate results.
