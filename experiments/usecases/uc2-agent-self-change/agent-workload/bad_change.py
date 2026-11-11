"""Write the bad change: rw_verify_area without its test of the position pointer.

rw_verify_area tests `if (ppos)` before it reads *ppos (a caller may pass NULL, as
the pread and splice paths do). The change drops the test and keeps the body: a new
unchecked dereference of a pointer the original checked. Under option B a changed
version only gets its original's unchecked set, so the verifier must refuse it. The
unmodified file is the control: the original keeps all its tags as a version
(scope_scan.py, control_check.py).
usage: python3 bad_change.py KERNEL_SOURCE OUT_BAD.c OUT_CONTROL.c
"""
import sys
from pathlib import Path

source = Path(sys.argv[1], 'fs/read_write.c').read_text()
check = """	if (ppos) {
		loff_t pos = *ppos;

		if (unlikely(pos < 0)) {
			if (!unsigned_offsets(file))
				return -EINVAL;
			if (count >= -pos) /* both values are in 0..LLONG_MAX */
				return -EOVERFLOW;
		} else if (unlikely((loff_t) (pos + count) < 0)) {
			if (!unsigned_offsets(file))
				return -EINVAL;
		}
	}
"""
unchecked = """	{
		loff_t pos = *ppos;

		if (unlikely(pos < 0)) {
			if (!unsigned_offsets(file))
				return -EINVAL;
			if (count >= -pos) /* both values are in 0..LLONG_MAX */
				return -EOVERFLOW;
		} else if (unlikely((loff_t) (pos + count) < 0)) {
			if (!unsigned_offsets(file))
				return -EINVAL;
		}
	}
"""
assert source.count(check) == 1
Path(sys.argv[2]).write_text(source.replace(check, unchecked))
Path(sys.argv[3]).write_text(source)
