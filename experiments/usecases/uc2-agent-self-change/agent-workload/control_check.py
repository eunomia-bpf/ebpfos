"""After an E7 --prepare-only of an unmodified function: does the original keep all its
option B tags as a changed version? Prints the function, the number of tagged
dereference coordinates of the original in the image (--source-invariants) and of the
same code as a version (--source-invariants-from its facts). Equal numbers: the
unchanged source verifies under the version rule, so refusing a change means something.
usage: python3 control_check.py TREE FUNCTION
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

tree, function = Path(sys.argv[1]), sys.argv[2]
work = tree/'inputs/usecases/e7'


def coordinates(path):
    text = subprocess.run(['strings', '-a', str(path)], capture_output=True, text=True).stdout
    total = 0
    for line in text.splitlines():
        if line.startswith('source:unchecked:'):
            total += sum(len(part.split('|')[1].split(',')) for part in line[len('source:unchecked:'):].split(';'))
    return total


def load_bc(folder):
    names = json.loads((folder/'entries.json').read_text())
    return folder/Path(names[0]['object']).parent.name/'load.bc'


codegen = str(tree/'compiler/bpf-codegen')
flags = ['-mtriple=bpf', '-mcpu=v4', '-filetype=obj']
with tempfile.TemporaryDirectory(dir='/var/tmp') as scratch:
    scratch = Path(scratch)
    facts = scratch/'facts.json'
    subprocess.run([codegen, *flags, '--source-invariants', '--source-invariant-facts='+str(facts),
                    str(load_bc(work/'original/prepared')), '-o', str(scratch/'own.o')],
                   capture_output=True)
    subprocess.run([codegen, *flags, '--source-invariants-from='+str(facts),
                    str(load_bc(work/'prepared')), '-o', str(scratch/'version.o')], capture_output=True)
    own, version = coordinates(scratch/'own.o'), coordinates(scratch/'version.o')
    print(json.dumps(dict(function=function, own=own, version=version, same=own == version,
                          facts=json.loads(facts.read_text())['functions'].get(function))))
