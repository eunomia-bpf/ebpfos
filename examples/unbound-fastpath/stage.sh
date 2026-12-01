#!/bin/sh
# Stage Unbound and DNSperf as ./payload. The bundle rootfs carries neither.
# Host tools: apt-get (download only) and dpkg-deb. Nothing is installed.
set -eu
cd "$(dirname "$0")"
rm -rf payload .stage
mkdir -p .stage/debs .stage/root payload/usr/sbin payload/usr/bin payload/usr/lib
(cd .stage/debs && apt-get download unbound dnsperf libldns3t64 libevent-2.1-7t64 libhiredis1.1.0 \
  libprotobuf-c1 libnghttp2-14 libpython3.12t64 libsystemd0 libgcrypt20 liblz4-1 libgpg-error0)
for deb in .stage/debs/*.deb; do dpkg-deb -x "$deb" .stage/root; done
cp .stage/root/usr/sbin/unbound payload/usr/sbin/
cp .stage/root/usr/bin/dnsperf payload/usr/bin/
cp -a .stage/root/usr/lib/x86_64-linux-gnu payload/usr/lib/
du -sh payload
