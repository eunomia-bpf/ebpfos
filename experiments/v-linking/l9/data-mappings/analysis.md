# Automatic binding through data views

Question: can BTF-derived callback tables select different versions per view,
keep Native instructions shared, and publish unpatchable initializer holders
without help from their object owners?

Setup: real KVM boots the matched Linux 7.1.8 image and modules recorded in
`config.json`. The existing prepared source archive and shared compiler,
component loader, rule and mapping modules are reused. The automatic feature is
enabled with the existing four-level, non-PCID paging configuration. Raw guest
outputs remain under `results/autobind-l9/`. The report makes no whole-image or
performance claim.

The previous automatic experiment copied Native entry pages and used the same
route when a callback field was writable. That route remains set aside. The
new automatic publisher lives in the existing rule module and visits every
loaded BTF-derived callback change through the existing operations module.
It copies immutable callback data at the original virtual addresses. A cold
page check rejects writable or executable storage after loading and JIT; it
never turns a compiled function into a Native fallback. Mutable binding fields
still need holder publication. The discarded standalone automatic collector
is not a second implementation.

Existing mapping preparation records changed bytes. Independent rules compose
those bytes without copying over each other's changes, and overlapping changes
are checked before publication. The mapped address space retains the exact rule
decisions, tables and programs until its mappings release. The arbitrary old
change-array limit is removed. Original syscall roots continue to use their
existing task table, including when data views are selected. Rule removal
schedules the existing cold resolution that restores original mappings.

The automatic configuration compiles the old file, inode and socket adoption
calls and their bookkeeping fields out. The existing explicit owner API remains
available; this experiment's initializer does not call it. Ordinary file and
socket operations use their original Linux pointer loads. No new Native entry,
NOP reservation, dispatch wrapper, queue, worker capture or callback check is
inserted by this mechanism. The old generic mapping prototype's text experiment
is not used as execution evidence here.

The existing fixture's readonly table holds an initializer with no patchable
entry. The shared component compiler republishes that holder with its private
methods, work and timer callbacks. The Native caller performs a plain table
read. Linux's original initialization stores place private JIT addresses in the
object's existing callback fields; ordinary workqueue and timer dispatch later
call them directly. The operations map uses the already committed entry-journal
code lease, so those addresses survive retirement of the mapped table and loader
handles. Its graph retention remains conservative.

The combined guest also publishes scalar diagnostic syscall versions through
the normal component API and confirms their verified tier. Their register-frame
argument is compiled from the matching kernel headers, through the existing
native-IR lowering and component driver. They do not access that frame and are
not Linux-source syscall admissions. The initializer records the ordinary
verifier rejection and trusted-tier execution through the upstream JIT.

| Control | Result |
|---|---|
| Existing object retains its original table address while selected | Pass |
| Selected initializer group and separate Native peer | Pass |
| Selected data page differs while Native text page stays shared | Pass |
| Data rollback restores the original data mapping | Pass |
| Verified syscall and selected data in the same process | Pass |
| Remove data rule while syscall rule remains selected, then remove syscall rule | Pass |
| Private work/timer callbacks queued before detach execute after loader closure | Pass |
| Original objects and new objects constructed after rollback | Keep Native callbacks |
| Shared real ext4 file/inode/page-cache, socket-send and scheduler paths | Pass; Native diagnostic versions |
| Separate real containers retain shared object and table identities | Pass |
| Real-path rule composition, removal and rollback | Pass |
| Writable-table programs load, but view publication fails without changing Native behavior | Pass |
| Cold immutable, executable, missing and page-crossing controls | Pass |
| Focused source component and loader units | Pass |
| Automatic-config Native file/inode/socket object code has no adoption calls | Pass |

Final combined evidence is `data-mapping-final-composed-kvm`. The real-path
control is `data-mapping-real-kvm`, using existing diagnostic Native variants
which call the real Linux implementations. Its data-only mode excludes the
mutable protocol-close table and deferred-origin case; those are not silently
reported as selected. The separate Source holder guest exercises actual Linux
workqueue and timer dispatch. Together these establish the tested mechanisms,
not complete real-path Source compilation or full L9 acceptance.

The initial combined control omitted another entry from its input object. Its
scalar argument then disagreed with the Native pointer context. A forward-only
pointer type passed ordinary verification but failed the Native ABI check. A
full-header build initially hit Linux's `noinline` macro inside an attribute;
using `__noinline__` and the complete matching register-frame definition fixes
those setup issues. A shell sequence continued after that failed build, so its
subsequent guest used the earlier prepared object and is not final evidence.
All failed logs are retained. The final build is checked before launching its
passing guest.

Limits: the existing paging and address-space ownership restrictions remain.
Readonly mappings do not implement arbitrary mutable object-field selection.
Rollback restores publication data and future construction; callbacks already
stored in retained objects stay with their private version. Preinitialized
work still lacks the originating operation's choice, and its complete caller
or holder publication remains unfinished. Address-taken graphs are retained
conservatively rather than proved reclaimable. Full ext4/socket/scheduler/
workqueue acceptance in one general Source implementation, all binding holders
and complete L5 population/lifetime derivation remain open. No full `make test`,
census, coverage measurement or timing experiment was run.

Conclusion: the automatic path can publish immutable binding data while keeping
Native instructions and table addresses shared. Republished initializer holders
carry private callbacks through original Linux stores and preserve code after
publication closes. This replaces the excluded automatic text-page route for
the tested data bindings; L9 remains in progress before L5.
