"""File outputs made as make targets in a persistent build tree.

Equal bytes keep the file and its time, so later steps see no change; a
replaced output changes in one rename or moves aside. Command scratch outputs
are retained too (docs/design/engineering.md, "Three
minutes from edit to boot"; operator 2026-11-07: "工具链里面也没任何 rm").
"""
import filecmp
import os
import tempfile
import threading
import json
import subprocess
import time
import ctypes as C
from contextlib import contextmanager,ExitStack
from pathlib import Path


def replace_if_changed(new, old):
    """Keep the old file and its time when the bytes are equal."""
    if old.is_file() and not old.is_symlink() and filecmp.cmp(new, old, shallow=False):
        return False
    os.replace(new, old)
    return True


def point(link, target):
    """Make link a symbolic link to target in one rename; an equal link stays."""
    link, target = Path(link), str(target)
    if link.is_symlink() and os.readlink(link) == target:
        return
    pending = link.with_name(f'.{link.name}.{os.getpid()}.{threading.get_ident()}')
    pending.symlink_to(target)
    os.replace(pending, link)


def retained_gzip_path(path):
    """Read a logical output or its in-place lossless gzip representation."""
    path=Path(path).resolve()
    return path if path.exists() else path.with_name(path.name+'.gz')


@contextmanager
def open_retained_gzip(path):
    """Stream through lossless gzip wrappers, including external retention."""
    import gzip
    with ExitStack()as stack:
        stream=stack.enter_context(retained_gzip_path(path).open('rb'))
        while True:
            magic=stream.read(2);stream.seek(0)
            if magic!=b'\x1f\x8b':break
            stream=stack.enter_context(gzip.GzipFile(fileobj=stream,mode='rb'))
        yield stream


def set_aside(path):
    """Move an output that no longer holds to <name>.previous; nothing is deleted."""
    path = Path(path)
    if path.exists() or path.is_symlink():
        os.replace(path, path.with_name(path.name+'.previous'))


def share(source, target):
    """Make target the same file as source (a hard link) in one rename.

    For an output whose bytes equal its input's: the tree keeps one copy, and
    the output carries the input's time."""
    source, target = Path(source), Path(target)
    if target.exists() and os.path.samefile(source, target):
        return
    pending = target.with_name(f'.{target.name}.{os.getpid()}.{threading.get_ident()}')
    os.link(source, pending)
    os.replace(pending, target)


def write_if_changed(path, text):
    """Write text to path, keeping path and its time when the bytes are equal.

    The temporary has to go in both cases. NamedTemporaryFile is opened with
    delete=False so the rename can see it, and replace_if_changed keeps the old
    file untouched when the bytes match -- which used to leave one temp file per
    unchanged write behind (9,861,751 of them in one tree's units/ by
    2026-11-19; write_if_changed is called for every unit's recipe edges).
    """
    with tempfile.NamedTemporaryFile('w', dir=path.parent, delete=False) as stream:
        stream.write(text)
    temporary = Path(stream.name)
    if not replace_if_changed(temporary, path):
        temporary.unlink()


def publish(source, target):
    """Retain an output without copying it or truncating another reader's inode."""
    if target.is_file() and not target.is_symlink() and filecmp.cmp(source, target, shallow=False):
        return False
    share(source, target)
    return True


def opened_file_ids():
    """Snapshot open descriptors and mapped files without reading environments."""
    opened=set();mapped=set()
    for process in Path('/proc').iterdir():
        if not process.name.isdigit():continue
        try:
            for fd in (process/'fd').iterdir():
                try:
                    status=fd.stat();opened.add((status.st_dev,status.st_ino))
                except OSError:pass
        except OSError:pass
        try:
            for line in (process/'maps').read_text().splitlines():
                fields=line.split(None,5)
                if len(fields)==6 and fields[5].startswith('/'):
                    mapped.add(fields[5].removesuffix(' (deleted)'))
        except OSError:pass
    for path in mapped:
        try:
            status=Path(path).stat();opened.add((status.st_dev,status.st_ino))
        except OSError:pass
    return opened


def closed_record_paths(roots,*,suffixes=None,minimum_bytes=0,exclude_trees=(),include_previous=False):
    """Select closed-record formats for the producer and explicit retention."""
    from concurrent.futures import ThreadPoolExecutor
    def selected(root):
        result=[]
        for path in root.rglob('*'):
            previous=include_previous and 'previous-runs'in path.relative_to(root).parts
            if not previous and any(path.is_relative_to(p)for p in exclude_trees):continue
            if not(previous or suffixes is None or path.name.endswith(suffixes)):continue
            if not path.is_file()or path.is_symlink()or path.stat().st_size<minimum_bytes:continue
            with path.open('rb')as stream:
                if stream.read(2)==b'\x1f\x8b':continue
            result.append(path)
        return result
    roots=list(map(Path,roots))
    with ThreadPoolExecutor(max_workers=min(len(roots),os.cpu_count()or 1)or 1)as pool:
        return sorted({path for group in pool.map(selected,roots)for path in group})


def compress_retained(paths, result, *, jobs, level=3, recompress=False,codec='zstd',keep_name=False,
                      keep_suffixes=(),skip_open=False):
    """Compress unused intermediates, retaining their bytes and shared aliases."""
    from concurrent.futures import ThreadPoolExecutor
    result=Path(result);result.mkdir(parents=True,exist_ok=True)
    def volume():
        status=os.statvfs(result)
        return dict(total_bytes=status.f_blocks*status.f_frsize,
            available_bytes=status.f_bavail*status.f_frsize)
    before=volume()
    library=C.CDLL('libzstd.so.1')
    library.ZSTD_compressBound.argtypes=[C.c_size_t];library.ZSTD_compressBound.restype=C.c_size_t
    library.ZSTD_compress.argtypes=[C.c_void_p,C.c_size_t,C.c_void_p,C.c_size_t,C.c_int]
    library.ZSTD_compress.restype=C.c_size_t
    library.ZSTD_isError.argtypes=[C.c_size_t];library.ZSTD_isError.restype=C.c_uint
    if recompress:
        library.ZSTD_getFrameContentSize.argtypes=[C.c_void_p,C.c_size_t]
        library.ZSTD_getFrameContentSize.restype=C.c_ulonglong
        library.ZSTD_decompress.argtypes=[C.c_void_p,C.c_size_t,C.c_void_p,C.c_size_t]
        library.ZSTD_decompress.restype=C.c_size_t
    groups={};skipped=[];opened=opened_file_ids()if skip_open else set()
    for path in paths:
        status=path.stat()
        if (status.st_dev,status.st_ino)in opened:
            skipped.append(dict(source=str(path),before_bytes=status.st_size));continue
        groups.setdefault((status.st_dev,status.st_ino),[]).append(path)
    record_lock=threading.Lock()
    def one(group):
        path=group[0]
        original_status=path.stat();size=original_status.st_size
        temporary=path.with_name(path.name+'.compressing')
        data=path.read_bytes() if codec not in ('xz','gzip') or recompress else None
        if recompress:
            decoded=C.create_string_buffer(library.ZSTD_getFrameContentSize(data,len(data)))
            written=library.ZSTD_decompress(decoded,len(decoded),data,len(data))
            if library.ZSTD_isError(written):raise RuntimeError('libzstd decompression error: '+str(path))
            data=decoded.raw[:written]
        if codec=='xz':
            with temporary.open('wb') as stream:
                subprocess.run(['xz','-'+str(level),'--stdout','--',str(path)],
                               stdout=stream,check=True)
            compressed=temporary.stat().st_size
        elif codec=='gzip':
            import gzip,io,shutil
            with (io.BytesIO(data)if data is not None else path.open('rb'))as source:
                with temporary.open('wb')as raw,gzip.GzipFile(filename='',mode='wb',fileobj=raw,
                        compresslevel=level,mtime=0)as stream:
                    shutil.copyfileobj(source,stream,1024*1024)
            compressed=temporary.stat().st_size
        else:
            buffer=C.create_string_buffer(library.ZSTD_compressBound(len(data)))
            compressed=library.ZSTD_compress(buffer,len(buffer),data,len(data),level)
            if library.ZSTD_isError(compressed):raise RuntimeError('libzstd compression error: '+str(path))
            with temporary.open('wb') as stream:stream.write(buffer.raw[:compressed])
        in_place=recompress or keep_name or path.suffix in keep_suffixes
        suffix={'xz':'.xz','gzip':'.gz'}.get(codec,'.zst')
        destination=path if in_place else path.with_name(path.name+suffix)
        if not in_place and destination.exists() and not filecmp.cmp(temporary,destination,shallow=False):
            # A logical IR path must restore its current bytes. Archive the
            # previous compressed product, keeping the canonical name current.
            destination.rename(path.with_name(path.name+'.'+str(time.time_ns())+suffix))
        # Replacement retains the full raw data in its compressed format;
        # no source/output deletion command is used.
        os.replace(temporary,path)
        if not in_place:path.rename(destination)
        os.utime(destination,ns=(original_status.st_atime_ns,original_status.st_mtime_ns))
        records=[dict(source=str(path),retained=str(destination),before_bytes=size,after_bytes=compressed,
                      original_mtime_ns=original_status.st_mtime_ns)]
        for alias in group[1:]:
            retained=alias if in_place else alias.with_name(alias.name+suffix)
            if not in_place and retained.exists() and not filecmp.cmp(destination,retained,shallow=False):
                retained.rename(alias.with_name(alias.name+'.'+str(time.time_ns())+suffix))
            share(destination,alias)
            if not in_place:alias.rename(retained)
            records.append(dict(source=str(alias),retained=str(retained),before_bytes=size,
                after_bytes=compressed,shares=str(destination)))
        with record_lock:
            for row in records:record_stream.write(json.dumps(row)+'\n')
            record_stream.flush()
        return records
    import gzip
    record_path=result/('files.jsonl.gz'if codec=='gzip'else'files.jsonl')
    with (gzip.open(record_path,'at')if codec=='gzip'else record_path.open('a')) as record_stream:
        with ThreadPoolExecutor(max_workers=jobs) as pool:
            records=[]
            for group in pool.map(one,groups.values()):
                records.extend(group)
    summary=dict(files=len(records),codec=codec,level=level,before_bytes=sum(r['before_bytes'] for r in records),
        after_bytes=sum(r['after_bytes'] for r in records),volume_before=before,volume_after=volume(),
        skipped_open=skipped)
    (result/'result.json').write_text(json.dumps(summary,indent=2)+'\n')
    return summary


def restore_retained(paths,result,*,jobs,codec=None):
    """Restore referenced IR from its retained zstd or xz representation."""
    from concurrent.futures import ThreadPoolExecutor
    result=Path(result);result.mkdir(parents=True,exist_ok=True)
    library=C.CDLL('libzstd.so.1')
    library.ZSTD_getFrameContentSize.argtypes=[C.c_void_p,C.c_size_t];library.ZSTD_getFrameContentSize.restype=C.c_ulonglong
    library.ZSTD_decompress.argtypes=[C.c_void_p,C.c_size_t,C.c_void_p,C.c_size_t];library.ZSTD_decompress.restype=C.c_size_t
    library.ZSTD_isError.argtypes=[C.c_size_t];library.ZSTD_isError.restype=C.c_uint
    before=os.statvfs(result)
    def one(path):
        packed_gzip=path.with_name(path.name+'.gz')
        if codec=='gzip'or(packed_gzip.exists()and not path.with_name(path.name+'.zst').exists()and not path.with_name(path.name+'.xz').exists()):
            import gzip,shutil
            timestamp=packed_gzip.stat()
            pending=path.with_name(path.name+'.restoring')
            with gzip.open(packed_gzip,'rb')as source,pending.open('wb')as stream:
                shutil.copyfileobj(source,stream)
            size=packed_gzip.stat().st_size;written=pending.stat().st_size
            os.replace(pending,packed_gzip);packed_gzip.rename(path)
            os.utime(path,ns=(timestamp.st_atime_ns,timestamp.st_mtime_ns))
            return dict(source=str(packed_gzip),restored=str(path),before_bytes=size,after_bytes=written)
        packed_xz=path.with_name(path.name+'.xz')
        if codec=='xz' or (not path.with_name(path.name+'.zst').exists() and packed_xz.exists()):
            pending=path.with_name(path.name+'.restoring')
            with pending.open('wb') as stream:
                subprocess.run(['xz','--decompress','--stdout','--',str(packed_xz)],stdout=stream,check=True)
            size=packed_xz.stat().st_size;written=pending.stat().st_size
            os.replace(pending,packed_xz);packed_xz.rename(path)
            return dict(source=str(packed_xz),restored=str(path),before_bytes=size,after_bytes=written)
        source=path.with_name(path.name+'.zst');data=source.read_bytes()
        size=library.ZSTD_getFrameContentSize(data,len(data));buffer=C.create_string_buffer(size)
        written=library.ZSTD_decompress(buffer,size,data,len(data))
        if library.ZSTD_isError(written):raise RuntimeError('libzstd decompression error: '+str(source))
        pending=path.with_name(path.name+'.restoring')
        with pending.open('wb') as stream:stream.write(buffer.raw[:written])
        os.replace(pending,source);source.rename(path)
        return dict(source=str(source),restored=str(path),before_bytes=len(data),after_bytes=written)
    with ThreadPoolExecutor(max_workers=jobs) as pool:records=list(pool.map(one,paths))
    after=os.statvfs(result)
    summary=dict(files=len(records),before_bytes=sum(r['before_bytes'] for r in records),
        after_bytes=sum(r['after_bytes'] for r in records),
        available_before=before.f_bavail*before.f_frsize,available_after=after.f_bavail*after.f_frsize)
    (result/'files.json').write_text(json.dumps(records,indent=2)+'\n')
    (result/'result.json').write_text(json.dumps(summary,indent=2)+'\n')
    return summary
