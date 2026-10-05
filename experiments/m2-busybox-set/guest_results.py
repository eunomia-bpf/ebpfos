"""Read installed providers from execution logs; no compiler dependencies."""

import base64
import gzip
import re
import zlib


def decode_console(log):
    """Decode gzip console frames, retaining case markers interrupted by transport."""
    recovery = []

    def frame(match):
        output, encoded, noise, errors = [], [], [], []

        def flush():
            if not encoded:
                return
            try:
                data = base64.b64decode("".join(encoded), validate=True)
                output.append(gzip.decompress(data).decode(errors="replace"))
            except (ValueError, OSError, EOFError, zlib.error) as error:
                errors.append(str(error))
                output.append("CONSOLE_DECODE_FAIL " + str(error) + "\n")
            encoded.clear()

        for line in match[1].splitlines():
            if re.fullmatch(r"[A-Za-z0-9+/=]+", line):
                encoded.append(line)
            elif line:
                # RCU printk can interrupt a base64 line. Keep its payload
                # prefix and the warning; accept recovery only via gzip CRC.
                interrupted = re.fullmatch(r"([A-Za-z0-9+/=]*?)(rcu:.*)", line)
                if interrupted:
                    encoded.append(interrupted[1])
                    line = interrupted[2]
                if line == "F_LOG_GZIP_BEGIN" or "F_CASE_" in line:
                    flush()
                noise.append(line)
                if line != "F_LOG_GZIP_BEGIN":
                    output.append(line + "\n")
        flush()
        decoded = "".join(output)
        if noise or errors:
            recovery.append({"console_lines": noise, "errors": errors,
                             "objects": re.findall(r"(?m)^OBJECT (.+)$", decoded),
                             "crc_checked": not errors})
        return decoded

    decoded = re.sub(r"F_LOG_GZIP_BEGIN\n(.*?)F_LOG_GZIP_END", frame,
                     log.replace("\r\n", "\n"), flags=re.S)
    return decoded, recovery


def stock_cases(log):
    """Index loader cases once, including object boundaries split by printk."""
    cases, current, start, offset = {}, None, None, 0
    for line in log.splitlines(keepends=True):
        begin = re.search(r"F_CASE_BEGIN (\d+)__unit__closure", line)
        obj = re.search(r"^(?:OBJECT |libbpf: (?:loading object from|license of) )"
                        r"/objects/(\d+)__unit__closure\.o(?:\s|$)", line)
        marker = begin or obj
        if marker and marker[1] != current:
            if current is not None:
                cases.setdefault(current, log[start:offset])
            current, start = marker[1], offset
        end = re.search(r"F_CASE_END (\d+)__unit__closure(?:\s|$)", line)
        if end and end[1] == current:
            cases.setdefault(current, log[start:offset])
            current, start = None, None
        offset += len(line)
    if current is not None:
        cases.setdefault(current, log[start:])
    return cases


def enabled_from_log(log, candidates=None):
    # printk can split ENABLED records; the final provider summary supplies
    # the same names independently. Check against the observed total.
    enabled = set(re.findall(r"(?m)^COMPOSED_ENABLED symbol=(\S+)", log))
    enabled.update(name for name, provider in re.findall(
        r"(?m)^COMPOSED_PROVIDER symbol=(\S+)[^\n]*?\bprovider=(\d+)\b", log)
        if int(provider))
    results = re.findall(
        r"(?m)^COMPOSED_RESULT\b[^\n]*\bsubstituted=(\d+)\b", log)
    if not results or len(enabled) != int(results[-1]):
        raise ValueError("guest provider list does not match substituted count")
    if candidates is not None and enabled - set(candidates):
        raise ValueError("guest enabled objects outside the reported selection")
    return enabled
