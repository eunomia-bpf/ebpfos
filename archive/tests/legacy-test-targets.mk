# Retired from the root Makefile on 2026-11-19. The active entry is make test;
# pytest.ini and tests/compiler/conftest.py collect all live test formats.
LIT ?= $(PYTHON) -c 'from lit.main import main; main()'
LIT_JOBS ?= 2

.PHONY: test host-test compiler-test kvm-test
test:
	@mkdir -p /workspaces/.agent-state/locks
	+@flock --close /workspaces/.agent-state/locks/make-test.lock $(MAKE) host-test compiler-test

host-test:
	@$(PYTHON) -m pytest

compiler-test:
	@$(LIT) -j$(LIT_JOBS) -v tests/compiler

kvm-test:
	@$(PYTHON) -m pytest --guest --kernel-image="$(KERNEL_IMAGE)" --guest-results="$(RESULTS)/$(RUN_ID)" $(if $(GUEST_CONFIG),--guest-config="$(GUEST_CONFIG)",) runtime/tests tests tools/componentizer/tests tools/aot
