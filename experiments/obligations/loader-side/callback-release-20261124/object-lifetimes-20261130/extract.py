"""Print selected original definitions from retained bitcode, in memory only."""
import argparse
import ctypes as C
import csv
import gzip
import hashlib
import json
from pathlib import Path

FUNCTIONS = ('ext4_alloc_inode', 'ext4_end_io_rsv_work',
             'out_of_line_wait_on_bit_lock', '__wait_on_bit_lock',
             'wake_bit_function', 'bit_wait_io', 'finish_wait',
             'prepare_to_wait_exclusive', 'jbd2_journal_update_sb_errno',
             'autoremove_wake_function')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', type=Path, default=Path('/workspaces/store/trees/edit-loop-native/raw/ext4-native-runtime-inputs-2470/ir/647.bc.zst'))
    parser.add_argument('--out', type=Path, default=Path(__file__).parent)
    parser.add_argument('--dry-run', action='store_true')
    args = parser.parse_args()
    if args.dry_run:
        print(json.dumps(dict(input=str(args.input), present=args.input.is_file(),
                              functions=FUNCTIONS, compilation=False, guest=False)))
        return
    llvm = C.CDLL('/usr/lib/llvm-18/lib/libLLVM.so')
    def api(name, returns, *arguments):
        function = getattr(llvm, name)
        function.restype, function.argtypes = returns, arguments
        return function
    P, N = C.c_void_p, C.c_size_t
    context_new = api('LLVMContextCreate', P)
    context_free = api('LLVMContextDispose', None, P)
    buffer_new = api('LLVMCreateMemoryBufferWithMemoryRangeCopy', P, P, N, C.c_char_p)
    buffer_free = api('LLVMDisposeMemoryBuffer', None, P)
    parse = api('LLVMParseBitcodeInContext2', C.c_int, P, P, C.POINTER(P))
    module_free = api('LLVMDisposeModule', None, P)
    named = api('LLVMGetNamedFunction', P, P, C.c_char_p)
    declared = api('LLVMIsDeclaration', C.c_int, P)
    printed = api('LLVMPrintValueToString', P, P)
    message_free = api('LLVMDisposeMessage', None, P)
    zstd = C.CDLL('libzstd.so.1')
    zstd.ZSTD_getFrameContentSize.argtypes = [P, N]
    zstd.ZSTD_getFrameContentSize.restype = C.c_ulonglong
    zstd.ZSTD_decompress.argtypes = [P, N, P, N]
    zstd.ZSTD_decompress.restype = N
    zstd.ZSTD_isError.argtypes = [N]
    zstd.ZSTD_isError.restype = C.c_uint
    original = args.input.read_bytes()
    decoded = C.create_string_buffer(zstd.ZSTD_getFrameContentSize(original, len(original)))
    written = zstd.ZSTD_decompress(decoded, len(decoded), original, len(original))
    if zstd.ZSTD_isError(written):
        raise ValueError('libzstd could not decode retained bitcode')
    context = context_new()
    buffer = buffer_new(decoded, written, str(args.input).encode())
    module = P()
    try:
        if parse(context, buffer, C.byref(module)):
            raise ValueError('LLVM could not parse retained bitcode')
        args.out.mkdir(parents=True, exist_ok=True)
        rows = []
        for symbol in FUNCTIONS:
            function = named(module, symbol.encode())
            if not function:
                rows.append(dict(function=symbol, status='absent', lines=0, bytes=0, sha256=''))
                continue
            value = printed(function)
            try:
                text = C.string_at(value)
            finally:
                message_free(value)
            with gzip.open(args.out / (symbol+'.ll.gz'), 'wb') as stream:
                stream.write(text)
            rows.append(dict(function=symbol, status='declaration' if declared(function) else 'definition',
                             lines=len(text.splitlines()), bytes=len(text), sha256=hashlib.sha256(text).hexdigest()))
        with (args.out / 'functions.csv').open('w', newline='') as stream:
            writer = csv.DictWriter(stream, list(rows[0]), lineterminator='\n')
            writer.writeheader()
            writer.writerows(rows)
        summary = dict(input=str(args.input), retained_bytes=len(original), decoded_bytes=written,
                       input_sha256=hashlib.sha256(original).hexdigest(),
                       functions=rows, guest=False, compilation=dict(CC=0, LD=0, AR=0),
                       scope='Original function excerpts; no modified source or compilable module emitted')
        (args.out / 'extraction.json').write_text(json.dumps(summary, indent=2)+'\n')
        print(json.dumps(summary))
    finally:
        if module: module_free(module)
        buffer_free(buffer)
        context_free(context)


if __name__ == '__main__':
    main()
