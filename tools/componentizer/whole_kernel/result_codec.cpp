// SPDX-License-Identifier: GPL-2.0-only
// Compress completed experiment records; never changes BPF code or verdicts.
#include <zstd.h>
#include <zlib.h>
#include <cstdio>
#include <cstring>
#include <vector>

static bool write(const void *data, size_t size) {
  return fwrite(data, 1, size, stdout) == size;
}

static int encode() {
  auto *context = ZSTD_createCCtx();
  if (!context) return 1;
  // Completed verifier logs repeat whole earlier traces at larger diagnostic
  // capacities. Retain those bytes while matching across a 128-MiB window;
  // this compressor runs after all loads and changes no verifier work limit.
  bool parameters =
      !ZSTD_isError(ZSTD_CCtx_setParameter(context, ZSTD_c_compressionLevel, 6)) &&
      !ZSTD_isError(ZSTD_CCtx_setParameter(context, ZSTD_c_checksumFlag, 1)) &&
      !ZSTD_isError(ZSTD_CCtx_setParameter(context, ZSTD_c_enableLongDistanceMatching, 1)) &&
      !ZSTD_isError(ZSTD_CCtx_setParameter(context, ZSTD_c_windowLog, 27));
  if (!parameters) { ZSTD_freeCCtx(context); return 1; }
  std::vector<char> input(ZSTD_CStreamInSize()), output(ZSTD_CStreamOutSize());
  bool done = false, ok = true;
  while (!done && ok) {
    size_t size = fread(input.data(), 1, input.size(), stdin);
    if (ferror(stdin)) { ok = false; break; }
    done = feof(stdin);
    ZSTD_inBuffer source{input.data(), size, 0};
    size_t remaining;
    do {
      ZSTD_outBuffer target{output.data(), output.size(), 0};
      remaining = ZSTD_compressStream2(context, &target, &source,
                                      done ? ZSTD_e_end : ZSTD_e_continue);
      if (ZSTD_isError(remaining) || !write(output.data(), target.pos)) {
        ok = false; break;
      }
    } while (source.pos < source.size || (done && remaining));
  }
  ZSTD_freeCCtx(context);
  return ok && fflush(stdout) == 0 ? 0 : 1;
}

// Keep the existing gzip-tar raw format and report readers. Transcode on the
// host after transport, preserving every uncompressed byte and frame checksum.
static int decode() {
  auto *context = ZSTD_createDCtx();
  z_stream gzip{};
  if (!context || deflateInit2(&gzip, 6, Z_DEFLATED, 15 + 16, 8,
                              Z_DEFAULT_STRATEGY) != Z_OK) {
    ZSTD_freeDCtx(context); return 1;
  }
  std::vector<char> input(ZSTD_DStreamInSize()), plain(ZSTD_DStreamOutSize());
  std::vector<unsigned char> output(65536);
  bool ended = false, ok = true;
  auto compress = [&](size_t size, int flush) {
    gzip.next_in = reinterpret_cast<Bytef *>(plain.data());
    gzip.avail_in = size;
    int result;
    do {
      gzip.next_out = output.data(); gzip.avail_out = output.size();
      result = deflate(&gzip, flush);
      if ((result != Z_OK && result != Z_STREAM_END) ||
          !write(output.data(), output.size() - gzip.avail_out)) return false;
    } while (gzip.avail_in || gzip.avail_out == 0 ||
             (flush == Z_FINISH && result != Z_STREAM_END));
    return true;
  };
  while (ok) {
    size_t size = fread(input.data(), 1, input.size(), stdin);
    if (ferror(stdin)) { ok = false; break; }
    if (!size) break;
    if (ended) { ok = false; break; }
    ZSTD_inBuffer source{input.data(), size, 0};
    while (source.pos < source.size) {
      ZSTD_outBuffer target{plain.data(), plain.size(), 0};
      size_t remaining = ZSTD_decompressStream(context, &target, &source);
      if (ZSTD_isError(remaining) || !compress(target.pos, Z_NO_FLUSH)) {
        ok = false; break;
      }
      if (!remaining) {
        ended = true;
        if (source.pos != source.size) ok = false;
        break;
      }
    }
  }
  ok = ok && ended && compress(0, Z_FINISH);
  deflateEnd(&gzip); ZSTD_freeDCtx(context);
  return ok && fflush(stdout) == 0 ? 0 : 1;
}

int main(int argc, char **argv) {
  if (argc != 2) return 2;
  int result = !strcmp(argv[1], "encode") ? encode() :
               !strcmp(argv[1], "decode") ? decode() : 2;
  if (result) fprintf(stderr, "result codec: failed %s stream\n", argv[1]);
  return result;
}
