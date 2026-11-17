# 111 rows stop at the component jump-sequence bound

Census `raw/verified-census-20261117T122029Z`, batches 000-015.
**111 of 111 rows print the same number**: `The sequence of 1048577 jumps is
too complex.` Every one is `stack_size = 1 << 20 + 1`, the
`BPF_COMPONENT_LIMIT_JMP_SEQ` bound plus one.

## What the number is

`push_stack()` (`kernel/bpf/verifier.c:1783`) compares `env->stack_size`, the
depth of the verifier's own **state stack**, against
`BPF_COMPONENT_LIMIT_JMP_SEQ` for a compiled component. Each element is one
`struct bpf_verifier_stack_elem`: a `bpf_verifier_state` (whose eight
`bpf_func_state *frame[]` are shared pointers) plus bookkeeping. Measured
layout: **168 bytes per element**, so the old 2^20 bound held about 176 MB of
stack and the new one about 700 MB at full depth.

## Why a cliff, not a distribution

A verifier state stack that is genuinely too deep for the source would stop
at the source's depth. All 111 stop at bound+1, because the walk is cut the
instant the modern bound is crossed: the true depth is unknown and at least
2^20+1. `1 << 22` is four times the old bound and still a fraction of the
6 GiB guest the pin already fills.

## Change

`BPF_COMPONENT_LIMIT_JMP_SEQ` `1 << 20` -> `1 << 22`, kernel `8be76251b`
(pushed to `ebpfos/v7.1.8`; parent pin `c5bfc33b34`). No new check, no
runtime path: the bound only sizes the verifier's own work stack, as its
existing comment says. It needs a Native image (job 922) to be measured.

## Expected

111 rows are `incomplete`, not `rejected`; they stay unverified if the
deeper walk still runs out of guest memory. The post-922 census decides, and
if it does not move them the next lever is the guest's 6,144 MiB, not this
bound.
