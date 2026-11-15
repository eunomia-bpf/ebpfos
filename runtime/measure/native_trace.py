"""Read retained stock function traces without retaining all their lines."""
import gzip
import re


def events(path):
    """Stream ordinary tracefs events with integer monotonic timestamps.

    Preserve the source line and event payload: task, timer and IRQ consumers
    can correlate the same trace without guessing a function from samples.
    Stack continuation lines and trace headers remain in the original file.
    """
    pattern = re.compile(
        r'^\s*(?P<comm>.+)-(?P<pid>\d+)\s+(?:\([^)]*\)\s+)?'
        r'\[(?P<cpu>\d+)\]\s+\S+\s+'
        r'(?P<seconds>\d+)\.(?P<fraction>\d+):\s+'
        r'(?P<event>[^: ]+):\s*(?P<detail>.*)$')
    with gzip.open(path, 'rt', encoding='utf-8') as stream:
        for number, line in enumerate(stream, 1):
            found = pattern.match(line)
            if found is None:
                continue
            fields = found.groupdict()
            yield dict(line=number, comm=fields['comm'].strip(),
                       pid=int(fields['pid']), cpu=int(fields['cpu']),
                       monotonic_ns=int(fields['seconds'])*1000000000+
                                    int(fields['fraction'].ljust(9, '0')[:9]),
                       event=fields['event'], detail=fields['detail'])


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
