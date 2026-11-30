Archived from archive/experiments/kfifo-memcpy-lowering; canonical location: archive/experiments/kfifo-memcpy-lowering.
The original entry and historical links remain compatibility aliases.

# Generic copy-lowering diagnostics

`expand_memcpy.cpp` retains its C++ LLVM passes for dynamic `memcpy` and
`memmove`, including the decrementing-copy diagnostic. These preserve source
address spaces and copy direction; they do not rewrite BPF objects. Pointer
bounds, ownership and complete source closure admission remain separate
obligations. The generic product memory passes and MC lifter stay.

The standalone host differential fixture runs on installed LLVM18:

```sh
sh archive/experiments/kfifo-memcpy-lowering/run-memmove-semantics.sh \
  results/kfifo-copy-host-<run>
```

It compares 4,352 memory-copy cases before/after the LLVM lowering. It is a
host diagnostic, not KVM execution or a verifier proof. IR and the plugin
reuse `.build/u-kfifo-copy-host`; results contain logs and hashes.
The optional source compiler and native-only oracle diagnostics remain
historical feasibility probes, not current closure admission evidence.

Five old BPF guest recipes that rewrote ELF sections or replayed a frozen
loader are removed. Their [full report](../../history/toolchain-before-end-state/kfifo-postcodegen/COPY-LOWERING.md)
is archived unchanged; its guest commands are retired. No native adapter or
post-codegen repair replaces those recipes.
