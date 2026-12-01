# Memcached: SET invalidates the fixed copy

This folder holds the committed records of use case C4 of [the use-case inventory](../../../docs/evaluation/use-cases.md#c4-memcached-set-invalidates-the-fixed-copy): The fast path of C3 serves a fixed copy of the value; a SET has to reach memcached and the copy must stop being served.

The problem, the change and its scope, the setup, every recorded run with its job id and the other records of this use case are written in that section.

## Reproduce

The parameters are in `experiments/usecases/uc1-specialized/memcached-mutable-20261130/config.json` (mixes 1:99, 1:9, 1:1, five pairs per mix, 4 threads, 8 clients per thread, pipeline 1, `component_roots` `inet_accept`, `tcp_close`, `tcp_recvmsg`, neighbour root nginx on 8081). Driver: `tools/eval/workloads/nginx.py --server memcached` with the C3 package extended by `tcp_recvmsg`.
