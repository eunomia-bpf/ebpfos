"""The saved-verdict report works without the retired census runner."""
import csv
from pathlib import Path
import subprocess
import sys


def test_saved_invalid_access_report(tmp_path):
    coverage = tmp_path/'coverage.tsv'
    coverage.write_text('id\tfunction\tfirst_failure\n'
                        '1\tbad_pointer\tverifier_invalid_access\n'
                        '2\tbad_extent\tverifier_invalid_access\n'
                        '3\tother\tverifier_unknown_opcode\n')
    log = tmp_path/'guest.log'
    log.write_text('F_CASE_BEGIN 1__unit__closure\nR4=0\n'
                   "R4 invalid mem access 'scalar'\nF_CASE_END 1__unit__closure\n"
                   'OBJECT /objects/2__unit__closure.o\n'
                   'invalid access to map value, value_size=16 off=24 size=8\n'
                   'F_CASE_END 2__unit__closure\n')
    output = tmp_path/'report.tsv'
    driver = Path(__file__).resolve().parents[2]/'compiler.py'
    result = subprocess.run([sys.executable, str(driver), 'whole-kernel',
                             'audit-invalid-access', '--coverage', str(coverage),
                             '--guest-log', str(log), '--out', str(output)],
                            capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    with output.open() as stream:
        rows = list(csv.DictReader(stream, delimiter='\t'))
    assert [(r['id'], r['failing_register'], r['verifier_type'], r['nearby_zero_state'])
            for r in rows] == [('1', 'R4', 'scalar', 'yes'),
                              ('2', '', 'map_value_bounds', 'no')]
