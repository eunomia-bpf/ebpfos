# Cumulative kfunc registration feedback (2026-10-04)

`cut_priority.py` now accepts earlier priority tables and takes the maximum
observed admission and denial count for each import. A selected caller can
change across rounds; keeping the strongest prior observation preserves an
admission-producing ID without counting the same root repeatedly. The
generator still emits one BTF-typed syscall-hook set within the existing
18-ID capacity on this matching image. It makes no verifier or registration
limit change. The cumulative table retained `get_random_u16` and selected
`name_to_int`, which had been deferred by capacity and was the first denied
call in two roots. The paired sets differ in five IDs each.

The cut loader now copies **every** selected object into its run directory
before the first guest batch, including objects whose maps need no export
normalization. This fixes an observed interrupted candidate load: concurrent
result cleanup removed an unstaged source object during batch seven. The
following paired run used a frozen 891-object selection from the pinned
1,031-function cohort. Both images were built from kernel source `f696333e3`
with the same LTO config and build directory; only the generated kfunc
include changed. Their required KOperation BTF IDs match the cohort.

| Paired 4-vCPU KVM load | BPF compiled | Stock admitted | Native permission | Map ownership | KOperation | Invalid map FD |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Prior priority | 891 | 208 | 123 | 0 | 0 | 133 |
| Cumulative priority | **891** | **208** | **121** | **0** | **0** | **133** |

All 18 guest batches exited 0 with 891 complete case markers per arm. The
two `name_to_int` roots moved beyond kfunc permission and then failed the
stock verifier's `struct qstr` argument check: the pointed-to struct must
be scalar or contain only scalar fields. They remain workstream V pointer-typing
work, not admissions. Other denied imports still lack ownership or effect
contracts in the matching BTF; no acquire/release flag was guessed. This
step moved **0 compiled / 0 admitted / 0 composed** functions. The latest
separate composed route has 25 substituted / 21 exercised; runtime `D_L`
was not rerun here. Synthetic-entry admission is not live execution, and
arena compatibility provides isolation, not verification.

Raw generated lists, build logs, frozen objects, decision tables and KVM
logs: `results/u-register-feedback-20261004/`. Control image SHA-256:
`4dcd982798d6a4d2d50691abb24b3172dd1110d0ab679b3a052353f60ce03892`;
candidate image SHA-256:
`c9ebf6a655897cbc7dccbb2ca2e0372fad3685fe5af7c752f6d1f18c31bcaf91`.
Both used frozen loader libbpf SHA-256
`a4b7a53989d2d236ba5f45fc6f44c77de1ae4f617d320b75712e380b5f37c092`.
