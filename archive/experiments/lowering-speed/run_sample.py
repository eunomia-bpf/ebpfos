"""Run the types and kernel-globals stage commands on the sample units.

usage: python3 archive/experiments/lowering-speed/run_sample.py --compiler DIR --out DIR
           [--stages types,kernel-globals] [--jobs N] [--time-passes] [--profile]
           [--env NAME=VALUE]...
The command and environment are the stage recipe's, as tools/aot/lower_stage.py
builds them (opt-18, the recipe's plugins and passes, os.environ without the
recipe's unset keys plus its environment); only the plugin folder, the input
copy under inputs/NAME/ and the output path differ. Each run writes
OUT/NAME.STAGE.{bc,out,err} and one row of OUT/times.tsv with wall seconds and
the process's own user+system CPU seconds.
"""
import argparse
import json
import os
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--tree', type=Path, default=Path('/workspaces/store/trees/edit-loop-native'))
    parser.add_argument('--compiler', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--stages', default='types,kernel-globals')
    parser.add_argument('--samples', type=Path, default=HERE/'samples.tsv')
    parser.add_argument('--jobs', type=int, default=1)
    parser.add_argument('--time-passes', action='store_true')
    parser.add_argument('--profile', action='store_true', help='LD_PRELOAD build/sampler.so')
    parser.add_argument('--env', action='append', default=[], metavar='NAME=VALUE',
                        help='set after the recipe environment, for example a stage input to try')
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    names = [line.split('\t')[0] for line in args.samples.read_text().splitlines()[1:] if line]
    jobs = []
    for stage in args.stages.split(','):
        recipe = json.loads((args.tree/'units'/(stage+'.recipe.json')).read_text())
        environment = {key: value for key, value in os.environ.items() if key not in recipe['unset']}
        environment.update(recipe['environment'])
        environment.update(setting.split('=', 1) for setting in args.env)
        for name in names:
            source = HERE/'inputs'/name/(recipe['previous']+'.bc')
            output = args.out/f'{name}.{stage}.bc'
            command = ['opt-18', *['-load-pass-plugin='+str(args.compiler.resolve()/(plugin+'.so'))
                                   for plugin in recipe['plugins']],
                       '-passes='+recipe['passes'], str(source), '-o', str(output)]
            if args.time_passes:
                command.append('-time-passes')
            env = dict(environment)
            if args.profile:
                env['LD_PRELOAD'] = str(HERE/'build/sampler.so')
                env['PROFILE_OUT'] = str(args.out/f'{name}.{stage}.prof')
            jobs.append((name, stage, command, env))

    def run(job):
        name, stage, command, env = job
        with open(args.out/f'{name}.{stage}.out', 'wb') as out, open(args.out/f'{name}.{stage}.err', 'wb') as err:
            start = time.perf_counter()
            process = subprocess.Popen(command, stdout=out, stderr=err, env=env)
            _, status, usage = os.wait4(process.pid, 0)
            process.returncode = os.waitstatus_to_exitcode(status)
            wall = time.perf_counter()-start
        return name, stage, process.returncode, wall, usage.ru_utime+usage.ru_stime

    with ThreadPoolExecutor(args.jobs) as pool:
        results = list(pool.map(run, jobs))
    with open(args.out/'times.tsv', 'w') as table:
        table.write('name\tstage\trc\twall\tcpu\n')
        for name, stage, rc, wall, cpu in results:
            table.write(f'{name}\t{stage}\t{rc}\t{wall:.3f}\t{cpu:.3f}\n')
    for stage in args.stages.split(','):
        rows = [row for row in results if row[1] == stage]
        print(f'{stage}: units={len(rows)} failed={sum(1 for row in rows if row[2])} '
              f'cpu={sum(row[4] for row in rows):.2f}s wall={sum(row[3] for row in rows):.2f}s '
              f'max_cpu={max(row[4] for row in rows):.2f}s')


if __name__ == '__main__':
    main()
