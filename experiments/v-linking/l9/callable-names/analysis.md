# Callable identity without a text entry

Question: can table-only methods use their actual native callable identities
and load prototypes while remaining independent of native text publication?

Setup: the existing generated-operations source and module fixtures contain a
static nested table. The source and native callback names differ; another
variant permutes the native names so each source spelling already names the
other native function. The component reader derives the storage holder from
source LLVM IR and a final native property ELF. Methods have no patchable entry,
and the module calls no operations-owner API. The existing compiler packages
the holder. Actual provider split BTF supplies the table fields and native
method prototypes. Exact inputs, source flags, compiler and matching prepared
kernel are in `config.json`.

The baseline guest fails at load-time prototype lookup: a source callback's
name is absent from native FUNC BTF. No program is admitted or published.
`entry_bindings` deliberately excludes table-only methods, so those bindings
cannot also be the sole record of callable identity.

The component reader now retains `callable_bindings` for all discovered entry
methods independently of `entry_bindings`. The shared packager emits their
native names through the existing `component.target` BTF tags and deduplicates
tags shared with text bindings. The image and component-library loaders call
one shared resolver in `btf_slots.h`. It reads tags belonging to the requested
source method, resolves their native FUNC in provider BTF, and falls back to
ordinary name lookup when no retained alias resolves. A matching prototype or
another method's tag supplies no identity. Method-owned aliases take precedence
when a nominal source name already identifies a different native callback.
The normal verifier/JIT and existing cold ABI/context/table checks still
make their own decisions. No permission follows from these names.

| Control | Result |
|---|---|
| Source-derived callable bindings with empty text bindings | Pass |
| Renamed callbacks through image loader | Pass, verified eBPF |
| Same compiler object through component-version API | Pass, verified eBPF |
| Permuted native names select actual load prototypes | Pass |
| Another method or equal prototype cannot redirect lookup | Pass |
| Existing table addresses remain original | Pass |
| Per-view detach restores Native behavior | Pass |
| Missing and conflicting fields publish nothing | Pass |
| Legacy source-named objects remain usable | Pass |
| Module release | Pass |

Final KVM output is under `results/autobind-l9/callback-name-final-kvm/`,
`swapped-callback-final-kvm/` and `callback-name-legacy-kvm/`. The component API
control inspects the actual program's attach BTF ID against the provider's
native name, including the permutation case; matching return values alone
would not establish that prototype choice. The baseline failure remains under
`results/autobind-l9/callback-name-baseline-kvm/`, and its compiled objects are
retained as reusable inputs. Focused units cover source discovery, packaging,
BTF tag ownership and existing component/image behavior. Executable sections
of the focused fixture match preparation without callable aliases. Product
changes affect metadata and cold userspace loading; kernel code and ordinary
call paths are unchanged. No full `make test`, census or coverage measurement
ran.

Limits: the existing load and operations checks still require native FUNC BTF;
a field prototype without that native function record is not solved here.
This is a focused source fixture using the earlier prepared mapping/lease
kernel. It does not establish whole-image completeness. Mutable object-specific
selection, complete callback-graph reclamation and origin inheritance for
preinitialized deferred work remain open.

Conclusion: callable names and native text targets are separate throughout
discovery, packaging and loading. Table-only versions now load and publish as
verified eBPF despite renamed or permuted native symbols, without adding a
patch entry or owner handoff. L9 remains unfinished; L5 follows L9.
