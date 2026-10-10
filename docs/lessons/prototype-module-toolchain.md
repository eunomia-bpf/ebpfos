# Match module compiler flags and use private ioctl numbers

The existing GCC-built test image supplied GCC-specific flags to an external
module; setting `LLVM=1` failed on `-mpreferred-stack-boundary` and indirect
branch flags. Build the test module with the image's compiler. Separately,
Clang's BPF assembler rejected a global named `license` in section `license`;
renaming the symbol resolved it.

Literal ioctl command 2 collided with Linux `FIGETBSZ` before reaching the
module, returning `EFAULT` for the scalar request. `_IO(0xf5, ...)` commands
reached the intended test handler. These are prototype setup facts, not
compiler fixes. Prototype scope and git workflow remain in `AGENTS.md`.

Evidence: compressed failures in `results/px3-syscall-20261010-01/`, `-02/`,
`-04/`; successful KVM comparison in `-07/` and
`experiments/proto/syscall-component/README.md`.
