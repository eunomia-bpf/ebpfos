# Prefer the normal PATH installation; the workspace fallback is optional.
ELAN_HOME ?= $(if $(wildcard /workspaces/elan/settings.toml),/workspaces/elan,$(HOME)/.elan)
LAKE ?= $(if $(wildcard $(ELAN_HOME)/bin/lake),$(ELAN_HOME)/bin/lake,lake)
export ELAN_HOME
.DEFAULT_GOAL := check
.PHONY: check formal
check formal:
	$(LAKE) build --wfail
