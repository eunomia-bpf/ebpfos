# Inode operations through the component object and command

The existing libbpf component library loads an automatically discovered
inode_operations implementation, using native BTF for its layout and method
positions. The fixture is a small mounted filesystem; ordinary VFS fstat and
fchmod dispatch its two scalar methods. Native methods return distinct errors;
two BPF versions return different errors. The BPF methods ignore incoming
pointer bits and grant no pointer access or write authority. They are diagnostic
fixture functions, not admitted Linux source functions.

The controller exercises load/list, global and creator-cgroup object binding,
update with expected-old comparison, stale and competing-owner refusal, pin,
reopen, unlink and unload through both the library and the rt command. Existing
inodes retain their creation selection when new file descriptors reopen them,
through update, detach, process movement and program unpin. The component and
its method indices are discovered from actual compiled fixture IR; the loader
has no inode-specific table layout. Whole-image discovery remains unchanged:
3,707 old and 1,997 current frozen names are retained, zero losses. Eight focused
host controls pass. The shared file-operations controller regression passes
53 checks/27 observations and 40 observed JIT calls.

The two baseline inode replacement guests pass all 58 controller checks and
32 observation rows, with 46 observed JIT calls, but fail module retirement.
A separate native-only guest passes five checks/rows and unloads. The repeated
baseline keeps an unrelated output inode alive deliberately: the module still
has six references after unmount and 101 failed unload attempts. Raw module
lists, return codes and retries remain in `kvm02/objects/run/`. These guests
are failed overall runs, not cleanup successes.

The source of that retention is the creation-time operations owner. It reserves
complete selection sets before an inode's final table is known, then keeps
both sets even after resolution, including tables that do not match the inode.
The prepared repair retains the matching map before releasing those temporary sets.
The owner keeps that map until inode destruction; an unrelated inode retains
none. Its existing publication lock serializes resolution. Set release uses
the existing RCU path; the owner callback drops the matching map reference.
No method gains a call or check. This is an object-reference repair, not a
compiler or verifier rule or a changed-layout live update.

Raw evidence is retained under `results/rt-component-inode-20261028-01/`;
reusable inputs are `/workspaces/rt-inputs/component-inode-20261028/`.
The initial module compile named a removed helper; the corrected fixture uses
the image's declared kill_anon_super. The first fresh image build was stopped
before any link to exclude unrelated P callx changes from the archived parent.
Its log, descendant-stop record and excluded-file list are retained. The final
image source matches V's published deee9be2b kernel except the operations-owner
repair and RT's three user-library files from a4e399d76. The latter include the
previously tested split-BTF string-copy repair needed by module preparation.
The build uses Clang/LLD 18 and retained pahole 1.31. Compilation resumed with four workers, then stopped before linking when available memory fell to 2 GB. Completed objects are retained; the next resume uses two workers and one linker thread. The memory guard and every stopped attempt are recorded. The repaired kernel has not yet executed; baseline retirement remains failed.

Linux component replacement coverage remains zero. The native filesystem
creation code is staged; complete source/differential contracts, shared and
owned types, automatic native source installation, nested tables, final
inline/entry coverage and socket/scheduler execution remain pending. The
kernel still refuses global mixed text-and-table transactions. The catalog's
47 inode_operations candidates are discovery coverage, not 47 replaceable
components or an execution claim.
