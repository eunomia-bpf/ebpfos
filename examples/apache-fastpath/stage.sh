#!/bin/sh
# Stage Apache 2.4 and wrk 4.2.0 as ./payload. The bundle rootfs carries neither.
# Host tools: apt-get (download only), dpkg-deb, curl, make, gcc. Nothing is installed.
set -eu
cd "$(dirname "$0")"
rm -rf payload .stage
mkdir -p .stage/debs .stage/root payload/usr/sbin payload/usr/local/bin payload/usr/lib/apache2/modules
(cd .stage/debs && apt-get download apache2-bin libapr1t64 libaprutil1t64 libpcre2-8-0 libuuid1)
for deb in .stage/debs/*.deb; do dpkg-deb -x "$deb" .stage/root; done
cp .stage/root/usr/sbin/apache2 payload/usr/sbin/
for module in mpm_event authz_core dir; do
  cp .stage/root/usr/lib/apache2/modules/mod_$module.so payload/usr/lib/apache2/modules/
done
cp -a .stage/root/usr/lib/x86_64-linux-gnu payload/usr/lib/
curl -fsSL https://github.com/wg/wrk/archive/refs/tags/4.2.0.tar.gz | tar -xz -C .stage
make -C .stage/wrk-4.2.0 -j4 > .stage/wrk-build.log 2>&1
cp .stage/wrk-4.2.0/wrk payload/usr/local/bin/
du -sh payload
