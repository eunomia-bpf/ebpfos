#!/usr/bin/env python3
"""Rebuild a header's compiler consumers from retained commands and source trees.

Unchanged tools remain the archived binaries. The two source trees are inputs;
this controller never rewrites source or changes the recorded compiler flags.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import gzip
import json
from pathlib import Path
import re
import subprocess
import time


def includes(path, needle, seen):
    path = path.resolve()
    if path == needle: return True
    if path in seen or not path.is_file(): return False
    seen.add(path)
    return any(includes(path.parent/name, needle, seen) for name in re.findall(
        r'^\s*#\s*include\s*"([^"]+)"', path.read_text(errors='replace'), re.M))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', type=Path, required=True)
    parser.add_argument('--raw', type=Path, required=True)
    args = parser.parse_args(); config = json.loads(args.config.read_text())
    args.raw.mkdir(parents=True, exist_ok=True)
    before = Path(config['source_before']).resolve(); needle = before/config['header']
    selected = []
    for path in sorted(Path(config['commands']).glob('*.gz')):
        saved = json.loads(gzip.decompress(path.read_bytes()).split(b'\n', 1)[0])
        argv = saved.get('argv', [])
        sources = [before/Path(value).relative_to(config['original_root']) for value in argv
                   if value.startswith(config['original_root']+'/tools/') and value.endswith(('.c', '.cpp'))]
        if any(includes(source, needle, set()) for source in sources): selected.append((path, argv))
    (args.raw/'selected-tools.json').write_text(json.dumps([str(path) for path,_ in selected], indent=2)+'\n')

    def build(item):
        mode, source, folder, path, argv = item
        source, folder = Path(source).resolve(), Path(folder).resolve()
        name = Path(argv[argv.index('-o')+1]).name
        actual = [str(source/Path(value).relative_to(config['original_root']))
                  if value.startswith(config['original_root']+'/tools/') else value for value in argv]
        actual[actual.index('-o')+1] = str(folder/name)
        memory = subprocess.check_output(['free', '-g'], text=True)
        (args.raw/(mode+'-'+name+'-memory.txt')).write_text(memory)
        if int(memory.splitlines()[1].split()[-1]) < 6: raise RuntimeError('insufficient available memory')
        start = time.time(); result = subprocess.run(actual, stdin=subprocess.DEVNULL, capture_output=True)
        record = dict(mode=mode, tool=name, argv=actual, rc=result.returncode, seconds=time.time()-start)
        (args.raw/(mode+'-'+name+'.log.gz')).write_bytes(gzip.compress(
            json.dumps(record).encode()+b'\n'+result.stdout+result.stderr))
        result.check_returncode()
        (args.raw/(mode+'-'+name+'.gz')).write_bytes(gzip.compress((folder/name).read_bytes()))
        print(mode, name, 'rebuilt', flush=True)
        return record

    jobs = [(mode, config['source_'+mode], config['compiler_'+mode], path, argv)
            for mode in config.get('modes', ['before', 'after']) for path,argv in selected]
    with ThreadPoolExecutor(max_workers=config.get('jobs', 2)) as pool:
        results = list(pool.map(build, jobs))
    (args.raw/'complete.json').write_text(json.dumps(results, indent=2)+'\n')


if __name__ == '__main__':
    main()
