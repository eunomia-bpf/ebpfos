# Troubleshooting

## The command is missing

Activate the Python environment where you installed the source package:

```sh
. .venv/bin/activate
ebpfos --help
```

You need Python 3.12 or newer. Use the [source setup](../README.md#build-from-source)
if the command has not been installed.

## The bundle cannot be downloaded

Check the [release page](https://github.com/eunomia-bpf/ebpfos/releases)
for the actual asset. A missing asset is not a successful installation.
While the bundle is being prepared, use the [developer build guide](dev/building.md).
Use `ebpfos fetch --help` for a custom download URL or bundle directory.

## QEMU cannot use KVM

Check that your host exposes `/dev/kvm` and that your user can access it.
Run an x86-64 guest on a host with hardware virtualization enabled.
Use `ebpfos vm --help` to inspect the image and memory options.

## A component does not build or load

Match the component catalog and type information to the running kernel.
If the function matches several entries, select its explicit component ID.
Keep the compiler output and verifier logs from the failed attempt.
A trusted load is different from verifier acceptance; do not report one as
the other. See the [component guide](writing-a-component.md).

## Publication does not change your test

Check `ebpfos list`, the selected cgroup or PID, and where you started the
test process. The control shell should remain outside a cgroup comparison.
Check that the test actually calls the entry your component replaces.
Object scopes require the component's object-aware setup.

## Rollback did not undo a data change

Rollback changes code selection. It does not reverse application writes or
rewind kernel state. Keep the publication ID and use the same test before,
during, and after publication. Read [rollback semantics](concepts.md#rollback)
before relying on it for a stateful change.
