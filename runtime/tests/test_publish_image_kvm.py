"""A loader whose verifier run exhausts guest memory keeps its shard: the run is lost for that definition only."""
import gzip
import json
import os
import re
from pathlib import Path

import pytest

from runtime.cli import main


@pytest.mark.guest
def test_publish_image_survives_a_verifier_run_that_exhausts_guest_memory(guest_arguments, tmp_path, capsys):
    # guest_arguments: `--bundle B vm --image native --memory M --publish-image PLAN` (plan holds definitions whose
    # verifier run needs more than M of guest memory, beside ordinary ones); the fixture appends `--out OUT`.
    out = Path(guest_arguments[guest_arguments.index('--out')+1])
    os.chdir(tmp_path)
    assert main(guest_arguments) == 0
    summary = json.loads(capsys.readouterr().out.splitlines()[-1])
    kernel = gzip.decompress((out/'vm/kernel.log.gz').read_bytes()).decode(errors='replace')
    assert re.search(r'Out of memory: Killed process \d+ \(image-link\)', kernel)
    shard, = summary['shards'].values()
    assert shard['returncode'] == 0
    assert summary['totals']['pipeline_bugs'] == 0
    assert summary['totals']['refused'] == 0
    assert summary['totals']['linked'] > 0
    assert summary['totals']['linked'] == summary['totals']['restored']
