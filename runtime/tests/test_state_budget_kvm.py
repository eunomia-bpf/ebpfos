"""Keep safety checking when the pending verifier-state budget grows."""
import csv
import gzip
import io
import json
import os
from pathlib import Path
import subprocess

import pytest

from tests.toolchain import libbpf
from tools.kvm_guest import guest

ROOT = Path(__file__).resolve().parents[2]


@pytest.mark.guest
@pytest.mark.parametrize("extended", [False, True])
def test_state_budget(request, tmp_path, extended):
    image = request.config.getoption('--kernel-image')
    output = request.config.getoption('--guest-results')
    if image is None or output is None:
        pytest.fail('provide --kernel-image and --guest-results')
    output = output / ('state-budget-extended' if extended else 'state-budget')
    output.mkdir(parents=True, exist_ok=True)
    library = libbpf()
    loader = tmp_path / 'loader'
    command = list(map(str, ['cc', '-O2', '-static',
        '-I' + str(library.parent.parent / 'uapi'),
        '-I' + str(ROOT / 'kernel/tools/lib'),
        ROOT / 'runtime/measure/state_budget_load.c', library,
        '-lelf', '-lz', '-lzstd', '-o', loader]))
    built = subprocess.run(command, capture_output=True, text=True)
    (output / 'build.json').write_text(json.dumps(dict(argv=command,
        rc=built.returncode, stdout=built.stdout, stderr=built.stderr), indent=2))
    built.check_returncode()
    baseline = os.environ.get('BPF_STATE_EXTENDED_BASELINE_IMAGE' if extended else 'BPF_STATE_BASELINE_IMAGE')
    arms = [('baseline', Path(baseline), '--baseline')] if baseline else []
    arms.extend([('candidate', image, ''), ('invalid', image, '--invalid')])
    if extended:
        arms.append(('overflow', image, '--overflow'))
    for name, kernel, argument in arms:
        if extended:
            argument = '--extended' + ('-' + argument.removeprefix('--') if argument else '')
        memory = subprocess.check_output(['free', '-g'], text=True)
        (output / (name + '-memory.txt')).write_text(memory)
        assert int(memory.splitlines()[1].split()[-1]) >= 6
        launch = f'/loader {argument} > /output/results.csv 2> /output/loader.log\necho $? > /output/result\n'
        guest(tmp_path / name, output, kernel.resolve(), {'loader': loader},
              launch, name, memory_mib=2048, timeout_seconds=240, retire_staging=True)
        assert gzip.decompress((output / name / 'result.gz').read_bytes()).strip() == b'0'
        rows = list(csv.DictReader(io.StringIO(gzip.decompress(
            (output / name / 'results.csv.gz').read_bytes()).decode())))
        assert len(rows) == 1
        assert (rows[0]['loaded'] == '1') == (name == 'candidate')
