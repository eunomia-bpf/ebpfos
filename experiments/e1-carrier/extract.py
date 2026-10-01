#!/usr/bin/env python3
"""Extract unchanged function bodies from the pinned Linux fs/pipe.c."""
from pathlib import Path
import re
import sys

root = Path(__file__).resolve().parents[2]
src = (root / 'kernel/fs/pipe.c').read_text()
out = Path(sys.argv[1])
names = sys.argv[2:]
combined = {'anon_pipe_read', 'anon_pipe_write'} <= set(names)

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

def outline_read(body):
    marker = 'for (;;) { E1_COND_BREAK();'
    start = body.index(marker)
    opening = body.index('{', start)
    depth = 0
    for end in range(opening, len(body)):
        if body[end] == '{': depth += 1
        elif body[end] == '}':
            depth -= 1
            if depth == 0: break
    else:
        raise SystemExit('unclosed read loop')
    iteration = body[opening + 1:end].replace('E1_COND_BREAK();', '', 1)
    for name in ('total_len', 'ret', 'wake_writer', 'wake_next_reader'):
        iteration = re.sub(r'\b' + name + r'\b', 'st->' + name, iteration)
    iteration = iteration.replace('return -ERESTARTSYS;', 'return -1;')
    iteration = iteration.replace('break;', 'return 0;')
    iteration = iteration.replace('continue;', 'return 1;')
    state = '''struct e1_read_state {
    size_t total_len;
    ssize_t ret;
    bool wake_writer, wake_next_reader;
};
noinline int e1_read_step(
    struct kiocb __arena __arg_arena *iocb,
    struct iov_iter __arena __arg_arena *to,
    struct file __arena __arg_arena *filp,
    struct pipe_inode_info __arena __arg_arena *pipe,
    struct e1_read_state *st)
{
'''
    state += ' E1_CAST_KERN(iocb); E1_CAST_KERN(to); E1_CAST_KERN(filp); E1_CAST_KERN(pipe); if (!st) return 0;\n'
    state += iteration + '\nreturn 1;\n}\n'
    call = '''struct e1_read_state st = {
        .total_len = total_len, .ret = ret,
        .wake_writer = wake_writer, .wake_next_reader = wake_next_reader,
    };
    for (;;) { E1_COND_BREAK();
        int action = e1_read_step(iocb, to, filp, pipe, &st);
        if (action < 0) return -ERESTARTSYS;
        if (!action) break;
    }
    ret = st.ret;
    wake_writer = st.wake_writer;
    wake_next_reader = st.wake_next_reader;'''
    return state + '\n' + body[:start] + call + body[end + 1:]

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
    if name == 'pipe_update_tail':
        body = '#undef pipe_buf_release\n#define pipe_buf_release anon_pipe_buf_release\n' + body
    if name == 'anon_pipe_read':
        body = outline_read(body)
    if combined and name in ('anon_pipe_read', 'anon_pipe_write'):
        iterator = 'to' if name == 'anon_pipe_read' else 'from'
        old = (f'static ssize_t\n{name}(struct kiocb __arena *iocb, '
               f'struct iov_iter __arena *{iterator})\n{{')
        new = (f'noinline ssize_t\n{name}(struct kiocb __arena __arg_arena *iocb, '
               f'struct iov_iter __arena __arg_arena *{iterator})\n'
               f'{{ E1_CAST_KERN(iocb); E1_CAST_KERN({iterator});')
        if old not in body:
            raise SystemExit(f'cannot outline combined entry: {name}')
        body = body.replace(old, new, 1)
    if name in ('pipe_readable', 'pipe_update_tail'):
        body = body.replace('static inline ', 'noinline ', 1)
        body = body.replace('__arena *', '__arena __arg_arena *')
        casts = 'E1_CAST_KERN(pipe);'
        if name == 'pipe_update_tail': casts += ' E1_CAST_KERN(buf);'
        body = body.replace('{', '{ ' + casts, 1)
    parts.append(f'/* From kernel/fs/pipe.c: {name} */\n{body}\n')
out.write_text('\n'.join(parts))
