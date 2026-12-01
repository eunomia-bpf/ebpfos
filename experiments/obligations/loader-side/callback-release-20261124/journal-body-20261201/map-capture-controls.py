"""Exercise the existing guest capture with synthetic proc/bpftool observations."""
import csv
import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[5]
sys.path.insert(0, str(ROOT))
from runtime.measure import host_contention


def main():
    commands = []
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        fixture = root/'guest'
        fixture.mkdir()
        output = root/'capture'
        def guest_path(value):
            path = Path(value)
            return fixture/path.relative_to('/') if path.is_absolute() and not path.is_relative_to(root) else path
        def run(command, **options):
            commands.append(command)
            if command[-2:] == ['prog','show']:
                value = [dict(id=1, name='synthetic', map_ids=[7,9])]
            elif command[-2:] == ['map','show']:
                value = [dict(id=7,type='array'),dict(id=9,type='operations'),dict(id=10,type='operations')]
            elif 'lookup' in command:
                value = dict(key=['0x00']*4,value=['0x00']*8)
            else:
                value = []
            return SimpleNamespace(stdout=json.dumps(value).encode(), stderr=b'', returncode=0)
        with patch.object(host_contention, 'Path', side_effect=guest_path), \
                patch.object(host_contention.subprocess, 'run', side_effect=run):
            host_contention.guest_loader_capture(output, 'live', 'fixture-bpftool')
        reads = [c for c in commands if c[2:4] in (['map','dump'],['map','lookup'])]
        assert len(reads) == 3
        assert ['fixture-bpftool','-j','map','dump','id','7'] in reads
        for identity in ('9','10'):
            expected = ['fixture-bpftool','-j','map','lookup','id',identity,'key','hex','00','00','00','00']
            assert expected in reads
            assert (output/'live/operations'/(identity+'.json')).is_file()
        with (output/'capture-index.csv').open() as stream:
            rows = list(csv.DictReader(stream))
        operations = [r for r in rows if '/operations/' in r['file']]
        assert len(operations) == 2 and all(r['rc'] == '0' for r in operations)
    result = dict(synthetic=True, external_commands_executed=False, actual_guest=False,
        ordinary_map_dump_preserved=True, operations_map_also_in_program_map_ids_read_once=True,
        operations_map_absent_from_program_map_ids_captured=True,
        lookup_results_indexed=True, map_commands=reads, passed=True,
        scope='Capture integration control; synthetic values are not runtime map-program observations')
    out = Path(__file__).resolve().parent/'table-identities-2542'
    (out/'capture-integration-control.json').write_text(json.dumps(result, indent=2)+'\n')
    print(json.dumps(result))


if __name__ == '__main__':
    main()
