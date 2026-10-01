.PHONY: all clean

all: main.pdf

main.pdf: main.tex background.tex model.tex componentizer.tex implementation.tex evaluation.tex related.tex limitations.tex
	pdflatex -interaction=nonstopmode -halt-on-error main.tex
	pdflatex -interaction=nonstopmode -halt-on-error main.tex

clean:
	rm -f main.aux main.log main.out main.pdf
