"""Write the bad change and its control for one function.

The bad change drops a test of a pointer the original checks and keeps the code that
dereferences it: a new unchecked dereference of a pointer the original tested. Under
option B a changed version only gets its original's unchecked set, so the verifier must
refuse it; the unmodified file is the control and must be admitted.
(A pointer argument to a scalar, such as rw_verify_area's ppos, is non-null by the
argument contract, so dropping its test is admitted: use a call result or a loaded field.)

usage: python3 bad_change.py KERNEL_SOURCE FUNCTION OUT_BAD.c OUT_CONTROL.c
functions: d_alloc_cursor (fs/dcache.c; drops `if (dentry)` after d_alloc_anon),
           lookup_fast (fs/namei.c; drops the NULL test of __d_lookup_rcu's result)
"""
import sys
from pathlib import Path

CHANGES = {
    'd_alloc_cursor': ('fs/dcache.c',
        "\tif (dentry) {\n\t\tdentry->d_flags |= DCACHE_DENTRY_CURSOR;\n\t\tdentry->d_parent = dget(parent);\n\t}\n\treturn dentry;\n}\n\n/**\n * d_alloc_pseudo",
        "\t{\n\t\tdentry->d_flags |= DCACHE_DENTRY_CURSOR;\n\t\tdentry->d_parent = dget(parent);\n\t}\n\treturn dentry;\n}\n\n/**\n * d_alloc_pseudo"),
    'lookup_fast': ('fs/namei.c',
        "\t\tdentry = __d_lookup_rcu(parent, &nd->last, &nd->next_seq);\n\t\tif (unlikely(!dentry)) {\n\t\t\tif (!try_to_unlazy(nd))\n\t\t\t\treturn ERR_PTR(-ECHILD);\n\t\t\treturn NULL;\n\t\t}\n",
        "\t\tdentry = __d_lookup_rcu(parent, &nd->last, &nd->next_seq);\n"),
}
path, check, unchecked = CHANGES[sys.argv[2]]
source = Path(sys.argv[1], path).read_text()
assert source.count(check) == 1
Path(sys.argv[3]).write_text(source.replace(check, unchecked))
Path(sys.argv[4]).write_text(source)
