# Components, scopes, versions, and tiers

## Component

You build a component from kernel C code and the matching compiler catalog.
A component includes its entry points and the functions and storage needed
to provide them. A function name alone does not describe the whole loaded
component.

## Scope

You use a scope to choose which calls select a version. The public command
accepts machine-wide (`global`), process (`pid`), cgroup (`cgroup`), and
object-aware (`object`) publication. Process-tree behavior depends on the
runtime's inherited selection; use the process and cgroup interfaces
documented for your kernel build.

Your applications still share kernel resources and state. Selecting a
component is not the same as creating a virtual machine or a complete
security boundary.

## Version

You can keep several built versions and publish them to different scopes.
A publication links one complete component version into the running kernel.
Keep each build in a separate output directory so you can identify the
version you are publishing.

## Tier

**Verified** means the in-kernel verifier accepted the program under the
contracts used by that load. **Trusted** means proof checking was skipped;
it does not provide the verified tier's guarantees. **Native** means the
original machine-code implementation remains in use.

You must distinguish a catalog annotation from the actual load result.
Read the load output and verifier logs; do not infer a tier from a successful
application run or publication.

## Rollback

You roll back by removing a publication, restoring the earlier selection.
Rollback does not rewind application data or undo writes already completed.
An existing operation or callback can still need an older version, so
detachment is not evidence that all its code and storage were reclaimed.

See [scopes and rollback](scopes-and-rollback.md) for the commands.
