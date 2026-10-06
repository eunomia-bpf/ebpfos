#!/usr/bin/env python3
"""Run recorded pin commands with persistent phase and exit status."""
import argparse
import json
from pathlib import Path
import subprocess


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--commands', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--resume', action='store_true')
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    state_file = args.out / 'phase-state.json'
    state = json.loads(state_file.read_text()) if args.resume and state_file.exists() else {}
    for phase, command in json.loads(args.commands.read_text()):
        if state.get(phase, {}).get('exit') == 0:
            continue
        state[phase] = {'command': command, 'exit': None}
        state_file.write_text(json.dumps(state, indent=2) + '\n')
        with (args.out / (phase + '-driver.log')).open('w') as log:
            process = subprocess.Popen(command, stdout=log, stderr=subprocess.STDOUT)
            state[phase]['pid'] = process.pid
            state_file.write_text(json.dumps(state, indent=2) + '\n')
            status = process.wait()
        state[phase]['exit'] = status
        state_file.write_text(json.dumps(state, indent=2) + '\n')
        print(phase, status, flush=True)
        if status:
            raise SystemExit(status if status > 0 else 128 - status)


if __name__ == '__main__':
    main()
