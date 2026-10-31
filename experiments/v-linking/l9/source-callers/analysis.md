# Configured Source callers reach their existing holders

Question: can a changed Source member bring in its callers from other Linux
source files automatically, republish their existing readonly holders, and
leave unrelated callees at their Native boundaries?

Setup: Linux 7.1.8, the retained LINK kernel/configuration, and Clang/LLVM
18.1.3. The existing Source-name resolver reads definitions and references
from the configured Native image archive and recovers their saved Kbuild
commands. The existing component reader identifies needed caller paths and
Native inline copies. The component library repeats intake for that frontier
until no source unit is missing. The same shared extractor, lowering, storage
binder, compiler driver and packager build the resulting holder components.
There is no manually supplied source-file list or new compilation pipeline.

For the real Linux control, the only requested member is `ext4_llseek`.
Archive references bring in `fs/ext4/dir.c` as well as its definition in
`fs/ext4/file.c`. The reader derives `ext4_dir_operations` and
`ext4_file_operations`. The directory holder contains its needed private
`ext4_llseek` member. Unchanged seek, iomap, locking and directory-index
helpers remain declared Native imports. Linux function bodies are unchanged.

The guest opens a real ext4 file and directory before publication. Its ext4
image has directory indexing disabled, so directory seeking takes the caller
branch containing `ext4_llseek`. Selected and Native peers use the inherited
handles in separate cgroups and mount, UTS and network namespaces. The
existing diagnostic observes the real stored method and Native text mapping;
it neither adopts the objects nor inserts a call-path observer. The controller
uses ordinary file and directory seek syscalls and checks rollback by entering
the selected group again after rule removal.

| Control | Result | Raw evidence |
|---|---|---|
| Saved Native definitions/references and caller frontier | Original Source reaches file and directory holders | `results/autobind-l9/source-callers-intake/intake-needed.log` |
| Cross-file chains, supplied changed IR and moved source tree | Pass; supplied version preserved | `results/autobind-l9/source-callers-intake/final-unit.log` |
| Weak references, local symbol spelling and readonly table references | Pass; unavailable source remains an intake error | Same unit log |
| Unchanged common inline helper in an unrelated callee unit | Pass; unrelated callee is not pulled into the private graph | Same unit log |
| File-only image with directory assertion | Expected failure: directory method remains Native | `results/autobind-l9/source-callers-baseline-kvm/source_callers` |
| Configured caller image on real ext4 | File and directory JIT methods selected; ordinary syscall results agree with Native | `results/autobind-l9/source-callers-final-kvm/source_callers` |
| Ordinary verifier attempt | Rejected for missing Native memory contracts and typed argument authority; trusted-tier receipt retained | Same guest, `seek-image.json.gz` |
| Native peer and rollback | Original methods, shared handles and stable table identities; Native text remains shared | Same guest |
| Original file-only Source mode with the updated controller | Pass | `results/autobind-l9/source-callers-file-regression-kvm/source_seek` |
| Existing Native ext4, socket, scheduler and work/timer control | Pass | `results/autobind-l9/source-callers-final-kvm/native` |

The first intake followed every copied inline helper and reached unrelated
source units. Its actual input error is retained in `intake.log`. The repair
exports the reader's existing needed-member set and uses that set for the next
caller wave. It does not turn unchanged private inline callees into changed
roots. The shared-header unit control reproduces this distinction. Initial
reader compilation also retained an exceptions-flag error; the corrected
reader uses the normal exception setting. Neither failure was classified as
a backend refusal or used to keep an emitted function Native.

The final guest matches the actual operations-field pointers against Linux's
JIT and Native symbols. Regular seeks cover relative, end, data, hole and
invalid offsets; directory seeks cover reset, current position and invalid
offsets. Publication uses the existing readonly data mappings. No entry
reservation, padding, private Native text mapping, whole callee graph, wrapper,
capture protocol or extra ordinary call-path instruction is added by this
change. This focused execution control is not a whole-image instruction-parity
proof or a static-verification claim.

Limits: intake needs the configured archive, saved commands and original C
inputs. Ambiguous or unavailable input remains an input error rather than a
Native admission decision. A changed inline-only root still needs supplied IR
to identify its Native copies. Archive references are source candidates, not
an inferred indirect target set or proof that every whole-image holder is
closed. Actual Source socket/scheduler paths, mutable bindings, preinitialized
deferred origin, graph reclamation and existing paging limits remain open.
No coverage, census, performance or full-suite run was performed.

Conclusion: the shared configured-source intake now derives cross-file caller
inputs and republishes their existing holders. Real ext4 file and directory
paths select trusted Source methods per container, retain a Native peer and
roll back without modifying Native text. L9 remains in progress; L5 follows.
