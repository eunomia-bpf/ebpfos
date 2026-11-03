"""Real liveness bitmap code preserves byte ranges without large C frames."""
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]

def definition(text,signature):
    start=text.index(signature);opening=text.index('{',start);depth=1;end=opening+1
    while depth:
        depth+=(text[end]=='{')-(text[end]=='}');end+=1
    return text[start:end]+'\n'
