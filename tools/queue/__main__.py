"""Pueue job start, callback and lane wait adapter."""
import argparse
import json
from pathlib import Path
from . import HOME, callback, run, start, wait


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['run', 'callback', 'wait', 'start'])
    parser.add_argument('job', nargs='?')
    parser.add_argument('--home', type=Path, default=HOME)
    parser.add_argument('--lane', type=Path)
    args = parser.parse_args()
    if args.action == 'run':
        return run(args.job, args.home)
    if args.action == 'callback':
        callback(args.job, args.home)
    elif args.action == 'wait':
        print(json.dumps(wait(args.job, args.lane, home=args.home)))
    else:
        start(args.home)


if __name__ == '__main__':
    raise SystemExit(main())
