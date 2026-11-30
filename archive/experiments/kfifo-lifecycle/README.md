Archived from archive/experiments/kfifo-lifecycle; canonical location: archive/experiments/kfifo-lifecycle.
The original entry and historical links remain compatibility aliases.

# Retired kfifo lifecycle route

[Original report](../../history/toolchain-before-end-state/kfifo-lifecycle/README.md)
is archived unchanged. Its commands are historical, not current recipes.

The old Python/DWARF migration producer and BPF ELF-rewriting launcher are removed. Retained C fixtures describe the original experiments; `persistent_reload_runner.c` retains only an independent manual object-migration reference model. It is not an admitted migration component or a live-switching proof.

Current migration code production is the C++ LLVM/libbpf
[version pass](../../../tools/componentizer/migrate/README.md).
The [runtime reference model](../../../runtime) keeps epoch, migration and
rollback diagnostics. End-state proof still requires a complete compiled
closure, stock admission and KVM differential execution.
