"""Host checks that a publication target must have a live entry in the Native image."""
import shutil
import subprocess

import pytest

from runtime.link.live_entries import inline_callers, require_live_entries

pytestmark = pytest.mark.skipif(shutil.which('cc') is None, reason='needs a C compiler')

SOURCE = """
__attribute__((noinline, used)) int live_fn(int x) { return x + 1; }
__attribute__((noinline, used)) int dead_fn(int x) { return x * 7; }
__attribute__((noinline, used)) int holder(int x) { return live_fn(x) + x * 7; }
__attribute__((noinline, used)) int entry(void) { return holder(1); }
volatile int sink;
void _start(void) { for (;;) sink = entry(); }
"""

RECORDS = """--- !Passed
Pass:            inline
Name:            Inlined
DebugLoc:        { File: 'source/a.c', Line: 3, Column: 3 }
Function:        holder
Args:
  - String:          ''''
  - Callee:          dead_fn
    DebugLoc:        { File: 'source/a.c', Line: 2, Column: 0 }
  - String:          ''' inlined into '''
  - Caller:          holder
...
--- !Missed
Pass:            inline
Name:            NotInlined
Function:        entry
Args:
  - Callee:          holder
...
"""


@pytest.fixture
def image(tmp_path):
    source = tmp_path/'a.c'
    source.write_text(SOURCE)
    binary = tmp_path/'native.elf'
    subprocess.run(['cc', '-O1', '-fno-pie', '-no-pie', '-nostdlib', '-static', '-o', str(binary), str(source)],
                   check=True)
    records = tmp_path/'linked-ir.opt.yaml'
    records.write_text(RECORDS)
    return binary, records


def test_inline_records_map_callee_to_holder(image):
    assert inline_callers(image[1]) == {'dead_fn': {'holder'}}


def test_target_with_a_call_site_is_accepted(image):
    binary, records = image
    require_live_entries(['live_fn', 'holder', 'entry'], binary, records)


def test_inlined_only_target_is_refused_and_names_the_holder(image):
    binary, records = image
    with pytest.raises(ValueError) as refusal:
        require_live_entries(['live_fn', 'dead_fn'], binary, records)
    assert str(refusal.value) == 'dead_fn is inlined into holder; publish a version of holder'


def test_target_without_records_is_refused_without_a_holder(image):
    binary, _ = image
    with pytest.raises(ValueError, match='dead_fn has no live entry'):
        require_live_entries(['dead_fn'], binary)
    with pytest.raises(ValueError, match='absent_fn has no live entry'):
        require_live_entries(['absent_fn'], binary)


def test_prepare_refuses_an_inlined_only_target_before_packaging(image, tmp_path):
    from runtime.link.image import prepare
    binary, _ = image
    with pytest.raises(ValueError, match='dead_fn is inlined into holder'):
        prepare([dict(target='dead_fn', object=str(tmp_path/'x.o'))], tmp_path/'out', native_image=binary)
    assert not list((tmp_path/'out').glob('*')) if (tmp_path/'out').exists() else True
