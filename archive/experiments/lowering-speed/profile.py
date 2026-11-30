"""Aggregate sampler.c profiles: self and inclusive samples per function.

usage: python3 archive/experiments/lowering-speed/profile.py [--top N] [--lines] PROFILE...
Frames are symbolized with llvm-symbolizer-18, inlined frames included when
the plugin carries debug information. Inclusive counts a function once per
sample however often it recurses.
"""
import argparse
import collections
import subprocess


def symbolize(addresses):
    """(module, offset) -> list of (function, location), innermost first."""
    by_module = collections.defaultdict(set)
    for module, offset in addresses:
        by_module[module].add(offset)
    table = {}
    for module, offsets in by_module.items():
        offsets = sorted(offsets)
        if module == '?':
            for offset in offsets:
                table[module, offset] = [('?', '?')]
            continue
        text = subprocess.run(['llvm-symbolizer-18', '--obj='+module, '--inlining', '--demangle'],
                              input=''.join('0x%x\n' % offset for offset in offsets),
                              capture_output=True, text=True).stdout
        blocks = text.split('\n\n')
        name = module.rsplit('/', 1)[-1]
        for offset in offsets:
            table[module, offset] = [(name+'+0x%x' % offset, '?')]
        for offset, block in zip(offsets, blocks):
            lines = [line for line in block.strip('\n').split('\n') if line]
            frames = [(lines[i], lines[i+1] if i+1 < len(lines) else '?')
                      for i in range(0, len(lines), 2)]
            table[module, offset] = [(f if f != '??' else name+'+0x%x' % offset, l)
                                     for f, l in frames] or [(name, '?')]
    return table


def short(name, width=150):
    return name if len(name) <= width else name[:width-3]+'...'


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('profiles', nargs='+')
    parser.add_argument('--top', type=int, default=40)
    parser.add_argument('--lines', action='store_true', help='also rank innermost source lines')
    parser.add_argument('--under', help='only samples whose stack contains this function substring')
    parser.add_argument('--callers', help='rank the callers of the outermost frame matching this substring')
    args = parser.parse_args()
    samples = []
    for path in args.profiles:
        for line in open(path):
            words = line.split()
            # The handler and the signal trampoline come first; the next frame
            # is the interrupted instruction itself, every later one a return
            # address, whose call is one byte earlier.
            start = next((index+2 for index, word in enumerate(words)
                          if word.rpartition('+')[0].endswith('sampler.so')), 0)
            frames = []
            for index, word in enumerate(words[start:]):
                module, _, offset = word.rpartition('+')
                frames.append((module, int(offset, 16) - (1 if index else 0)))
            if frames:
                samples.append(frames)
    table = symbolize({frame for sample in samples for frame in sample})
    own = collections.Counter()
    inclusive = collections.Counter()
    lines = collections.Counter()
    callers = collections.Counter()
    total = 0
    for sample in samples:
        expanded = [entry for frame in sample for entry in table[frame]]
        if not expanded:
            continue
        if args.under and not any(args.under in name for name, _ in expanded):
            continue
        total += 1
        own[expanded[0][0]] += 1
        lines[expanded[0][1]] += 1
        for name in {name for name, _ in expanded}:
            inclusive[name] += 1
        if args.callers:
            matches = [index for index, (name, _) in enumerate(expanded) if args.callers in name]
            if matches and matches[-1]+1 < len(expanded):
                callers[expanded[matches[-1]+1][0]] += 1
    print('samples', total)
    print('== self')
    for name, count in own.most_common(args.top):
        print('%6d %5.1f%% %s' % (count, 100*count/total, short(name)))
    print('== inclusive')
    for name, count in inclusive.most_common(args.top):
        print('%6d %5.1f%% %s' % (count, 100*count/total, short(name)))
    if args.callers:
        print('== callers of', args.callers)
        for name, count in callers.most_common(args.top):
            print('%6d %5.1f%% %s' % (count, 100*count/total, short(name)))
    if args.lines:
        print('== self lines')
        for name, count in lines.most_common(args.top):
            print('%6d %5.1f%% %s' % (count, 100*count/total, short(name)))


if __name__ == '__main__':
    main()
