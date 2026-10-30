"""Boot comparison reports workload outputs; MEASURE owns image coverage."""
import gzip

import pytest

from tools.eval.whole_image import image_workloads as boot


@pytest.mark.parametrize('match', [False, True])
def test_output_comparison_needs_no_image_census_and_retains_mismatches(tmp_path, monkeypatch, match):
    def guest(work, raw, image, files, launch, label, **options):
        folder = raw/label
        folder.mkdir()
        for name, value in {'launch.rc':'0', 'case.rc':'0',
                            'case.stdout':'native\n' if match or label.endswith('native') else 'different\n'}.items():
            (folder/(name+'.gz')).write_bytes(gzip.compress(value.encode()))
    monkeypatch.setattr(boot, 'guest', guest)
    config = dict(native_image='native', aot_image='aot', cycles=1, mode='jit',
                  workloads=[dict(name='case', argv=['/bin/busybox', 'echo', 'native'])])
    if not match:
        with pytest.raises(RuntimeError, match='AOT/native output mismatch'):
            boot.run(config, tmp_path/'raw', tmp_path/'work')
    else:
        comparisons, timings = boot.run(config, tmp_path/'raw', tmp_path/'work')
        assert comparisons == [dict(cycle=0, workload='case', matched=True)]
        assert all(not set(row) & {'verified', 'trusted', 'native'} for row in timings)
