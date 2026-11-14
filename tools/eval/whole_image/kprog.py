"""Install the operator-selected, unmodified kprog tool from GitHub archives.

Each immediate source directory is an archive of the tree object selected by
the pinned commit. This avoids transferring the upstream historical results
directory (over seven GB), without changing any tool source. Root-level files
come from the same commit's raw HTTPS endpoint. Nothing builds in this prefix.
"""
import argparse
import copy
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import shutil
import subprocess
import tarfile
import urllib.request


REPOSITORY = 'eunomia-bpf/bpf-benchmark'
COMMIT = '1c76020b9c6a12b4fd6a5e4fa75ef23ebf34d722'
API = 'https://api.github.com/repos/' + REPOSITORY
RAW = 'https://raw.githubusercontent.com/' + REPOSITORY + '/' + COMMIT
PREFIX = Path('/workspaces/store/tools') / ('kprog-' + COMMIT)


def read_json(url):
    with urllib.request.urlopen(url) as response:
        return json.load(response)


def sources():
    commit = read_json(API + '/git/commits/' + COMMIT)
    root = read_json(API + '/git/trees/' + commit['tree']['sha'])['tree']
    kprog = next(item for item in root if item['path'] == 'kprog')
    entries = read_json(API + '/git/trees/' + kprog['sha'])['tree']
    result = []
    for entry in entries:
        if entry['path'] == 'results':
            continue  # Upstream measurements are not dependencies of this tool.
        relative = 'kprog/' + entry['path']
        archive = entry['type'] == 'tree'
        url = ('https://codeload.github.com/' + REPOSITORY + '/tar.gz/' + entry['sha']
               if archive else RAW + '/' + relative)
        result.append(dict(path=relative, archive=archive, url=url))
    result.append(dict(path='LICENSE', archive=False, url=RAW + '/LICENSE'))
    # The simulator includes this public interface from its sibling directory.
    interface = 'kinsn/module/include/native_lab_input.h'
    result.append(dict(path=interface, archive=False, url=RAW + '/' + interface))
    return result


def install_one(entry, archives):
    target = PREFIX / entry['path']
    target.parent.mkdir(parents=True, exist_ok=True)
    if not entry['archive']:
        if not target.exists():
            with urllib.request.urlopen(entry['url']) as response, target.open('wb') as output:
                shutil.copyfileobj(response, output)
            target.chmod(0o444)
        return entry['path']
    archive_path = archives / (target.name + '.tar.gz')
    if not archive_path.exists():
        with urllib.request.urlopen(entry['url']) as response, archive_path.open('wb') as output:
            shutil.copyfileobj(response, output)
    target.mkdir(parents=True, exist_ok=True)
    with tarfile.open(archive_path) as archive:
        def selected(member, destination):
            relative = Path(member.name).parts[1:]
            if not relative:
                return None
            member = copy.copy(member)
            member.name = str(Path(*relative))
            if (target / member.name).exists():
                return None
            return tarfile.data_filter(member, destination)
        archive.extractall(target, filter=selected)
    for path in target.rglob('*'):
        if path.is_file() and not path.is_symlink():
            path.chmod(0o555 if path.stat().st_mode & 0o111 else 0o444)
    return entry['path']


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--archives', type=Path,
                        help='retained download archives in the tree raw directory')
    parser.add_argument('--build-linker', action='store_true')
    parser.add_argument('--tree', type=Path)
    parser.add_argument('--dry-run', action='store_true')
    args = parser.parse_args()
    if args.build_linker:
        if args.tree is None:
            parser.error('--build-linker requires --tree')
        manifest = PREFIX/'kprog/x86/native_lab/native_link/Cargo.toml'
        command = ['/usr/bin/cargo-1.85', 'build', '--manifest-path', str(manifest),
                   '--locked', '--release', '--jobs', str(os.cpu_count() or 1),
                   '--target-dir', str(args.tree/'build/tools/kprog')]
        print(json.dumps(dict(commit=COMMIT, command=command)), flush=True)
        if not args.dry_run:
            environment = dict(os.environ)
            environment.update(CARGO_HOME='/var/tmp/kops-cargo', RUSTC='/usr/bin/rustc-1.85')
            subprocess.run(command, env=environment, check=True)
        return
    if args.archives is None:
        parser.error('installation requires --archives')
    entries = sources()
    if args.dry_run:
        print(json.dumps(dict(commit=COMMIT, prefix=str(PREFIX), sources=entries), indent=2))
        return
    args.archives.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(max_workers=os.cpu_count() or 1) as workers:
        installed = list(workers.map(lambda entry: install_one(entry, args.archives), entries))
    print(json.dumps(dict(commit=COMMIT, prefix=str(PREFIX), installed=installed), indent=2))


if __name__ == '__main__':
    main()
