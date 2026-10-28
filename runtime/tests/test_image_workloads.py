"""Keep workload comparisons separate from their timing columns."""
from tools.eval.whole_image.image_workloads import compare_output


def test_timing_does_not_hide_output_mismatch():
    case = dict(stable_csv_columns=[0, 1, 2])
    assert compare_output(case, 'syscall,7,9,100\n', 'syscall,7,9,200\n')
    assert not compare_output(case, 'syscall,7,9,100\n', 'syscall,7,8,100\n')
    assert not compare_output(case, 'syscall,7,9,100\n', 'syscall,7,9,100\nextra\n')
    assert not compare_output({}, 'good\n', 'bad\n')
