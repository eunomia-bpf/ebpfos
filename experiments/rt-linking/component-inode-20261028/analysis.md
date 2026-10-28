# Inode operations through the component object and command

The existing libbpf component library now has real inode_operations execution
coverage. The repaired image passes **58 checks, 32 observations and 46 observed
JIT calls**, and unloads the fixture module on the second recorded attempt while
an unrelated output inode remains alive. Both baseline replacement guests pass
the behavior checks but fail all 101 unload attempts, retaining six module
references after unmount. The generic creation-time owner repair is pushed as
kernel `6d07d54b0011f42c7aac9b8f4f128850e9058267`. The tested operations.c bytes
match that commit exactly. [Runs](runs.csv), [checks](checks.csv),
[observations](observations.csv), [module references](module-references.csv),
[retirement attempts](rmmod-attempts.csv).

A small mounted filesystem exposes two scalar inode methods through ordinary
VFS fstat and fchmod. The catalog and method indices are discovered from actual
compiled fixture IR; native BTF supplies the table layout and positions. The
same library binary is used before and after, and for the file regression.
The controller exercises load/list, global and creator-cgroup object binding,
update with expected-old comparison, stale and competing-owner refusal, pin,
reopen, unlink and unload through both the library and the rt command. Existing
inodes retain their creation selection when new file descriptors reopen them,
through update, detach, process movement and program unpin. New inodes follow
the current selection. [Command results](command-results.csv), [inputs](inputs.csv).

Inode allocation snapshots complete selection sets before its final operations
table is known. Resolution formerly retained both sets, including maps whose
tables did not match the inode. Unrelated inodes therefore pinned component
maps, programs and source modules. The repair takes a reference to the matching
map before dropping those temporary sets. The owner retains that map through
inode destruction; an unrelated resolved inode retains none. An unresolved
allocation failure still drops its sets on destruction. The existing publication
lock serializes resolution; set and owner release use the existing RCU paths.
No method gains a call or check. This is a reference-lifetime repair at creation,
not a compiler/verifier rule or a changed-layout live update.

Seven real KVM guests are retained: five succeed overall and two baseline
replacement guests fail retirement. Separate native-only guests before and
after pass five checks/rows each. File-table regressions before and on the
repaired image each pass 53 checks/27 observations and 40 observed JIT calls.
The final inode case loads eight verified fixture programs from four component
object instances; stock fentry observers count calls into their actual JIT
member functions. Native methods return distinct errors, and two BPF versions
return different errors. The BPF methods ignore incoming pointer bits and grant
no pointer access or write authority. These are diagnostic fixture functions,
not admitted Linux source functions. Every failed controller, return code,
module list and unload retry remains raw. [Before checks](before-checks.csv),
[before observations](before-observations.csv).

Eight focused host controls pass. Whole-image discovery exactly preserves its
functions and components: all 3,707 old and 1,997 current frozen IR names remain,
zero losses. Native-image BTF also loses no frozen names: 3,693/3,707 old and
1,996/1,997 current are present both before and after. The fourteen old and one
current absent names were already absent in the baseline; IR discovery retention
is not native-BTF presence or compiler admission. The private owner record gains
a map pointer. Modules are rebuilt against the new base BTF; no interface-equality
or live layout-migration result is claimed. [IR names](frozen-names.csv),
[native BTF names](native-btf-names.csv).

Raw evidence is `results/rt-component-inode-20261028-01/`; reusable inputs are
`/workspaces/rt-inputs/component-inode-20261028/`. The initial module compile named
a removed helper; the corrected fixture uses the image's declared kill_anon_super.
The first fresh image compile was stopped before linking to exclude unrelated
P callx changes from the archived parent. Source comparison confirms the final
image matches V's published deee9be2b kernel except the owner repair and three
RT user-library files from a4e399d76, including the prior split-BTF copy repair.
There are no verifier or JIT source changes. Intermediate compilation uses two,
then four workers; it stops before linking when available memory falls to 2 GB.
The cached build resumes with two workers after the 6-GB guard passes. One
linker thread is used, with no concurrent RT kernel link. All stopped attempts,
source comparisons, commands, memory readings and compiler identities remain raw.
Clang/LLD are 18.1.3 and the retained pahole is 1.31. The tested image is this
recorded source combination; no execution of the unrelated P changes is claimed.
The initial reproducer is separately pushed as parent `9fcbcdf1e2`.

Linux replacement coverage remains **zero**. The native filesystem setup and
original methods remain native, and these controls supply no Linux-source
admissions. Complete source/differential contracts, shared and owned types,
automatic native source installation, nested tables, final inline/entry coverage
and socket/scheduler execution remain pending. Global mixed text/table
transactions still refuse. The catalog's 47 inode_operations candidates are
discovery coverage, not 47 replaceable components. [Operations types](operations-types.csv),
[configuration](config.json).
