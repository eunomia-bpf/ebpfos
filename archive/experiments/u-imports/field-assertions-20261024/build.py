"""Build the source query against an explicit, coherent componentizer snapshot."""
import argparse
import json
from pathlib import Path
import shlex
import subprocess

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--snapshot', type=Path, required=True)
parser.add_argument('--out', type=Path, required=True)
parser.add_argument('--log', type=Path, required=True)
args = parser.parse_args()
snapshot = args.snapshot.resolve()
source = (snapshot / 'idioms/field_write_table.cpp').read_text()
marker = 'int main(int argc,char **argv) {'
assert source.count(marker) == 1
(snapshot / 'idioms/field_write_source.h').write_text(source.partition(marker)[0])
root = Path(__file__).resolve().parents[3]
llvm = shlex.split(subprocess.check_output(['llvm-config-18', '--cxxflags', '--ldflags', '--system-libs', '--libs', 'all'], text=True))
command = ['clang++-18', '-O2', str(Path(__file__).with_name('probe.cpp')), *llvm, '-std=c++17',
           '-I', str(snapshot.parent), '-I', str(root / 'kernel/tools/lib'), '-I', str(root / 'kernel/tools/include'),
           '/workspaces/canonical/20261006-2d3e88d9f/libbpf-current-cc0b.a', '-lelf', '-lz', '-lzstd', '-o', str(args.out.resolve())]
result = subprocess.run(command, capture_output=True)
args.log.write_bytes(result.stdout + result.stderr)
args.log.with_suffix('.json').write_text(json.dumps(dict(argv=command, rc=result.returncode), indent=2))
result.check_returncode()
