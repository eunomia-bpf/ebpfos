# Reproduce LK probes

Rules: [AGENTS.md](../../AGENTS.md). Results and limitations:
[STATUS.md](STATUS.md).

```sh
LK_ADMISSION_ONLY=1 sh experiments/lk-component-linker/run-kvm.sh \
  /workspaces/canonical/20261004-f696333e3/image.bzImage \
  results/lk-recheck-pinned
sh experiments/lk-component-linker/run-kvm.sh \
  .build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage results/lk-recheck-timing
python3 tools/componentizer/component_link/plan.py \
  --manifest experiments/m3-components/manifest.json.gz \
  --coverage results/u-closure-20261004/canonical-cut/coverage.tsv \
  --out results/lk-recheck-plan.json
```

The KVM runner uses the existing U syscall-global-data libbpf archive. It
reuses `.build/lk-component-linker/`; do not launch two copies concurrently.
Raw logs stay under the requested untracked result directory. The pinned run
checks load/binding only; the timing run invokes synthetic functions, not
Linux source bodies on arbitrary synthetic arguments.

For the explicit two-member cohort admission subset:

```sh
printf '%s\n' native_send_call_func_single_ipi native_smp_send_reschedule \
  > .build/lk-component-linker/task-members.txt
tar -xOzf results/u-imports-final-20261001.tar.gz \
  u-imports-final-20261001/pairs.tsv > .build/lk-component-linker/pairs.tsv
canon=/workspaces/canonical/20261004-f696333e3
python3 experiments/lk-component-linker/census.py \
  --ir "$canon/linked-ir.bc" --cut results/u-closure-20261004/canonical-cut \
  --members .build/lk-component-linker/task-members.txt \
  --native-addresses "$canon/native-addresses.tsv" \
  --feature-bits "$canon/feature-bits.tsv" --kop-ids "$canon/koperation-ids.tsv" \
  --bound-pairs .build/lk-component-linker/pairs.tsv --out results/lk-cohort-build
LK_ADMISSION_ONLY=1 \
LK_EXTRA_OBJECT=.build/lk-component-linker/census/component.o \
  sh experiments/lk-component-linker/run-kvm.sh "$canon/image.bzImage" \
    results/lk-cohort-load
```

The last command currently exits nonzero because the linked cohort component
fails admission; its raw verifier error is the result, not a harness pass.
The cohort compiler records compilation only. Admission comes from the
separate real KVM log; it does not execute Linux implementations from the
synthetic scalar carrier. It deletes IR/assembly intermediates and retains
one lowered module/object for the current variant.
