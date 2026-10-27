"""Compare old CLI help and shell compiler arguments with the shared driver.

The compiler argument checks use a recording compiler, not a real build.
"""
import argparse
import csv
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[3]
BOOTSTRAP = '''import sys
from pathlib import Path
original, retained = sys.argv[1:3]
sys.argv = [original, *sys.argv[3:]]
sys.path[0] = str(Path(original).parent)
exec(compile(Path(retained).read_text(), original, 'exec'), {'__name__':'__main__','__file__':original})
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--before', required=True, type=Path)
    parser.add_argument('--area', required=True)
    parser.add_argument('--out', required=True, type=Path)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    entries = json.loads((ROOT/'tools/componentizer'/args.area/'commands.json').read_text())
    rows, raw = [], []
    with tempfile.TemporaryDirectory(prefix='orgc-commands-', dir='/var/tmp') as directory:
        work = Path(directory)
        shim = work/'bin'; shim.mkdir()
        compiler = shim/'compiler'
        compiler.write_text('#!'+sys.executable+'''\nimport json,os,sys
with open(os.environ['ORGC_TRACE'],'a') as out:out.write(json.dumps([os.path.basename(sys.argv[0]),*sys.argv[1:]])+'\\n')
''')
        compiler.chmod(0o755)
        for name in ('clang++', 'clang++-18', 'clang', 'clang-18', 'gcc', 'cc'):
            (shim/name).symlink_to(compiler)
        shell = shim/'sh'
        shell.write_text('#!'+sys.executable+'''\nimport os,sys
from pathlib import Path
args=sys.argv[1:]
if args and args[0]!='-c':
 source=Path(args[0]);before=Path(os.environ['ORGC_BEFORE'])
 try:retained=before/source.relative_to(os.environ['ORGC_ROOT'])
 except ValueError:retained=Path('/nonexistent')
 if retained.is_file():args=['-c',retained.read_text(),*args]
os.execv('/bin/sh',['sh',*args])
''')
        shell.chmod(0o755)
        environment = dict(os.environ, PATH=str(shim)+os.pathsep+os.environ['PATH'],
                           ORGC_TRACE=str(work/'trace'), ORGC_BEFORE=str(args.before), ORGC_ROOT=str(ROOT))
        for operation, entry in entries.items():
            if entry['kind'] == 'binary':
                continue
            source = (ROOT/'tools/componentizer'/args.area/entry['source']).absolute()
            # Normalize '..' while preserving the original script's location.
            source = Path(os.path.normpath(source))
            retained = args.before/source.relative_to(ROOT)
            driver = [sys.executable, str(ROOT/'tools/compiler.py'), args.area.replace('_','-'), operation]
            if entry['kind'] == 'python':
                old = subprocess.run([sys.executable, '-c', BOOTSTRAP, str(source), str(retained), '--help'],
                                     cwd=ROOT, capture_output=True, text=True)
                new = subprocess.run([*driver, '--help'], cwd=ROOT, capture_output=True, text=True)
                def normalized(result):
                    stdout = result.stdout.replace(source.name, '<command>').replace('compiler.py', '<command>')
                    # Tracebacks necessarily gain dispatch frames; compare the actual exception.
                    stderr = result.stderr.splitlines()[-1:] if result.returncode else result.stderr.splitlines()
                    return result.returncode, ' '.join(stdout.split()), stderr
                identical = normalized(old) == normalized(new)
                kind = 'cli_help'
            elif operation.startswith('build'):
                output = work/'output with spaces'
                output.mkdir(exist_ok=True)
                arguments = [str(output), '/lib/x86_64-linux-gnu/libbpf.so.1']
                trace = work/'trace'
                trace.unlink(missing_ok=True)
                old = subprocess.run([entry['shell'], '-c', retained.read_text(), str(source), *arguments],
                                     cwd=ROOT, env=environment, capture_output=True, text=True)
                before = trace.read_text() if trace.exists() else ''
                trace.unlink(missing_ok=True)
                new = subprocess.run([*driver, *arguments], cwd=ROOT, env=environment,
                                     capture_output=True, text=True)
                after = trace.read_text() if trace.exists() else ''
                identical = (old.returncode, old.stdout, before) == (new.returncode, new.stdout, after) and old.returncode == 0 and bool(before)
                kind = 'compiler_arguments'
                raw.append(dict(command=operation, before_arguments=before, after_arguments=after))
            else:
                # Guest capture and image-ID reading need their real image inputs.
                old = subprocess.run([entry['shell'], '-n', str(retained)], capture_output=True, text=True)
                new = subprocess.run([entry['shell'], '-n', str(source)], capture_output=True, text=True)
                identical = old.returncode == new.returncode == 0
                kind = 'shell_syntax'
            rows.append(dict(area=args.area, command=operation, check=kind, before_rc=old.returncode,
                             after_rc=new.returncode, identical=int(identical)))
            raw.append(dict(command=operation, before_stdout=old.stdout, before_stderr=old.stderr,
                            after_stdout=new.stdout, after_stderr=new.stderr))
            if not identical:
                print('CHANGED', args.area, operation, old.returncode, new.returncode, file=sys.stderr)
        (args.out/'commands.json').write_text(json.dumps(raw, indent=2))
    with (args.out/'commands.csv').open('w') as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0], lineterminator='\n')
        writer.writeheader(); writer.writerows(rows)
    if not all(row['identical'] for row in rows):
        raise SystemExit(1)
    print(f'{args.area}: {len(rows)} command comparisons pass')


if __name__ == '__main__':
    main()
