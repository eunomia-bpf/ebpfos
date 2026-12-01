# Parent repository access did not configure the kernel repository

The compiler checkout and its pinned Linux submodule are separate repositories. The initial development setup provisioned one key filename and configured only the parent repository's SSH route; changing the provisioner's repository argument still reused that filename. Access configured for the parent therefore did not establish the kernel publication path. [August 16 repair](https://github.com/eunomia-bpf/ebpfos/commit/7607410ac8a414acf0816ecbd32bd8918297852f).

## What happened

On 2026-08-16 [181da7fa](https://github.com/eunomia-bpf/ebpfos/commit/181da7fa1ddd104bbebbb9e89b8a324b3298c505) introduced the development container. The [whole initial provisioner](https://github.com/eunomia-bpf/ebpfos/blob/181da7fa1ddd104bbebbb9e89b8a324b3298c505/.devcontainer/provision-github-deploy-key.sh) accepts a repository argument but always uses id_ed25519, reusing an existing file. The [whole initial startup script](https://github.com/eunomia-bpf/ebpfos/blob/181da7fa1ddd104bbebbb9e89b8a324b3298c505/.devcontainer/post-create.sh) configures an SSH alias and URL rewrite only for eunomia-bpf/ebpfos. This is an inspected source gap, not a retained failed kernel push.

Later that day [7607410a](https://github.com/eunomia-bpf/ebpfos/commit/7607410ac8a414acf0816ecbd32bd8918297852f) made the key filename depend on whether the requested repository is the parent or ebpfos-linux, added a separate kernel SSH alias/URL mapping, and warned separately about a missing parent or kernel key. The [whole repaired README](https://github.com/eunomia-bpf/ebpfos/blob/7607410ac8a414acf0816ecbd32bd8918297852f/.devcontainer/README.md) states the historical reason: one GitHub deploy key could not be reused across repositories. It also distinguishes repository Git access from issue/PR API actions, assigning the latter to a host-managed GitHub App. No API response, SSH refusal or successful kernel push is cited by that repair; this lane does not independently verify the service's present policy.

The August 15 [whole implementation status](https://github.com/eunomia-bpf/ebpfos/blob/cc08ab005963cfcec43128773bf779e22f97c959/docs/implementation.md) already identifies the parent project and separately pinned Linux fork/commit. Both are required inputs, not interchangeable remote names. Only the complete historical scripts and documentation were read here: no host credentials were inspected, provisioned or changed, and no broker/API operation was performed.

## Root cause

The provisioner exposed a repository parameter without giving it a distinct local key identity, while startup configured one repository route. Inference from the old branch: calling it for the kernel after parent provisioning would select the existing parent key; according to the contemporaneous README, that could not supply a second deploy-key registration. The exact original remote failure, if any, remains unreported. This differs from the later [wrong kernel branch name](submodule-upstream-ref.md), whose retained error concerns a local source ref rather than authentication. [Complete repair](https://github.com/eunomia-bpf/ebpfos/commit/7607410ac8a414acf0816ecbd32bd8918297852f).

## Options and trade-offs

Separate repository keys and SSH routes preserve narrow Git access with two host provisioning steps. A broader account credential can simplify routing but changes the authorization scope and would need external credential authorization; it does not follow from permission to edit repository code. A repository-installed App is another historical API mechanism, with broker/token maintenance effort, and is not itself evidence that the SSH push path works. Omitting kernel publication can leave a parent gitlink referencing an unavailable input. These are build/publication trade-offs, with no change to Linux behavior, stock verifier rules or measured product performance. [Historical setup policy](https://github.com/eunomia-bpf/ebpfos/blob/7607410ac8a414acf0816ecbd32bd8918297852f/.devcontainer/README.md), [current publication order](../../AGENTS.md#git-workflow-and-roles).

## Decision and rule location

The historical scripts separated the two repository identities and their configuration. Current [AGENTS.md Git workflow](../../AGENTS.md#git-workflow-and-roles) owns kernel-before-parent publication; [Precedence](../../AGENTS.md#precedence) identifies credentials as a genuine external constraint and forbids treating them as ordinary implementation work. This lesson adds no credential automation or approval gate. The configured-source gap was repaired, while the original service response and post-repair access outcome remain historically open. Exact configured-kernel input supports [Design Compilation](../../docs/design.md#compilation); it supplies no stock admission or runtime result.

## Notice it early

Treat parent and submodule remotes, checked-out refs and available access as separate facts. Inspect the repository-owned routing/provisioning logic before assuming that a parent push enables a kernel push; use the actual reported failure to distinguish ref selection, missing configuration and remote refusal. Preserve the kernel-before-parent order. The [repair](https://github.com/eunomia-bpf/ebpfos/commit/7607410ac8a414acf0816ecbd32bd8918297852f) is source evidence, so it cannot substitute for the missing access result.

## Related lessons

[Kernel upstream refs](submodule-upstream-ref.md), [shared checkout publication](../../docs/dev/lessons/shared-checkout-commits.md), [authorization scope](artificial-authorization-stops.md).
