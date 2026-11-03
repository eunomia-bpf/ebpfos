TECTONIC ?= tectonic
.PHONY: all clean
all: main.pdf

main.pdf: $(wildcard *.tex) references.bib usenix-2020-09.sty
	@if command -v "$(TECTONIC)" >/dev/null 2>&1; then \
	  "$(TECTONIC)" --keep-logs --keep-intermediates main.tex; \
	else \
	  pdflatex -interaction=nonstopmode -halt-on-error main.tex && \
	  bibtex main && \
	  pdflatex -interaction=nonstopmode -halt-on-error main.tex && \
	  pdflatex -interaction=nonstopmode -halt-on-error main.tex; \
	fi

clean:
	rm -f main.aux main.bbl main.blg main.log main.out main.pdf
