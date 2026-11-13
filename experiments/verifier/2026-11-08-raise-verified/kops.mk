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
.PHONY: kops-percpu-controls kops-percpu-subset
kops-percpu-controls:
	PYTHONPATH=$(CURDIR) $(PYTHON) experiments/verifier/2026-11-08-raise-verified/controls.py \
	  --tree $(T) --kops-controls --kops-family percpu --output $(RAW)/kops-percpu-controls-$(KOPS_RUN)
.PHONY: kops-percpu-indirect-controls
kops-percpu-indirect-controls:
	PYTHONPATH=$(CURDIR) $(PYTHON) experiments/verifier/2026-11-08-raise-verified/controls.py \
	  --tree $(T) --kops-controls --kops-family percpu_indirect --output $(RAW)/kops-percpu-indirect-controls-$(KOPS_RUN)
kops-percpu-subset:
	PYTHONPATH=$(CURDIR) $(PYTHON) experiments/verifier/2026-11-08-raise-verified/controls.py \
	  --tree $(T) --assembly-group $(RAW)/kops-ranking-$(KOPS_RUN) --baseline $(KOPS_BASELINE) \
	  --assembly-opcode MOV64rm,MOV32rm --output $(RAW)/kops-percpu-subset-$(KOPS_RUN)
.PHONY: kops-preserving-controls kops-preserving-subset
kops-preserving-controls:
	PYTHONPATH=$(CURDIR) $(PYTHON) experiments/verifier/2026-11-08-raise-verified/controls.py \
	  --tree $(T) --kops-controls --kops-family preserving --output $(RAW)/kops-preserving-controls-$(KOPS_RUN)
kops-preserving-subset:
	PYTHONPATH=$(CURDIR) $(PYTHON) experiments/verifier/2026-11-08-raise-verified/controls.py \
	  --tree $(T) --assembly-group $(RAW)/kops-ranking-$(KOPS_RUN) --baseline $(KOPS_BASELINE) \
	  --assembly-opcode CLI,STI,PAUSE,LFENCE,MFENCE,SFENCE,CLAC,STAC,TRAP \
	  --output $(RAW)/kops-preserving-subset-$(KOPS_RUN)
.PHONY: kops-lea-controls kops-lea-subset
kops-lea-controls:
	PYTHONPATH=$(CURDIR) $(PYTHON) experiments/verifier/2026-11-08-raise-verified/controls.py \
	  --tree $(T) --kops-controls --kops-family lea --output $(RAW)/kops-lea-controls-$(KOPS_RUN)
kops-lea-subset:
	PYTHONPATH=$(CURDIR) $(PYTHON) experiments/verifier/2026-11-08-raise-verified/controls.py \
	  --tree $(T) --assembly-group $(RAW)/kops-ranking-$(KOPS_RUN) --baseline $(KOPS_BASELINE) \
	  --assembly-opcode LEA64r --output $(RAW)/kops-lea-subset-$(KOPS_RUN)
.PHONY: kops-rmw-controls kops-rmw-subset
kops-rmw-controls:
	PYTHONPATH=$(CURDIR) $(PYTHON) experiments/verifier/2026-11-08-raise-verified/controls.py \
	  --tree $(T) --kops-controls --kops-family rmw --output $(RAW)/kops-rmw-controls-$(KOPS_RUN)
kops-rmw-subset:
	PYTHONPATH=$(CURDIR) $(PYTHON) experiments/verifier/2026-11-08-raise-verified/controls.py \
	  --tree $(T) --assembly-group $(RAW)/kops-ranking-$(KOPS_RUN) --baseline $(KOPS_BASELINE) \
	  --assembly-opcode INC64m,INC32m,DEC32m,OR8mi,AND8mi \
	  --output $(RAW)/kops-rmw-subset-$(KOPS_RUN)
.PHONY: kops-percpu-rmw-controls kops-alternatives-controls kops-alternatives-subset
kops-percpu-rmw-controls:
	PYTHONPATH=$(CURDIR) $(PYTHON) experiments/verifier/2026-11-08-raise-verified/controls.py \
	  --tree $(T) --kops-controls --kops-family percpu_rmw --output $(RAW)/kops-percpu-rmw-controls-$(KOPS_RUN)
kops-alternatives-controls:
	PYTHONPATH=$(CURDIR) $(PYTHON) experiments/verifier/2026-11-08-raise-verified/controls.py \
	  --tree $(T) --kops-controls --kops-family alternatives --output $(RAW)/kops-alternatives-controls-$(KOPS_RUN)
kops-alternatives-subset:
	PYTHONPATH=$(CURDIR) $(PYTHON) experiments/verifier/2026-11-08-raise-verified/controls.py \
	  --tree $(T) --assembly-group $(RAW)/kops-ranking-$(KOPS_RUN) --baseline $(KOPS_BASELINE) \
	  --assembly-opcode '*' \
	  --assembly-requires CLAC,STAC,LFENCE --output $(RAW)/kops-alternatives-subset-$(KOPS_RUN)
.PHONY: kops-literal-controls kops-arch-controls kops-arch-subset
kops-literal-controls:
	PYTHONPATH=$(CURDIR) $(PYTHON) experiments/verifier/2026-11-08-raise-verified/controls.py \
	  --tree $(T) --kops-controls --kops-family literals --output $(RAW)/kops-literal-controls-$(KOPS_RUN)
kops-arch-controls:
	PYTHONPATH=$(CURDIR) $(PYTHON) experiments/verifier/2026-11-08-raise-verified/controls.py \
	  --tree $(T) --kops-controls --kops-family architectural --output $(RAW)/kops-arch-controls-$(KOPS_RUN)
kops-arch-subset:
	PYTHONPATH=$(CURDIR) $(PYTHON) experiments/verifier/2026-11-08-raise-verified/controls.py \
	  --tree $(T) --assembly-group $(RAW)/kops-ranking-$(KOPS_RUN) --baseline $(KOPS_BASELINE) \
	  --assembly-opcode '*' --assembly-requires RDMSR,WRMSR,CPUID,RDTSC,RDTSCP \
	  --output $(RAW)/kops-arch-subset-$(KOPS_RUN)
.PHONY: kops-msr-fault-controls
kops-msr-fault-controls:
	PYTHONPATH=$(CURDIR) $(PYTHON) experiments/verifier/2026-11-08-raise-verified/controls.py \
	  --tree $(T) --kops-controls --kops-family msr_fault --output $(RAW)/kops-msr-fault-controls-$(KOPS_RUN)
.PHONY: kops-flags-controls kops-flags-subset
kops-flags-controls:
	PYTHONPATH=$(CURDIR) $(PYTHON) experiments/verifier/2026-11-08-raise-verified/controls.py \
	  --tree $(T) --kops-controls --kops-family flags --output $(RAW)/kops-flags-controls-$(KOPS_RUN)
kops-flags-subset:
	PYTHONPATH=$(CURDIR) $(PYTHON) experiments/verifier/2026-11-08-raise-verified/controls.py \
	  --tree $(T) --assembly-group $(RAW)/kops-ranking-$(KOPS_RUN) --baseline $(KOPS_BASELINE) \
	  --assembly-opcode '*' --assembly-requires PUSHF64,POPF64 --output $(RAW)/kops-flags-subset-$(KOPS_RUN)
.PHONY: kops-arithmetic-controls kops-arithmetic-subset
kops-arithmetic-controls:
	PYTHONPATH=$(CURDIR) $(PYTHON) experiments/verifier/2026-11-08-raise-verified/controls.py \
	  --tree $(T) --kops-controls --kops-family arithmetic --output $(RAW)/kops-arithmetic-controls-$(KOPS_RUN)
kops-arithmetic-subset:
	PYTHONPATH=$(CURDIR) $(PYTHON) experiments/verifier/2026-11-08-raise-verified/controls.py \
	  --tree $(T) --assembly-group $(RAW)/kops-ranking-$(KOPS_RUN) --baseline $(KOPS_BASELINE) \
	  --assembly-opcode INC64m,INC32m,DEC64m,DEC32m,OR8mi,AND8mi,BTS64mi8,BTR64mi8,BTC64mi8,BTS64mr,BTR64mr,BTC64mr,ADD64mr,ADD32mr,SUB64mr,SUB32mr,ADD64mi8,ADD32mi8,SUB64mi8,SUB32mi8 \
	  --output $(RAW)/kops-arithmetic-subset-$(KOPS_RUN)
.PHONY: kops-port-controls kops-port-subset
kops-port-controls:
	PYTHONPATH=$(CURDIR) $(PYTHON) experiments/verifier/2026-11-08-raise-verified/controls.py \
	  --tree $(T) --kops-controls --kops-family ports --output $(RAW)/kops-port-controls-$(KOPS_RUN)
kops-port-subset:
	PYTHONPATH=$(CURDIR) $(PYTHON) experiments/verifier/2026-11-08-raise-verified/controls.py \
	  --tree $(T) --assembly-group $(RAW)/kops-ranking-$(KOPS_RUN) --baseline $(KOPS_BASELINE) \
	  --assembly-opcode '*' --assembly-requires OUT8rr,OUT8ir,OUT16rr,OUT32rr,IN32rr,IN32ri \
	  --output $(RAW)/kops-port-subset-$(KOPS_RUN)
.PHONY: kops-exchange-controls kops-exchange-subset
kops-exchange-controls:
	PYTHONPATH=$(CURDIR) $(PYTHON) experiments/verifier/2026-11-08-raise-verified/controls.py \
	  --tree $(T) --kops-controls --kops-family exchange --output $(RAW)/kops-exchange-controls-$(KOPS_RUN)
kops-exchange-subset:
	PYTHONPATH=$(CURDIR) $(PYTHON) experiments/verifier/2026-11-08-raise-verified/controls.py \
	  --tree $(T) --assembly-group $(RAW)/kops-ranking-$(KOPS_RUN) --baseline $(KOPS_BASELINE) \
	  --assembly-opcode XCHG64rm,XCHG32rm,XADD64rm,XADD32rm,CMPXCHG64rm,CMPXCHG32rm \
	  --output $(RAW)/kops-exchange-subset-$(KOPS_RUN)
.PHONY: kops-condition-controls
kops-condition-controls:
	PYTHONPATH=$(CURDIR) $(PYTHON) experiments/verifier/2026-11-08-raise-verified/controls.py \
	  --tree $(T) --kops-controls --kops-family conditions --output $(RAW)/kops-condition-controls-$(KOPS_RUN)
