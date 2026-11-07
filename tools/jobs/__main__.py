"""Submit commands to Pueue, or start jobs and their completion callback."""
import argparse
import json
import subprocess
from pathlib import Path
from . import HOME, ROOT, callback, run, start, submit
from tools.eval.whole_image.rebuild_snapshot import gc


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest='action', required=True)
    for action in ('run', 'callback', 'start', 'submit', 'gc'):
        sub = actions.add_parser(action)
        sub.add_argument('--home', type=Path, default=HOME)
        if action == 'gc':
            sub.add_argument('--dry-run', action='store_true')
        elif action in ('run', 'callback'):
            sub.add_argument('job')
        elif action == 'submit':
            group = sub.add_mutually_exclusive_group(required=True)
            for name in ('heavy', 'light', 'kvm'):
                group.add_argument('--'+name, dest='group', action='store_const', const=name)
            sub.add_argument('--lane', required=True)
            sub.add_argument('--cwd', type=Path, default=Path.cwd())
            sub.add_argument('--commit', help='run in a queued frozen snapshot of this commit')
            sub.add_argument('--priority', type=int, default=0)
            sub.add_argument('--after', type=int, action='append', default=[])
            sub.add_argument('command', nargs=argparse.REMAINDER)
    args = parser.parse_args()
    if args.action == 'submit':
        command = args.command[1:] if args.command[:1] == ['--'] else args.command
        if not command:
            parser.error('submit requires a command after --')
        spec = dict(command=command, cwd=str(args.cwd.resolve()),
                    lane=args.lane, group=args.group, priority=args.priority)
        if args.commit:
            commit = subprocess.check_output(['git', '-C', str(ROOT), 'rev-parse',
                                              args.commit+'^{commit}'], text=True).strip()
            source = args.home.parent/'snapshots'/commit/'source'
            spec.update(commit=commit, snapshot=str(source), cwd=str(source))
        identity, request = submit(spec, home=args.home, after=args.after)
        print(json.dumps(dict(job=identity, receipt=str(request.parent/'receipt.json'))))
    elif args.action == 'gc':
        print(json.dumps(gc(args.home,dry_run=args.dry_run)))
    elif args.action == 'run':
        return run(args.job, args.home)
    elif args.action == 'callback':
        callback(args.job, args.home)
    else:
        start(args.home)


if __name__ == '__main__':
    raise SystemExit(main())
