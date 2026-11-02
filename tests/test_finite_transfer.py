"""F1 finite native records and disjoint production snapshot publication."""
from pathlib import Path
import subprocess


def test_finite_records_and_disjoint_publication(tmp_path):
    root = Path(__file__).resolve().parents[1]
    examples = root / 'formal/Instances/Examples'
    program = tmp_path / 'finite-records'
    subprocess.run(['make', '-C', str(examples), f'OUT={tmp_path}',
                    'CC=clang-18', str(program)], check=True)
    result = subprocess.run([program], capture_output=True, text=True, check=True)
    assert 'added-field independence and arena guards passed' in result.stdout
    source = tmp_path / 'disjoint.c'
    source.write_text(r'''#include "runtime/link/epoch_snapshot.h"
#include <assert.h>
#include <stdint.h>
#include <string.h>
struct frame {struct rt_epoch_population_header header; uint32_t value;};
int main(void)
{
    uint32_t words[4] = {0xa5, 0, 0, 0x5a}, expected[4];
    const uint32_t initial[4] = {0xa5, 0, 0, 0x5a};
    void *targets[2][1] = {{words + 1}, {words + 2}};
    struct frame frames[2] = {{{1, 0}, 0x80000000U}, {{1, 0}, 0xffffffffU}};
    const struct frame saved[2] = {frames[0], frames[1]};
    struct rt_epoch_snapshot snapshots[2] = {
        {.targets=targets[0], .capacity=1, .record_bytes=4, .count=1, .ready=1},
        {.targets=targets[1], .capacity=1, .record_bytes=4, .count=1, .ready=1}
    };
    assert(!rt_epoch_snapshot_commit(snapshots, frames, sizeof(frames[0])));
    assert(words[0] == 0xa5 && words[2] == 0 && words[3] == 0x5a);
    assert(!rt_epoch_snapshot_commit(snapshots + 1, frames + 1, sizeof(frames[1])));
    assert(words[1] == 0x80000000U && words[2] == 0xffffffffU);
    memcpy(expected, words, sizeof(words));
    memcpy(words, initial, sizeof(words));
    assert(!rt_epoch_snapshot_commit(snapshots + 1, frames + 1, sizeof(frames[1])));
    assert(!rt_epoch_snapshot_commit(snapshots, frames, sizeof(frames[0])));
    assert(!memcmp(words, expected, sizeof(words)));
    assert(!memcmp(frames, saved, sizeof(frames)));
    return 0;
}
''')
    disjoint = tmp_path / 'disjoint'
    subprocess.run(['clang-18', '-std=c11', '-O2', '-Wall', '-Wextra', '-Werror',
                    '-I', str(root), str(source), '-o', str(disjoint)], check=True)
    subprocess.run([disjoint], check=True)
