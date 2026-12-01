# Redis: read/write syscall shortcut

This folder holds the committed records of use case C6 of [the use-case inventory](../../../docs/evaluation/use-cases.md#c6-redis-readwrite-syscall-shortcut): Each Redis GET and SET costs two system calls, `read` and `write`, through the full syscall path.

The problem, the change and its scope, the setup, every recorded run with its job id and the other records of this use case are written in that section.

## Reproduce

Committed: `run.py`, `guest-shortcut.py`, `ksys_read.c`, `ksys_write.c`, `preamble.h`, `build.json`.
