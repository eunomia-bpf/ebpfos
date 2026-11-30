"""Split one verifier refusal family by the state of the operand it refuses.

A family such as "math between <type> pointer and register with unbounded min
value" names one diagnostic but several mechanisms: the scalar operand is an
unknown word out of a 64-bit load, a value whose signed minimum a shift
dropped, or a plain unknown scalar. The repair differs per mechanism, so the
family is counted by mechanism before any of it is relaxed.

Reads the retained census (`verifications.json` per batch) and writes
`<output>.csv` and `<output>.md`. Nothing in the census is written.
"""
import argparse
import collections
import json
import re
from pathlib import Path

INSN = re.compile(r'^(\d+):\s+\(([0-9a-f]{2})\)\s*(r\d+)\s*'
                  r'([+\-*/%&|^]?=\s*r\d+)')
PHRASE = re.compile(r'math between (\S+) pointer')


def family_rows(census, phrase):
    for path in sorted(Path(census).glob('batch-*/objects/verifications.json')):
        for row in json.loads(path.read_text()):
            if phrase in (row.get('first_diagnostic') or ''):
                yield path.parent.parent.name, row


def last_state(text, register):
    """The verifier's last printed state of a register, at or before the refusal.

    It prints only the registers an instruction changed, so the operand that
    the failing instruction does not touch keeps the state of an earlier line.
    """
    hits = re.findall(r'\bR' + register[1:] + r'=([^\s;]+)', text)
    return hits[-1] if hits else None


def mechanism(row):
    text = row.get('diagnostic') or ''
    lines = [line for line in text.split('\n') if line.strip()]
    last = None
    for line in lines:
        match = INSN.match(line)
        if match:
            last = match
    if last is None:
        return 'no-instruction', '', ''
    opcode, dst = last.group(2), last.group(3)
    src = re.search(r'(r\d+)$', last.group(4)).group(1)
    # The scalar operand is whichever of the two the log printed as one.
    scalars = {reg: value for reg in (dst, src)
               for value in [last_state(text, reg)] if value and value.startswith('scalar')}
    word = re.search(PHRASE, text)
    ptr = word.group(1) if word else ''
    if not scalars:
        kind = 'state-not-printed'
    else:
        value = next(iter(scalars.values()))
        if value == 'scalar()':
            kind = 'unknown word'
        elif 'smax=' in value and 'smin=' not in value:
            kind = 'signed minimum dropped'
        else:
            kind = 'other scalar'
    op = {'0f': 'add', '1f': 'sub'}.get(opcode, 'op' + opcode)
    return kind, op, ptr


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--census', type=Path, required=True)
    parser.add_argument('--phrase', default='math between ')
    parser.add_argument('--family',
                        help='the family text the table names, when --phrase '
                             'is only a prefix (defaults to the phrase)')
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    counts = collections.Counter()
    examples = collections.defaultdict(list)
    for batch, row in family_rows(args.census, args.phrase):
        kind, op, ptr = mechanism(row)
        key = (kind, op, ptr if ptr in ('percpu_ptr_', 'percpu_untrusted_ptr_or_null_') else '')
        counts[key] += 1
        if len(examples[key]) < 3:
            examples[key].append(row['function'])
    rows = sorted(counts.items(), key=lambda item: -item[1])
    args.output.with_suffix('.csv').write_text(
        'mechanism,operation,pointer_class,definitions,examples\n' + ''.join(
            '%s,%s,%s,%d,%s\n' % (k[0], k[1], k[2], n, '; '.join(examples[k]))
            for k, n in rows))
    total = sum(counts.values())
    family = args.family or args.phrase.strip()
    text = ['# One refusal family split by mechanism', '',
            'Family: `%s`. Definitions: %d. Each definition is counted once, by '
            'the state of the operand the verifier refused.' % (family, total),
            '', '| Mechanism | Operation | Pointer class | Definitions | Examples |',
            '|---|---|---|---:|---|']
    mechanisms = collections.Counter()
    for (kind, op, ptr), n in rows:
        mechanisms[kind] += n
        text.append('| %s | %s | %s | %d | %s |'
                    % (kind, op, ptr or '(any)', n, '; '.join(examples[(kind, op, ptr)])))
    args.output.with_suffix('.md').write_text('\n'.join(text) + '\n')
    print(json.dumps(dict(definitions=total,
                          mechanisms=dict(mechanisms))), flush=True)


if __name__ == '__main__':
    main()
