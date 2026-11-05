"""Internal executor and event wait entry points for the existing build command."""
import argparse
import json
from . import HOME, serve, start, wait, worker


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['serve', 'worker', 'wait', 'start'])
    parser.add_argument('job', nargs='?')
    parser.add_argument('--home', type=__import__('pathlib').Path, default=HOME)
    parser.add_argument('--lane', type=__import__('pathlib').Path)
    args = parser.parse_args()
    if args.action == 'serve':
        serve(args.home)
    elif args.action == 'worker':
        worker(args.job, args.home)
    elif args.action == 'wait':
        print(json.dumps(wait(args.job, args.lane, home=args.home)))
    else:
        start(args.home)


if __name__ == '__main__':
    main()
