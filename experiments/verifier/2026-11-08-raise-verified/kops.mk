# KOPS uses the shared tree runner and existing inventory/census/control modules.
# Load this experiment's targets with MAKEFILES; no separate build tree.
.PHONY: kops-ranking kops-controls kops-subset kops-host-controls
kops-ranking:
	PYTHONPATH=$(CURDIR) $(PYTHON) -m tools.eval.refusals --tree $(T) \
	  --inline-mc-report $(KOPS_INVENTORY) --census $(KOPS_BASELINE) \
	  --out $(RAW)/kops-ranking-$(KOPS_RUN)
kops-host-controls:
	PYTHONPATH=$(CURDIR) $(PYTHON) -m pytest -q -n $(JOBS) \
	  tools/eval/test_measure.py::Measurement::test_original_definitions_exclude_aliases_and_generated_helpers
kops-controls:
	PYTHONPATH=$(CURDIR) $(PYTHON) experiments/verifier/2026-11-08-raise-verified/controls.py \
	  --tree $(T) --kops-controls --output $(RAW)/kops-controls-$(KOPS_RUN)
kops-subset:
	PYTHONPATH=$(CURDIR) $(PYTHON) experiments/verifier/2026-11-08-raise-verified/controls.py \
	  --tree $(T) --assembly-group $(RAW)/kops-ranking-$(KOPS_RUN) --baseline $(KOPS_BASELINE) \
	  --output $(RAW)/kops-subset-$(KOPS_RUN)
