# AI-generated working draft. The human authors must rewrite the text before submission.
main.pdf: main.tex numbers.tex references.bib usenix-2020-09.sty $(wildcard sections/*.tex)
	pdflatex -interaction=nonstopmode main.tex
	bibtex main
	pdflatex -interaction=nonstopmode main.tex
	pdflatex -interaction=nonstopmode main.tex

clean:
	rm -f main.aux main.bbl main.blg main.log main.out main.pdf

.PHONY: clean
