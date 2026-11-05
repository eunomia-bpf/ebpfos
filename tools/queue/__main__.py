"""Pueue job start, callback adapter."""
import argparse
from pathlib import Path
from . import HOME, callback, run, start


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['run', 'callback', 'start'])
    parser.add_argument('job', nargs='?')
    parser.add_argument('--home', type=Path, default=HOME)
    args = parser.parse_args()
    if args.action == 'run':
        return run(args.job, args.home)
    elif args.action == 'callback':
        callback(args.job, args.home)
    else:
        start(args.home)


if __name__ == '__main__':
    raise SystemExit(main())
