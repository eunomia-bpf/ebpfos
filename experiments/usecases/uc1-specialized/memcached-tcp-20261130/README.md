# Memcached: immutable-key GET answered on the receive path

This folder holds the committed records of use case C3 of [the use-case inventory](../../../docs/evaluation/use-cases.md#c3-memcached-immutable-key-get-answered-on-the-receive-path): A stock kernel hands every memcached ASCII GET to the user-space server even when the key and its 256-byte value never change.

The problem, the change and its scope, the setup, every recorded run with its job id and the other records of this use case are written in that section.

## Reproduce

Same driver as C2 with `--server memcached`; the producer is the receive-component producer (`tools/eval/composition/source.py`, roots `inet_accept` and `tcp_close`, `receive.h`). Parameters are in `config.json`; the 1.6.24 and 2.6.1 Ubuntu packages were staged by job 2969 (see the first rows above).
