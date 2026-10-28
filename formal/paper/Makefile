TECTONIC ?= tectonic
OUT ?= /var/tmp/formal-paper
.PHONY: all
all:
	mkdir -p "$(OUT)"
	@build=$$(mktemp -d "$(OUT)/build.XXXXXX"); \
	$(TECTONIC) --keep-intermediates --keep-logs --outdir "$$build" main.tex && \
	cp "$$build/main.pdf" "$(OUT)/main.pdf"
