"""Write the bad change: lookup_fast without its test of the dentry it dereferences.

lookup_fast tests the result of __d_lookup_rcu for NULL before d_revalidate reads
dentry->d_flags and dentry->d_op. The change drops that test, a new unchecked
dereference of a pointer the original checked. Under option B a changed version
only gets its original's unchecked set, so the verifier must refuse it.
usage: python3 bad_change.py KERNEL_SOURCE OUT.c
"""
import sys
from pathlib import Path

source = Path(sys.argv[1], 'fs/namei.c').read_text()
check = """		dentry = __d_lookup_rcu(parent, &nd->last, &nd->next_seq);
		if (unlikely(!dentry)) {
			if (!try_to_unlazy(nd))
				return ERR_PTR(-ECHILD);
			return NULL;
		}
"""
assert source.count(check) == 1
Path(sys.argv[2]).write_text(source.replace(check, "\t\tdentry = __d_lookup_rcu(parent, &nd->last, &nd->next_seq);\n"))
