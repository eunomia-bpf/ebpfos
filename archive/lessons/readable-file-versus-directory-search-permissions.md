# A readable metadata file still depended on its parent directory

Setting a file's read mode does not establish that the intended user can resolve its path: the containing directories need search permission too. The development state image made its metadata file read-only for everyone but initially left its parent creation/mode implicit; a later repair explicitly made that directory accessible. [August 16 repair](https://github.com/eunomia-bpf/ebpfos/commit/61eddc79cf4f55b1f0e192254cfc8e210b3e3b05).

## What happened

On 2026-08-16 [d37b654b](https://github.com/eunomia-bpf/ebpfos/commit/d37b654bfd47582e734cf708b9ba75760345b80d) introduced the project-state image. Its [complete Dockerfile](https://github.com/eunomia-bpf/ebpfos/blob/d37b654bfd47582e734cf708b9ba75760345b80d/.devcontainer/Dockerfile.state) copies state-manifest.json to /usr/local/share/ebpfos/ with mode 0444, as root, without explicitly preparing that directory. Later that day [61eddc79](https://github.com/eunomia-bpf/ebpfos/commit/61eddc79cf4f55b1f0e192254cfc8e210b3e3b05), titled “fix: keep state manifest readable,” added install -d -m 0755 /usr/local/share/ebpfos before the copy. The commit retains no failed read, old directory mode, Docker build log or successful non-root inspection; the particular original access failure remains undiagnosed here.

The [whole contemporary README](https://github.com/eunomia-bpf/ebpfos/blob/61eddc79cf4f55b1f0e192254cfc8e210b3e3b05/.devcontainer/README.md) describes the file as revision/session-count metadata, excluding chat bodies and credentials. The [whole builder](https://github.com/eunomia-bpf/ebpfos/blob/61eddc79cf4f55b1f0e192254cfc8e210b3e3b05/.devcontainer/build-state-image.sh) constructs exactly those fields; the [complete repaired Dockerfile](https://github.com/eunomia-bpf/ebpfos/blob/61eddc79cf4f55b1f0e192254cfc8e210b3e3b05/.devcontainer/Dockerfile.state) separately keeps the development history directory at 0700. These are inspected repository templates. No session contents, credentials or built image were inspected, and no image was built or published by this workstream.

## Root cause

The source made the file mode explicit while depending on implicit directory setup. Inference: the author addressed path accessibility by making the containing directory's mode explicit, rather than changing the already-readable file. The repair alone does not prove that the previous directory was 0700, identify which user failed, or show that another ancestor or mount did not also matter. Its scope is the named directory, not a demonstrated diagnosis of every possible access refusal. [Complete one-line repair](https://github.com/eunomia-bpf/ebpfos/commit/61eddc79cf4f55b1f0e192254cfc8e210b3e3b05).

## Options and trade-offs

Preparing the metadata directory with 0755 gives ordinary users path access to the documented non-secret metadata at negligible storage/build effort. Making only the file more permissive would not address a directory-search refusal. Reading everything as root bypasses useful validation of the real development user; loosening the private history directory would change a different boundary. An explicit group-access design could restrict metadata readers but needs matching user/group setup. These alternatives concern workspace availability, not Linux compilation semantics, stock admission or kernel speed; no access timing was measured. The separate public-metadata/private-history paths are visible in the [Dockerfile and builder](https://github.com/eunomia-bpf/ebpfos/commit/61eddc79cf4f55b1f0e192254cfc8e210b3e3b05).

## Decision and rule location

The historical image explicitly prepared the metadata parent and retained the file's 0444 mode. This records that narrow infrastructure repair, not a new product authority or permission policy. Current shared-workspace care and genuine external credential constraints live in [CONTRIBUTING.md](../../CONTRIBUTING.md); the [current TODO](../../docs/implementation.md) owns actual compiler work. The image templates establish no compiled-kernel or stock-verifier progress under [Design Measurement](../../docs/design.md#measurement-and-testing). The old actual directory mode and read outcome remain historically open.

## Notice it early

When a supposedly readable generated file cannot be opened, check path search permissions and the effective reader before changing the file mode. Inspect each actual ancestor and mount, and exercise access as the intended user. Keep those observations separate from the metadata's declared counts and from any claim that a resumed compiler task ran. This is the missing distinction addressed by the [retained repair](https://github.com/eunomia-bpf/ebpfos/commit/61eddc79cf4f55b1f0e192254cfc8e210b3e3b05), not an executed control in this workstream.

## Related lessons

[Task-local writable caches](default-cache-permissions.md), [generated build ownership](generated-build-file-ownership.md), [overlapping development histories](append-only-session-merge-collisions.md).
