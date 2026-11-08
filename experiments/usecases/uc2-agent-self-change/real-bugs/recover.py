"""Recover historical source objects for the retained 103-pair manifest.

This is input recovery only. It neither compiles nor loads either version.
Historical parent/fix files are not the lost patch-projected configured IR.
Run under the owning persistent tree lock, through the existing job queue.
"""
import argparse
import csv
import gzip
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[4]
HERE = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tree', type=Path, required=True)
    args = parser.parse_args()
    output = args.tree.resolve()/'inputs/real-fixes'
    output.mkdir(parents=True, exist_ok=True)
    pairs = list(csv.DictReader((HERE/'pairs.csv').open()))
    commits = list(dict.fromkeys(row['commit'] for row in pairs))
    commands = []

    def git(*arguments):
        command = ['git', '-C', str(ROOT/'kernel'), *arguments]
        result = subprocess.run(command, capture_output=True)
        commands.append(dict(argv=command, returncode=result.returncode,
                             stderr=result.stderr.decode(errors='replace')))
        (output/'commands.json.gz').write_bytes(gzip.compress(
            json.dumps(commands, indent=2).encode(), mtime=0))
        return result

    missing = [commit for commit in commits
               if git('cat-file', '-e', commit+'^{commit}').returncode]
    if missing:
        # Fetch objects into the existing kernel repository without changing
        # its branch, index, working source or recorded submodule pointer.
        result = git('fetch', '--no-tags', '--no-write-fetch-head', '--depth=2',
                     'origin', *missing)
        print('historical object fetch returncode', result.returncode, flush=True)
    sources, recovered = {}, []
    for commit in commits:
        folder = output/commit
        folder.mkdir(exist_ok=True)
        parent = git('rev-parse', commit+'^')
        if parent.returncode:
            sources[commit] = dict(status='unavailable', reason=parent.stderr.decode(errors='replace'))
            continue
        parent = parent.stdout.decode().strip()
        patch = git('diff', '--binary', parent, commit)
        names = git('diff', '--name-only', '-z', parent, commit)
        if patch.returncode or names.returncode:
            sources[commit] = dict(status='unavailable', reason='git diff failed')
            continue
        (folder/'change.patch.gz').write_bytes(gzip.compress(patch.stdout, mtime=0))
        files = []
        for encoded in names.stdout.split(bytes([0])):
            if not encoded:
                continue
            name = encoded.decode()
            versions = {}
            for label, revision in [('old', parent), ('new', commit)]:
                result = git('show', revision+':'+name)
                if result.returncode:
                    versions[label] = dict(status='absent', returncode=result.returncode)
                    continue
                target = folder/label/(name+'.gz')
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(gzip.compress(result.stdout, mtime=0))
                versions[label] = dict(status='recovered', file=str(target), bytes=len(result.stdout))
            files.append(dict(path=name, **versions))
        sources[commit] = dict(status='recovered', parent=parent, files=files)
        print('recovered', commit, len(files), 'changed paths', flush=True)
    for pair in pairs:
        source = sources[pair['commit']]
        recovered.append(dict(pair=int(pair['pair']), commit=pair['commit'],
            function=pair['function'], bug_kind=pair['bug_kind'],
            historical_source_status=source['status'],
            historical_parent=source.get('parent'),
            archived_source_applicability=pair['source_applicability'],
            archived_source_footprint_complete=pair['source_footprint_complete'],
            archived_root_directly_changed=pair['root_directly_changed']))
    result = dict(input_kind='historical parent/fix changed files from git',
        archived_configured_IR_recovered=False, pairs=recovered, commits=sources,
        function_pairs=len(pairs), recovered_function_pairs=sum(
            row['historical_source_status']=='recovered' for row in recovered),
        limits='No compile, static-admission, bug-catch, binding or execution result. '
               'Changed files do not supply configured headers, selected holder '
               'roots outside the patch, or the lost archived projection.')
    (output/'recovery.json').write_text(json.dumps(result, indent=2)+chr(10))
    print(json.dumps({key:result[key] for key in
        ['function_pairs','recovered_function_pairs','archived_configured_IR_recovered']}))


if __name__ == '__main__':
    main()
