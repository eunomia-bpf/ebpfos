# Frozen audit callback handoff

The exact safe-path import search has no scoped module: the frozen controller executes as __main__, and its helper directories expose only the whole-kernel siblings. An actual import control reproduces missing scoped before any verifier result. Future runners pass the existing audit callable directly rather than rediscovering the executing controller by module name.

The current055349 run keeps its compiler/controller bytes and ongoing work: a host-only module alias resolves scoped.py to its exact already-frozen controller, checked equal to controller.py.gz. An actual safe-path import now obtains the unchanged audit callable. No IR, ABI, verifier, budget, compiler tool, or load protocol changes;0 extra KVM loads. Raw results/wk-open-image-20261017T055349Z/host-audit-import-repair.json.gz; adjacent CSV records the control.
