# Clean tmpfs regular file

`tmpfs_file.bpf.c` is a verifier-strict, sleepable syscall component for one
bounded regular file. Its single array-map value holds up to 64 KiB of bytes
and the logical file size. Open-file position lives in the route's `kiocb` and
is supplied anew on each call; it is never global component state. A second
file needs a separate state map and provider binding. The provider uses the
canonical 304-byte component-call frame and L1 lock/iterator-copy services.

| Method | ID | Input in `frame.input` | Output in `frame.output` |
|---|---:|---|---|
| `read_iter` | 1 | `ebpfos_tmpfs_iter_request` | `ebpfos_tmpfs_iter_result` |
| `write_iter` | 2 | Same; `file_flags` carries `O_APPEND` | Same; `position` is the new `ki_pos` |
| `llseek` | 3 | `ebpfos_tmpfs_seek_request` | Signed 64-bit new position |
| `fsync` | 4 | Empty | Empty; success is a no-op for map-resident bytes |
| `release` | 5 | Empty | Empty; state lifetime belongs to the binding |

The iteration request contains requested byte count, current file position,
and file flags. The result contains bytes consumed and the new position. A
write under `O_APPEND` selects the current component size while holding the
L1 per-handle lock. Reads return EOF at the component size. A call copies at
most 256 bytes because the current L1 iterator effects cap each copy at 256;
the VFS route may return a short positive result and the application can
continue. Positions beyond 64 KiB and writes beyond capacity fail under the
bounded contract. The state map begins with magic, version, size, and bytes.

`export_import.c` exports Linux state with `fstat` plus `pread` on the same
open file, so its open-file offset is unchanged. It imports the complete
state into an array map before that map is frozen and loaded, and can export
the map for a later migration. The caller must gate new writes and drain
in-flight operations before snapshotting; these functions alone do not make
live migration atomic. Linux's tmpfs page cache remains the source until the
generic route switches to the component.

## Integration needed for the BusyBox closure oracle

The current E3-generated `file_operations` route sends only an eight-byte
iteration count, returns only an eight-byte consumed count, does not advance
`kiocb->ki_pos`, and routes only `read_iter`/`write_iter`. It must pass the
request/result structs above, update `ki_pos` from the component result, and
route `llseek`, `fsync`, and `release` before this component can serve
`cat /hello` and append with Linux entries equal to zero. The generic route
must also keep VFS-visible inode size in sync with the component's size after
writes, or report the core inode metadata crossing. These are E3/R interface
requirements; no kernel or E3 files are changed here. The component cannot
make the existing eight-byte route correct by guessing an offset.

Host checks:

```sh
clang -target bpf -O2 -g -D__TARGET_ARCH_x86 \
  -I.build/kernel-x86_64/tools/bpf/resolve_btfids/libbpf/include \
  -Ikernel/tools/lib -I/usr/include/x86_64-linux-gnu \
  -Wall -Wextra -Werror -c components/clean/tmpfs-file/tmpfs_file.bpf.c \
  -o results/tmpfs-clean-20261001/tmpfs_file.bpf.o
cc -O2 -Wall -Wextra -Werror components/clean/tmpfs-file/export_import.c \
  components/clean/tmpfs-file/test_export.c -o results/tmpfs-clean-20261001/test_export
results/tmpfs-clean-20261001/test_export
```

These checks establish compilation and non-consuming Linux export only. A
real KVM verifier load, routed BusyBox read, append, retired-entry counter,
and live replacement remain unexecuted at this step. The component uses the
stock verifier; its map-backed state is verifier checked, unlike arena compat
components whose safety is isolation rather than verification.
