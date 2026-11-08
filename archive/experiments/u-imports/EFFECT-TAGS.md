# Native effect tags in the pinned kernel headers

Kernel commit `76bbaaea4` retains the existing `__acquires`, `__releases`
and conditional-acquire declarations as BTF declaration tags when Clang
supports them. The macros still carry the same context-checker attributes;
GCC, sparse and genksyms retain their previous expansion. This supplies
effect evidence to the C++ import generator without a function-name list.

Clang 18.1.3 and the retained pahole 1.31 encoded a small fixture using the
actual header. libbpf decoded three FUNC declaration tags:
`context_acquire:lock`, `context_release:lock`, and
`context_try_acquire:1:lock`; the GCC fixture also compiled with `-Werror`.
Raw fixture, object, tags and tool identities are in
`results/u-effect-tags-20261005.tar.gz`. This is a host BTF check, not a
guest execution or a new callable kfunc.

The latest completed 1,062-function four-vCPU round remains **791 compiled,
21 admitted, 18 clean running**; first native permission failures remain
**263** and distinct-kfunc-limit failures **zero**. This annotation step
changes those measured counts by **0 / 0 / 0**. The next step is C++
generation of typed acquire/release wrappers from these BTF tags, followed
by in-image registration and a matching-image stock-verifier round. Pointer
type recovery and container offsets remain separate admission barriers.
