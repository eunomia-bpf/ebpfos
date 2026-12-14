# Run from the repository root with the development environment active.
CLANG ?= clang-18
EBPFOS ?= ebpfos
PYTHON ?= python3

catalogs := $(wildcard examples/*/catalog.json)
standalone := examples/hello/syscall.c examples/mmap-min-addr/component.c examples/pg-wakeup/component.c

.PHONY: smoke cli $(catalogs) $(standalone)
smoke: cli $(catalogs) $(standalone)

cli:
	$(EBPFOS) component build --help
	$(PYTHON) -m pytest -q -p no:tools.eval.function_receipts runtime/tests/test_cli.py \
		runtime/tests/test_examples.py::test_documented_commands_and_inputs

$(catalogs):
	$(EBPFOS) list --catalog $@ > /dev/null

$(standalone):
	$(CLANG) -target bpf -O1 -g -c $@ -o /dev/null
