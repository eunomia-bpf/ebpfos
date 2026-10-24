"""Run a configured guest command through the shared KVM pipeline."""
import argparse
import gzip
import json
from pathlib import Path
from runtime.pipeline import guest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['config', 'image', 'work', 'out']:
        parser.add_argument('--' + name, type=Path, required=True)
    parser.add_argument('--memory-mib', type=int, default=1024)
    args = parser.parse_args()
    config = json.loads(args.config.read_text())
    work, out = args.work.resolve(), args.out.resolve()
    work.mkdir(parents=True, exist_ok=True)
    out.mkdir(parents=True, exist_ok=True)
    (out / 'config.json.gz').write_bytes(gzip.compress(args.config.read_bytes()))
    launch = '\n'.join(config['launch']) + '\n'
    guest(work, out, args.image.resolve(), {name: Path(path).resolve()
        for name, path in config.get('files', {}).items()}, launch, 'guest',
        memory_mib=args.memory_mib, timeout_seconds=180, retire_staging=True)
    code = int(gzip.decompress((out / 'guest/launch.rc.gz').read_bytes()))
    print(json.dumps(dict(kvm_runs=1, command_exit=code)))
    if code:
        raise SystemExit(code)


if __name__ == '__main__':
    main()
