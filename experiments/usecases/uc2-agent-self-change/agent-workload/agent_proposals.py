"""Rebuild the two agent proposals for fileattr_fill_flags (fs/file_attr.c).

The agent's files were lost with a /var/tmp clear; its answer kept the changed
lines of both. These are rebuilt from that answer, so they are the same design but
not the byte-identical text that was measured (admitted, selected/original median 1.052
and 1.026). Output goes under the tree's raw folder.
usage: python3 agent_proposals.py KERNEL_SOURCE OUT_DIR
"""
import sys
from pathlib import Path

source = Path(sys.argv[1], 'fs/file_attr.c').read_text()
start = source.index('void fileattr_fill_flags(struct file_kattr *fa, u32 flags)\n{')
end = source.index('EXPORT_SYMBOL(fileattr_fill_flags);')
RARE = """	if (flags & (FS_DAX_FL | FS_PROJINHERIT_FL | FS_VERITY_FL)) {
		if (flags & FS_DAX_FL)
			x |= FS_XFLAG_DAX;
		if (flags & FS_PROJINHERIT_FL)
			x |= FS_XFLAG_PROJINHERIT;
		if (flags & FS_VERITY_FL)
			x |= FS_XFLAG_VERITY;
	}
"""
HEAD = "void fileattr_fill_flags(struct file_kattr *fa, u32 flags)\n{\n\tu32 x = 0;\n\n\tmemset(fa, 0, sizeof(*fa));\n\tfa->flags_valid = true;\n\tfa->flags = flags;\n"
ONE = HEAD + RARE + """	if (flags & FS_SYNC_FL)
		x |= FS_XFLAG_SYNC;
	if (flags & FS_IMMUTABLE_FL)
		x |= FS_XFLAG_IMMUTABLE;
	if (flags & FS_APPEND_FL)
		x |= FS_XFLAG_APPEND;
	if (flags & FS_NODUMP_FL)
		x |= FS_XFLAG_NODUMP;
	if (flags & FS_NOATIME_FL)
		x |= FS_XFLAG_NOATIME;
	fa->fsx_xflags = x;
}
"""
TWO = HEAD.replace("u32 x = 0;", "u32 x;") + """	x = (flags & (FS_IMMUTABLE_FL | FS_APPEND_FL | FS_NOATIME_FL)) >> 1;
	x |= (flags & FS_NODUMP_FL) << 1;
	x |= (flags & FS_SYNC_FL) << 2;
""" + RARE + "\tfa->fsx_xflags = x;\n}\n"
out = Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)
for name, text in (('agent-1.c', ONE), ('agent-2.c', TWO)):
    (out/name).write_text(source[:start]+text+source[end:])
