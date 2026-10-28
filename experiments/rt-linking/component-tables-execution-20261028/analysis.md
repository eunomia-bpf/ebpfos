# Component operations tables through one object, library and command

The component library now imports native-BTF-derived operations maps into the
same libbpf skeleton as its member programs. The catalog supplies table names
and method indices. Native BTF supplies the structure, offsets and size; the
loader fills selected slots with program fds. Programs and tables pin and
reopen as one version. Object binding publishes the complete map array in one
entry-link transaction, globally or for a creator cgroup. Update includes every
new and expected old map; a stale update leaves selection unchanged. All this
work happens in the loader. No replacement method gains a run-time check.

The final real KVM run, `results/rt-component-tables-20261027-02/kvm06/objects/`,
passes **53 checks, 27 observation rows and 40 observed JIT calls**. The library
and `tools/rt.py components` both load, list, bind, update, unlink and unload.
Files opened before binding remain native; selected files and dup references
retain their table through update, detach, cgroup movement and version unpin.
New files follow global or creator-cgroup selection. Final close restores
future creation. Stale compare-and-swap and competing-owner cases refuse.
The separate native oracle in `kvm04/oracle/` passes five checks/rows. Earlier
`kvm05/objects/` also passes the complete object case; `kvm06` uses the rebuilt
library shared with the native regression. [Checks](checks.csv),
[observations](observations.csv), [JIT hits](jit-calls.csv).

The merged native/mixed regression, `native02/objects/`, passes **72 checks and
45 observation rows**, with 30 observed native-provider calls and 15 observed
JIT calls. Its native descriptors remain unverified staged exceptions. It runs
the earlier native fixture and image, separately from the operations-map image.
The final host selection passes 17 controls, including real ELF completeness,
map markers, native descriptors, discovery and split-BTF copy. The first host
launch used a Python without pytest; another launch entered the shared
framework's unrelated compiler preparation and was stopped. The focused runs
use `--confcutdir=runtime/tests`. The final build-control run checks the forced
libbpf rebuild. Exact raw logs and configurations remain under the run directory.

The cold BTF copier had a real shared-base string lifetime bug: rewriting a
borrowed name could build the base string index and free the borrowed bytes.
The generic libbpf fix copies the name first. A real API reproducer changes
from SIGSEGV to success. The ordinary whole-image BTF copy is byte-identical:
61,345 types, 22,255 functions, 2,639,125 output bytes, SHA256
`efb64956e69da549bc17293f2c387a7fa8f3d8709ffac0b7085fe641a599e91d`.
[BTF CSV](btf-copy.csv). The private module SDK then builds a module against the
published V image. Kernel library commit
`a4e399d76e760990ca550671a94cc2a56f90f978` is pushed; it also marshals the
operations-map arrays in libbpf link create/update. It adds no kernel call-path
code. The image itself is V's published operations-entry image from deee9be2b;
no RT full kernel compile or link was run.

Every unsuccessful attempt remains raw. Partial SDK preparation first lacked
scripts and headers. The resolver then crashed while copying split BTF;
`resolver-crash.stderr` records its actual stack. Reusing an old module's BTF
against a changed base gave a separate FUNC_PROTO refusal. The final private
SDK regenerates both together. `kvm01` stops at module vermagic (an unwanted
LOCALVERSION plus suffix); `kvm02` reaches the controller but finds the devtmpfs
node already present. `kvm03-pytest.log` records missing host pytest. `kvm04`
passes the oracle, then objects stop at an empty entry-info array carrying
non-null pointers. The query adapter now zeros them. The preceding diagnostic
report retains the inverse empty operations-array problem on older kernels.
`native01` gets EINVAL because copied source timestamps leave a stale cached
libbpf object without the native load branch. A fresh library in `native02`
passes; the public builder now forces libbpf's upstream rebuild. These setup
and query failures receive no verifier-rejection or execution credit.

The whole-image discovery rerun exactly preserves catalog functions and
components. Both frozen name lists retain every name: 3,707/3,707 old and
1,997/1,997 current, zero losses. [Frozen CSV](frozen-names.csv). No compiler or
verifier rule is changed, and no new Linux-source function admission is
claimed. These are two scalar methods in a real file_operations fixture;
the scalar programs ignore native file-pointer bits. Source contracts,
co-running shared types, owned layouts, complete native inline/entry coverage,
automatic native source installation, nested tables, and execution of inode,
socket and scheduler-class consumers remain unfinished. The kernel currently
refuses global transactions mixing patched text and operations maps. The
Linux catalog continues to report **zero replaceable components**. The library
API therefore does not yet establish safe arbitrary Linux component replacement.

[Configuration](config.json), [input hashes](inputs.csv), [results](results.csv).
Raw output is retained untracked at `results/rt-component-tables-20261027-02/`;
reusable inputs stay in `/workspaces/rt-inputs/component-tables-20261027-02/`.
