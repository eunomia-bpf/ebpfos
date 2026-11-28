"""One untimed first-arm replay with the published page-lifecycle component."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[5]
sys.path.insert(0, str(ROOT))
from experiments.perf.realtime.run import collect_ros2


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--tree', type=Path, required=True)
    p.add_argument('--applications', type=Path, required=True)
    p.add_argument('--config', type=Path, required=True)
    p.add_argument('--package', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--prepare-only', action='store_true')
    a = p.parse_args()
    config = json.loads(a.config.read_text())
    config.update(loop_mode='workloads', bootstrap_package=str(a.package),
                  page_lifecycle_ring=True)
    a.out.mkdir(parents=True, exist_ok=True)
    record = dict(untimed=True, image_build=False, original_first_arm=True,
                  question='Which retained ptview page is returned before the PCP unlink fails?',
                  sequence='existing printk ring sequence from /dev/kmsg', config=config)
    (a.out/'diagnostic.json').write_text(json.dumps(record, indent=2)+'\n')
    collect_ros2(a.tree, a.applications, a.out/'00-native-workloads', 'native',
                 config, interference=True, keep_failed=True, prepare_only=a.prepare_only)


if __name__ == '__main__':
    main()
