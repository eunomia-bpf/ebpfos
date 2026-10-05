# Native read-only import proof (2026-10-05)

The C++ split already emits names of matching-image native bodies with no
runtime calls, stores, atomics, fences, variable arguments or volatile loads.
The C++ BTF authority generator now uses that body proof to admit a mutable
pointer argument as a read-only input, or a void result as effect-free. It
still requires the exact BTF function and typed pointer/size contract. Lock,
unlock, get/put, allocation and pointer-return imports remain subject to their
separate effect and lifetime rules; `_raw_spin_lock` and `_raw_spin_unlock`
remain denied. The kernel consumes the emitted entries through its ordinary
TRACING kfunc ID set. No verifier code or limits changed.

The frozen c775 source cohort has 1,009 functions. The broad manifest had
5,138 distinct native names. The proof changed 135 additional names to
eligible, making **162** registered names versus the earlier image's 27;
the exact-image BTF regenerated the same 162-entry include byte for byte.
The new instrumented image is SHA-256
`2b19cc356febcef7b5f5725852d37e476879d41dbd7293176f17b485d16a26ca`.

| Four-vCPU c775 round | BPF compiled | Stock admitted | Clean running | First native permission | First typed offset | Distinct-kfunc limit |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| R broad, 27 entries | 747 | 19 | 16 | 322 | 49 | 5 |
| U broad, 162 entries | 747 | 18 | 16 | 332 | 52 | 5 |
| U filtered, prior final 3 entries | 145 | 22 | 19 | 0 | 22 | 0 |
| U filtered, new final 12 entries | 145 | 22 | 18 | 0 | 22 | 0 |

Both new runs loaded and composed on the stock verifier in real four-vCPU,
3-GiB KVM guests. The composed BusyBox output equaled native control output,
with no first divergence and exit zero. The filtered admitted set is unchanged;
one previously exercised binding was uncalled in the new workload window.

The broad rows show **no admission gain**. `child_wait_callback` moved from
denied `pid_child_should_wake` kfunc permission to the stock verifier's
“R1 must be referenced or trusted”; `inode_permission` moved from denied
`bad_inode_permission` to libbpf's incompatible BTF prototype. Thirteen
other roots moved from missing global-variable BTF to a later denied native
call because this image also includes the separately landed global-BTF
emission. One formerly admitted `sigaction_compat_abi` now fails a typed
container offset. Thus 322→332 and 19→18 are **not isolated effects** of
the authority rule: the source cohort is fixed, while image metadata and
compiler snapshots differ. The five distinct-kfunc-limit roots are the same
in both broad rounds; no verifier budget was raised.

Raw: `results/u-readonly-c775-20261005.tar.gz` and
`results/u-readonly-broad-c775-20261005.tar.gz`; broad reference:
`results/r-unified-c775-20261005.tar.gz`. The new archives contain the full
build/load/composed tables, guest logs, build commands and authority output;
the images and temporary IR stay under `.build`. Next work requires a typed
effect/lifetime contract for the remaining native imports, then proof of an
enclosing allocation for container-offset accesses. BTF spelling alone does
not establish either property.
