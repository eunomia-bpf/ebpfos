"""Kconfig fragments and configuration for the persistent make tree."""
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[2]

LEVELS = ['01-minimal', '02-network', '03-filesystems', '04-isolation', '05-bpf', '06-full']


def level_fragments(name, extra=()):
    level = LEVELS.index(name) + 1
    fragments = [ROOT/'configs/busybox-minimal.config', ROOT/'configs/aot-minimal.config']
    for feature in ['network', 'filesystems', 'isolation'][:max(0, level-1)]:
        fragments.append(ROOT/'configs'/('aot-'+feature+'.config'))
    if level >= 5:
        fragments.append(ROOT/'experiments/measure/ladder/05-bpf.config')
    if level == 6:
        fragments.append(ROOT/'experiments/measure/ladder/06-full.config')
    # Later fragments win in merge_config.sh, so one extra file can vary a
    # single symbol without redefining the rung (the per-object publication
    # build sets CONFIG_EBPFOS_AUTOBIND=n this way).
    return fragments + [Path(path) for path in extra]


def configure(source, work, fragments):
    source, work = Path(source).resolve(), Path(work).resolve()
    work.mkdir(parents=True, exist_ok=True)
    make = ['make', '-C', str(source), 'O='+str(work), 'LLVM=-18']
    subprocess.run([*make, 'tinyconfig'], check=True)
    subprocess.run([str(source/'scripts/kconfig/merge_config.sh'), '-m', '-O', str(work),
                    str(work/'.config'), *map(str, fragments)], check=True)
    # Honor only the tiny base and requested fragments. olddefconfig would
    # enable unrelated defaults when a fragment opens a new Kconfig menu.
    subprocess.run([*make, 'KCONFIG_ALLCONFIG='+str(work/'.config'), 'allnoconfig'], check=True)
    return work/'.config'
