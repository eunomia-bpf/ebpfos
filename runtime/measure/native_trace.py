"""Read retained stock function traces without retaining all their lines."""
import gzip
import re


def body_entries(path, aliases):
    """Yield the recorded provider for each exact, known body alias."""
    with gzip.open(path, 'rt', encoding='utf-8') as stream:
        for line in stream:
            if line.startswith('#') or ': ' not in line:
                continue
            event = line.split(': ', 1)[1].split(' <-', 1)[0].strip()
            if event in aliases:
                yield aliases[event]


def body_counts(path, aliases):
    count, bodies = 0, set()
    for provider in body_entries(path, aliases):
        count += 1
        bodies.add(provider)
    return count, bodies


def buffer_counts(path):
    """Yield every retained/written header, including appended windows."""
    pattern = re.compile(r'entries-in-buffer/entries-written: (\d+)/(\d+)')
    with gzip.open(path, 'rt', encoding='utf-8') as stream:
        for line in stream:
            for match in pattern.finditer(line):
                yield tuple(map(int, match.groups()))
