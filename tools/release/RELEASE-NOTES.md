# eBPFOS release

eBPFOS is Linux 7.1.8 whose functions run as eBPF from boot. The build compiles
each C function to eBPF, runs the verifier and the JIT at build time, and links the
JIT output into the boot image in place of the native body. Applications can then
replace functions per scope (machine, process tree, cgroup, object) and roll back.

## What the image is

`aot.bzImage` is the isolation configuration (networking, ext4, overlayfs, cgroups,
namespaces) of kernel commit `c6426300d83284b1a41d6fc039ca20944912e017`
(branch `ebpfos/v7.1.8` of eunomia-bpf/ebpfos-linux), built with Ubuntu clang 18.1.3.
Its build records state:

- 31,692 C function definitions; 31,691 run as eBPF from boot, 1 stays native.
- 20,980 of them are verified by the kernel verifier, 10,711 are trusted (no proof checking).
- The linked text (`.text` and `.init.text`) holds 15,887,114 bytes without the 2 MiB
  alignment gap after the entry code. 15,540,247 bytes (97.8%) are JIT output of
  42,264 eBPF programs; 28,346 bytes (0.2%) are native assembly stubs (1,214 pieces:
  1,149 static-call trampolines, entry and string-copy assembly, one 24-byte C function);
  the rest is alignment padding.
- Also in the image: 22,039 native-instruction fragments inside the JIT bodies
  (symbols `.__bpf_native_*`); their byte size is not recorded.
- The verified and trusted split by bytes is not measured.
- This image is not the Native kernel: `native.bzImage` is the same configuration compiled normally.

## Assets

| File | Content |
|---|---|
| `ebpfos-x86_64.tar.gz` | Full bundle: both kernels, guest userspace, compiler helpers, component catalog. Used by `ebpfos fetch`. |
| `ebpfos-image-x86_64.tar.gz` | The kernel images only: `aot.bzImage`, `native.bzImage`, `native.btf`, `kernel.config`, `LICENSE`. |
| `ebpfos-source.tar.gz` | Corresponding source: this repository, the Linux tree at the pinned commit (`kernel/`), and `configs/isolation-kernel.config`, the resolved configuration of `aot.bzImage`. |

## Boot it

Follow the README quick start (`ebpfos fetch`, then `ebpfos vm --image aot`). It needs an
x86-64 Linux host with `/dev/kvm`, QEMU, Python 3.12 and LLVM 18. The `hello` example
prints the selected worker's `getpgid` as 0, 63001, 0 and leaves the peer at 0.

## Licenses

The kernel and the repository are GPL-2.0-only (see `LICENSE`); `ebpfos-source.tar.gz`
is the corresponding source of the kernel images. The root file system in the bundle carries
BusyBox (GPL-2.0), Python 3.12 and clang/LLVM 18 from Ubuntu; their sources come with
`apt source busybox python3.12 llvm-toolchain-18` on Ubuntu 24.04.

## Rebuild the image

Build the pinned kernel with `configs/isolation-kernel.config` and the toolchain in
`.devcontainer/Dockerfile`, then follow `tools/aot/README.md` (`make kernel-image RUNG=04-isolation`).
