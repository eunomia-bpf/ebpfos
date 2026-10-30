# Read-only source input disk

## Question

Can the shared KVM launcher deliver its input files through a read-only virtio
disk, preserve their bytes and permissions, and retire the launch staging?

## Setup

The native export guest uses the rung-1 configuration and the kernel repairs
recorded in config.json. Its BusyBox and virtio output matches the retained
native oracle. The kernel already provides virtio block and sysfs.

The existing guest launcher stages every supplied file into one tar archive.
QEMU exposes it through a read-only virtio disk. A small BusyBox initramfs finds
that disk by its serial and extracts the archive into a temporary ramfs root
before the existing controller runs. The AOT exporter selects this path for all
its input files. The source compiler, verifier, JIT and target kernel
configuration are unchanged by the transport.

Host controls exercise nested names, spaces, source aliases, file bytes and the
existing executable permissions. The focused KVM control checks a binary input
against its host hash, reads a separate oracle disk by serial, checks the root
filesystem type and confirms successful launch staging is removed.

## Results

| Case | Result |
| --- | --- |
| Complete source set in initrd | QEMU rejects its size before Linux starts |
| Binary input through read-only disk | KVM returns matching file bytes |
| First oracle-disk check | Failed because it assumed a Linux disk letter; the transferred payload itself matched |
| Oracle identified by serial | Its contents match the supplied disk |
| Complete source extraction on tmpfs | Linux reaches extraction, then hits the default root quota |
| Temporary ramfs root | Focused KVM checks pass, including payload bytes and staging cleanup |
| Complete-source ramfs retry | All files reach the driver; real verifier/JIT loading begins, then stops at a trusted native variadic-entry preparation failure |

Raw output and the results CSV retain the failed attempts. None of those launch
failures is assigned to a function or counted as a backend/JIT refusal.

## Limits

The disk path needs virtio block, sysfs and BusyBox tar, which the rung guest
already has. The extracted files must fit the guest's available RAM. Linux
assigns block device names; the input disk is identified by its serial. The
large source attempt stops at a later native-entry preparation failure. Its
complete verifier/JIT export, all-body image link and native/AOT boot comparison
remain open.

## Conclusion

The shared disk path preserves the tested file bytes and permissions and
retires its staging after a successful KVM run. It removes the complete source
payload from the boot initrd. Rung 1 remains open.
