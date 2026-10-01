#!/usr/bin/env python3
"""Extract unchanged function bodies from the pinned Linux fs/pipe.c."""
from pathlib import Path
import re
import sys

root = Path(__file__).resolve().parents[2]
src = (root / 'kernel/fs/pipe.c').read_text()
out = Path(sys.argv[1])
names = sys.argv[2:]

def extract(name):
    match = re.search(r'\b' + re.escape(name) + r'\s*\([^;{}]*\)\s*\{', src)
    if not match:
        raise SystemExit(f'function not found: {name}')
    start = src.rfind('\n', 0, match.start()) + 1
    # Return type is on its own preceding line for the four entrypoints.
    if src[start:match.start()].strip() == '':
        start = src.rfind('\n', 0, start - 2) + 1
    pos = match.end() - 1
    depth = 0
    for end in range(pos, len(src)):
        if src[end] == '{': depth += 1
        elif src[end] == '}':
            depth -= 1
            if not depth:
                return src[start:end + 1]
    raise SystemExit(f'unclosed function: {name}')

parts = ['#include "pipe_shim.h"\n']
for name in names:
    body = extract(name)
    # The source text stays visible; the shim translates pointers to one arena.
    for typ in ('pipe_inode_info', 'pipe_buffer', 'file', 'kiocb', 'iov_iter', 'inode', 'page'):
        body = re.sub(r'(struct ' + typ + r')\s*\*', r'\1 __arena *', body)
    body = body.replace('&anon_pipe_buf_ops', '&pipe->anon_pipe_buf_ops')
    body = body.replace('for (;;) {', 'for (;;) { E1_COND_BREAK();')
    body = body.replace('copy_page_to_iter(buf->page,', 'copy_page_to_iter(E1_LOAD_ARENA(buf->page),')
    body = body.replace('copy_page_from_iter(buf->page,', 'copy_page_from_iter(E1_LOAD_ARENA(buf->page),')
    body = re.sub(r'(struct (?:pipe_inode_info|pipe_buffer|file|kiocb|iov_iter|inode|page) __arena \*([A-Za-z_]\w*)\s*=\s*[^;]*->[^;]*;)', r'\1 E1_CAST_KERN(\2);', body)
    parts.append(f'/* From kernel/fs/pipe.c: {name} */\n{body}\n')
out.write_text('\n'.join(parts))
