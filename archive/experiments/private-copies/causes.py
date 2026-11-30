"""Why each private copy in the census was copied (tools/aot/source_imports.h).

usage: python3 archive/experiments/private-copies/causes.py --tree TREE --tool module_facts
           --work DIR [--jobs N] [--units LIST]
A copy is a function defined in a unit's packaged module (inputs/prepared/U/
load.bc) and absent from that unit's own lowered.bc. Its cause is read from
the declaration that imported it: the unit's own lowered.bc, else the
lowered.bc of another copy's unit. linkSourceImports copies a declaration when
its name is absent from the Native callable symbols, or when privateABI holds
(a calling convention other than C, or ebpfos.asm.register-abi). For copies of
callable Native functions the script also records where the convention came
from (the unit's source.bc, extracted from the Native linked IR, against its
lowered.bc) and the Native definition's facts (module_facts native).
Writes WORK/copies.tsv (one row per copy) and prints the counts; with
--summary DIR also writes DIR/cause-counts.csv and, per copied callable
function whose declaration had fastcc, DIR/fastcc-functions.csv.
"""
import argparse
import collections
import json
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

CC = {'0': 'c', '8': 'fastcc', '9': 'coldcc'}


def essential(name):
    return name.split('.', 1)[0]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--tree', type=Path, required=True)
    parser.add_argument('--tool', type=Path, required=True)
    parser.add_argument('--work', type=Path, required=True)
    parser.add_argument('--jobs', type=int, default=8)
    parser.add_argument('--units', type=Path, help='only these unit names (one per line)')
    parser.add_argument('--summary', type=Path)
    args = parser.parse_args()
    tree, work = args.tree, args.work
    work.mkdir(parents=True, exist_ok=True)
    index = json.loads((tree/'src/index.json').read_text())
    unit_function = {row['name']: row['function'] for row in index}
    function_unit = {}
    for row in index:
        function_unit.setdefault(row['function'], row['name'])
    names = (args.units.read_text().split() if args.units else
             sorted(path.name for path in (tree/'inputs/prepared').iterdir()
                    if (path/'load.bc').is_file()))
    shards = [names[i::args.jobs] for i in range(args.jobs)]

    def facts(position):
        listing = work/f'units-{position}.list'
        listing.write_text(''.join(str(tree/'units'/name)+'\n' for name in shards[position]))
        output = work/f'units-{position}.tsv'
        with open(output, 'w') as stream:
            subprocess.run([str(args.tool), 'units', str(listing)], stdout=stream, check=True)
        return output

    native_facts = work/'native.tsv'
    with ThreadPoolExecutor(args.jobs+1) as pool:
        native_job = None
        if not native_facts.is_file():
            def run_native():
                with open(native_facts, 'w') as stream:
                    subprocess.run([str(args.tool), 'native', str(tree/'inputs/linked-ir.bc'),
                                    str(tree/'inputs/linked-ir.preopt.bc')], stdout=stream, check=True)
            native_job = pool.submit(run_native)
        outputs = list(pool.map(facts, range(args.jobs)))
        if native_job:
            native_job.result()

    functions = collections.defaultdict(dict)   # unit -> file -> name -> (def, cc, regabi, section)
    for output in outputs:
        for line in open(output):
            unit, file, name, defined, cc, regabi, section = line.rstrip('\n').split('\t')
            functions[unit].setdefault(file, {})[name] = (defined == '1', cc, regabi == '1', section)
    native = set((tree/'inputs/native-callable-symbols.txt').read_text().split())
    roles = {entry['symbol']: entry for entry in
             json.loads((tree/'raw/native-entry-roles.log').read_text())['entries']}
    linked = {}
    for line in open(native_facts):
        name, linkage, cc, same, signature = line.rstrip('\n').split('\t')
        linked[name] = (linkage, CC.get(cc, cc), same, signature == '1')

    rows = []
    for unit in names:
        files = functions.get(unit, {})
        lowered, load = files.get('lowered.bc', {}), files.get('load.bc', {})
        own = {name for name, fact in lowered.items() if fact[0]}
        copies = sorted(name for name, fact in load.items() if fact[0] and name not in own and
                        name != unit_function.get(unit))
        providers = [unit] + [function_unit.get(name) or function_unit.get(essential(name)) for name in copies]
        for copy in copies:
            declarer, declaration = None, None
            for provider in providers:
                if not provider:
                    continue
                fact = functions.get(provider, {}).get('lowered.bc', {}).get(copy)
                if fact and not fact[0]:
                    declarer, declaration = provider, fact
                    break
            base = copy if copy in native else essential(copy)
            in_native = copy in native
            if declaration is None:
                cause = 'undeclared'
            elif declaration[2]:
                cause = 'register-abi'
            elif declaration[1] != '0':
                cause = 'cc-'+CC.get(declaration[1], declaration[1])
            elif not in_native:
                cause = 'absent' if essential(copy) not in native else 'suffix-name'
            else:
                cause = 'other'
            source_cc = ''
            if declarer:
                fact = functions.get(declarer, {}).get('source.bc', {}).get(copy)
                source_cc = CC.get(fact[1], fact[1]) if fact else 'c'
            native_fact = linked.get(base, ('', '', '', False))
            role = roles.get(base, {})
            rows.append(dict(unit=unit, copy=copy, base=base, callable=int(base in native),
                             in_native_name=int(in_native), cause=cause, declarer=declarer or '',
                             source_cc=source_cc, linked_linkage=native_fact[0],
                             linked_cc=native_fact[1], preopt_type=native_fact[2],
                             source_signature=int(native_fact[3]),
                             entry_kind=role.get('entry_kind', ''),
                             private_to_holders=int(bool(role.get('private_to_holders')))))
    with open(work/'copies.tsv', 'w') as stream:
        stream.write('\t'.join(rows[0])+'\n')
        for row in rows:
            stream.write('\t'.join(str(value) for value in row.values())+'\n')
    callable_rows = [row for row in rows if row['callable']]
    print('units', len(names), 'copies', len(rows), 'distinct', len({row['base'] for row in rows}))
    print('copies of callable Native functions', len(callable_rows),
          'distinct', len({row['base'] for row in callable_rows}))
    for label, selected in (('all', rows), ('callable', callable_rows)):
        print(label, 'by cause', collections.Counter(row['cause'] for row in selected).most_common())
    fast = [row for row in callable_rows if row['cause'] == 'cc-fastcc']
    print('callable fastcc: source.bc convention', collections.Counter(row['source_cc'] for row in fast).most_common())
    print('callable fastcc: Native linked IR convention', collections.Counter(row['linked_cc'] for row in fast).most_common())
    print('callable fastcc: type against pre-optimization IR',
          collections.Counter(row['preopt_type'] for row in fast).most_common())
    print('callable fastcc: source C signature holds',
          collections.Counter(row['source_signature'] for row in fast).most_common(),
          'distinct functions', collections.Counter(
              signature for signature, _ in {(row['source_signature'], row['base']) for row in fast}).most_common())
    print('callable fastcc: entry kind', collections.Counter(row['entry_kind'] for row in fast).most_common())
    if args.summary:
        args.summary.mkdir(parents=True, exist_ok=True)
        with open(args.summary/'cause-counts.csv', 'w') as stream:
            stream.write('callable,cause,copies,functions\n')
            for (callable_, cause), count in sorted(collections.Counter(
                    (row['callable'], row['cause']) for row in rows).items()):
                functions = len({row['base'] for row in rows
                                 if row['callable'] == callable_ and row['cause'] == cause})
                stream.write(f'{callable_},{cause},{count},{functions}\n')
        per = collections.defaultdict(list)
        for row in fast:
            per[row['base']].append(row)
        with open(args.summary/'fastcc-functions.csv', 'w') as stream:
            stream.write('function,copies,source_cc,linked_cc,preopt_type,source_signature,entry_kind\n')
            for base, group in sorted(per.items()):
                first = group[0]
                stream.write(','.join([base, str(len(group)), first['source_cc'], first['linked_cc'],
                                       first['preopt_type'], str(first['source_signature']),
                                       first['entry_kind']])+'\n')


if __name__ == '__main__':
    main()
