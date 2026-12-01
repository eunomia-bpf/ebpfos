"""Stream `git archive` of several trees into one gzip tar, without unpacking anything.

usage: python3 -m tools.release.source_archive OUT.tar.gz PREFIX=GIT_DIR@REV[!DIR,DIR] ...

A trailing !DIR,DIR leaves those top-level directories out of that tree.
"""
import subprocess
import sys
import tarfile


def main(out, specs):
    with tarfile.open(out, "w|gz") as dst:
        for spec in specs:
            prefix, rest = spec.split("=", 1)
            rest, _, skip = rest.partition("!")
            git_dir, rev = rest.rsplit("@", 1)
            paths = ["--", "."] + [":(exclude)" + d for d in skip.split(",") if d]
            proc = subprocess.Popen(
                ["git", "-C", git_dir, "archive", "--format=tar", "--prefix=" + prefix, rev] + paths,
                stdout=subprocess.PIPE)
            with tarfile.open(fileobj=proc.stdout, mode="r|") as src:
                for member in src:
                    if member.name == "pax_global_header":
                        continue
                    dst.addfile(member, src.extractfile(member) if member.isreg() else None)
            if proc.wait():
                sys.exit("git archive failed for " + spec)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:])
