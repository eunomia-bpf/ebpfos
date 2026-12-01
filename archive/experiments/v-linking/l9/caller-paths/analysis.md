# Needed caller paths to per-view holders

Question: can a changed member be republished through existing data holders when
its callers include functions with their own patchable Native entries, without
copying an entire callee graph or Native text pages?

Setup: real KVM uses the matched Linux 7.1.8 image and inputs in `config.json`.
The existing component reader, Source compiler, packager, loader, operations maps
and rule/mapping modules are extended. The Native fixture already calls an
ordinary patchable helper from its unpatchable initializer. That helper performs
Linux's existing callback initialization stores. The comparison Source version
uses the same calls and stores. The ordinary verifier rejects the initializer
memory contracts; execution is trusted eBPF through the upstream JIT. Separate
scalar syscall diagnostics use the actual complete Native register-frame type
and pass ordinary verification; they do not access that pointer.

A global component catalog can replace the internal helper at its own entry.
That does not provide per-view dispatch for direct callers. The reader's new
changed-member query walks reverse Source function/address-holder edges and
Native inline-copy ownership to find the needed callers. It then includes only
the paths leading to those changed members, plus the existing mandatory private
inline/noinstr/unpatchable members. Existing callback data tables are publication
holders even when their methods have patchable Native entries. Unrelated
patchable callees remain declared Native imports. Different holders retain
separate components; their common member does not merge them.

The existing `Components.discover` API forwards the changed-member query to the
same compiler reader. The same Source extraction and image compiler then emit
those members and data bindings. There is no alternate pipeline, entry wrapper,
manual binding adoption or per-call decision. Global component discovery keeps
its existing behavior. A focused unit uses stock compiler fentry calls and their
records; it adds no entry reservation or NOP padding.

The guest's selected holder includes the original initializer, its patchable
assignment helper and private callback graph. A plain Native table load enters
the holder. Its direct helper call and original callback stores run the selected
members; the Native helper's entry and text page remain shared. Workqueue and
timer dispatch use the stored JIT addresses after rule and loader owners close.
The peer group and newly constructed objects after rollback use Native code.
Existing independent journal leases retain escaped private code conservatively.

A second real bug was exposed by publishing syscall-table fields as ordinary
BTF data roots. The task resolver copied its syscall table before installing
the selected view and therefore cached Native targets. It now reads the table
after binding the view. Cold function preparation also reads one original Native
snapshot and discovers all slots before applying replacements, so an active
data view cannot hide root identities or confuse duplicate detection.

Function roots and syscall-table fields name the same dispatch slots. The
existing overlap/control checks now normalize those forms: aliases across
independent rules, in either publication order, and aliases within one version
are rejected before publication. The Native control syscall remains protected
when named as a data field. These are the same safety properties already applied
to function roots, not additional run-time checks. All added work occurs during
preparation, first resolution or retirement.

| Control | Result |
|---|---|
| Old global catalog versus needed per-view holder | Internal helper versus actual data holder |
| Separate caller paths to independent tables | Pass; holders stay separate |
| Off-path patchable callee | Remains Native import |
| Patchable helper copied inside selected holder | Pass; trusted eBPF |
| Native helper entry and text mapping | Unchanged and shared |
| Selected private work/timer callbacks after detach | Pass |
| Peer group, restored data mapping and future objects | Native behavior restored |
| Earlier syscall data binding | Caches Native targets; failure reproduced |
| Corrected BTF syscall-table root | Executes verified scalar versions |
| Data/function aliases in both orders and within one version | Refused before publication |
| Data-field attempt to replace Native control syscall | Refused after compilation/loading |
| Function preparation under active syscall data mapping | Pass |
| Focused component, Source/loader and cold slot units | Pass |

Final execution evidence is `results/autobind-l9/caller-paths-final-kvm/`.
During this work another commit introduced private Native entry-page views in
the shared kernel. The staged plan excludes that route. This change removes
only that route while retaining the unrelated AOT changes and cgroup-config
guard. The tested prepared source contains the data-only implementation. An
initial mixed shared-tree build failed on an incomplete-array `sizeof`; no
execution from that build is claimed. The data-only build uses the real syscall
extent. Failed setup and baseline logs remain available. Existing unit binding
assertions now compare their table/slot/function contract while allowing the
new offset metadata committed by the verifier workstream.

Limits: the query derives paths from the supplied Source and Native image; it
does not close unknown indirect targets or supply missing callers. Mutable
binding data and preinitialized/reused deferred work still need their remaining
holder and operation-origin mechanisms. Existing objects retain already-stored
private callbacks after publication rollback; this is not a reset of arbitrary
live object fields. Source graph reclamation remains conservative. The paging
prototype retains its existing hardware and address-space ownership limits.
No complete real-path Source admission, full L9 completion, L5 migration, full
`make test`, census, coverage or timing result is claimed.

Conclusion: per-view updates can republish only the needed caller paths through
existing data holders, even across patchable internal functions. Canonical
syscall data roots now compose with function roots without hiding the original
bindings or bypassing their safety checks. L9 remains in progress before L5.
