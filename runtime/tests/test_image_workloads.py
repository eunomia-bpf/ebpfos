"""Keep workload comparisons separate from their timing columns."""
from tools.eval.whole_image.image_workloads import compare_output


def test_timing_does_not_hide_output_mismatch():
    case = dict(stable_csv_columns=[0, 1, 2])
    assert compare_output(case, 'syscall,7,9,100\n', 'syscall,7,9,200\n')
    assert not compare_output(case, 'syscall,7,9,100\n', 'syscall,7,8,100\n')
    assert not compare_output(case, 'syscall,7,9,100\n', 'syscall,7,9,100\nextra\n')
    assert not compare_output({}, 'good\n', 'bad\n')


def test_cycles_compare_with_their_own_native_output(monkeypatch, tmp_path):
    """Distinct outputs per cycle expose an accidental cross-cycle comparison."""
    import gzip
    from tools.eval.whole_image import image_workloads

    observed = []

    def guest(work, raw, image, files, launch, label, **kwargs):
        cycle = int(label[1:3])
        observed.append(label)
        assert ('image/program.o' in files) == label.endswith('-linked')
        assert ('image-link' in files) == label.endswith('-linked')
        assert ('--keep-native' in launch) == label.endswith('-linked')
        assert kwargs['block_inputs'] is True
        out = raw/label
        out.mkdir()
        for name, data in {'launch.rc': '0', 'sample.rc': '0',
                           'sample.stdout': f'cycle-{cycle}\n',
                           'sample.stderr': f'cycle-{cycle} diagnostic\n',
                           'measurement.csv': f'wall_ns\n{100 + len(observed)}\n'}.items():
            (out/(name+'.gz')).write_bytes(gzip.compress(data.encode()))

    monkeypatch.setattr(image_workloads, 'guest', guest)
    bundle = tmp_path/'bundle'
    bundle.mkdir()
    (bundle/'program.o').write_bytes(b'fixture')
    config = dict(kernel_image=str(tmp_path/'image'), loader=str(tmp_path/'loader'),
                  bundle=str(bundle), coverage='host_orchestration_fixture', cycles=2, keep_native=True, block_inputs=True,
                  baseline_arms={'reference': {}}, workloads=[dict(name='sample', argv=['true'],
                      timing_csv='measurement.csv', elapsed_field='wall_ns', operations=1)])
    rows, comparisons = image_workloads.run(config, tmp_path/'raw', tmp_path/'work')
    assert observed == ['c00-native', 'c00-linked', 'c00-reference',
                        'c01-linked', 'c01-reference', 'c01-native']
    assert all(row['matched'] for row in comparisons)
    assert [row['nanoseconds'] for row in rows] == list(range(101, 107))


def test_console_mismatch_fails_even_when_workload_streams_match(monkeypatch, tmp_path):
    import csv
    import gzip
    import pytest
    from pathlib import Path
    from tools.eval.whole_image import image_workloads

    corrupt = False

    def guest(work, raw, image, files, launch, label, **kwargs):
        assert kwargs['block_inputs'] is False
        folder = raw/label
        folder.mkdir()
        for name, data in {'launch.rc': '0', 'sample.rc': '0',
                           'sample.stdout': 'same\n', 'sample.stderr': ''}.items():
            (folder/(name+'.gz')).write_bytes(gzip.compress(data.encode()))
        for argument in kwargs['extra_qemu_args']:
            if not argument.startswith('file,id='):
                continue
            options = dict(item.split('=', 1) for item in argument.split(',')[1:])
            value = label[:2].encode()+b'\x00console\xff'+options['id'].encode()
            if corrupt and label.endswith('-aot') and options['id'] == 'second':
                value += b'corrupted'
            Path(options['path']).write_bytes(value)

    monkeypatch.setattr(image_workloads, 'guest', guest)
    config = dict(native_image='native', aot_image='aot', cycles=2, mode='fixture',
                  extra_qemu_args=['-chardev', 'null,id=first', '-chardev',
                                   'null,id=second', '-chardev', 'stdio,id=serial'],
                  workloads=[dict(name='sample', argv=['true'])])
    comparisons, _ = image_workloads.run(config, tmp_path/'good', tmp_path/'work-good')
    console_rows = [row for row in comparisons if row['workload'].startswith('chardev:')]
    corrupt = True
    with pytest.raises(RuntimeError, match='output mismatch'):
        image_workloads.run(config, tmp_path/'bad', tmp_path/'work-bad')
    rows = list(csv.DictReader((tmp_path/'bad/comparison.csv').open()))
    assert all(row['matched'] == 'True' for row in rows if row['workload'] != 'chardev:second')
    assert all(row['matched'] == 'False' for row in rows if row['workload'] == 'chardev:second')
    assert {row['workload'] for row in console_rows} == {'chardev:first', 'chardev:second'}
    assert all(row['matched'] for row in comparisons)
