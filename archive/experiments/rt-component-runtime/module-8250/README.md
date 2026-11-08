# 8250 component preparation

This step prepares the module's entry holders and tests cleanup of a refused,
unpublished candidate at the 129-function module size. It does not replace the
8250 driver. The original driver handles every console write in both guests.

The read-only C++ [entry planner](../../../../tools/componentizer/component_link/entry_plan.cpp)
reads selected original function bodies and constant tables, and describes
callback slots using the matching image BTF. It records callback registrations,
table references and copies, unresolved copies and indirect calls. Outside
callers are explicitly unscanned. A discovered holder is not a complete effect
ledger or a proof that all users can be drained. Mismatched layouts retain
numeric member positions instead of borrowing another layout's field names.

The product C candidate journal now allows its storage size to be chosen when
compiling a manager. Its default remains eight slots. This manager reserves
129 slots; changing owned storage does not change verifier limits. It fills
that journal with two-instruction load controls, checks capacity refusal,
releases it, then tests a real `serial8250_type` attachment refusal after 128
successful loads. These controls are never attached and contain no Linux
function bodies. The compiled journal must release the loaded prefix, retain
the original failure and reject an old cleanup epoch after retry.

BusyBox writes numbered records through `/dev/ttyS0` and `/dev/kmsg` while the
candidate operations run. The same C ownership policy runs natively in a
separate KVM guest. Serial delivery and journal behavior are compared. This
measures candidate rollback, not module switch latency or ordinary call cost.

```sh
python3 archive/experiments/rt-component-runtime/module-8250/run.py \
  --out results/rt-8250-prepare-20261015-01 \
  --work .build/rt-8250-prepare-20261015-01
python3 tools/componentizer/component_link/test_entry_plan.py \
  .build/rt-8250-prepare-20261015-01/entry-plan \
  .build/rt-native-entry-20261014-01/image-final/vmlinux
python3 archive/experiments/rt-component-runtime/module-8250/extract.py \
  --run results/rt-8250-prepare-20261015-01 \
  --out archive/experiments/rt-component-runtime/module-8250/data
```

The planner links the five retained, unmodified RT 8250 source units and uses
the RT image BTF. All 129 functions selected by WK occur in those units. WK's
canonical compilation results are reported separately; WK superseded that cut
before completing admission and retired its build. The runtime uses the retained
RT L1 image and frozen runtime compiler. No whole-image batch is launched.

[Analysis](analysis.md) describes the measured results and remaining entry,
call-graph, state and publication obligations.
