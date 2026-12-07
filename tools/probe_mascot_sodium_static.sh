#!/usr/bin/env bash
# Exact Debian amd64 package prerequisite for a Linux-only lab. No OT is run.
set -euo pipefail

if [[ $# != 2 || $(uname -sm) != 'Linux x86_64' ]]; then
    printf '%s\n' 'Usage on Linux x86_64: probe_mascot_sodium_static.sh PINNED_DEV_DEB NEW_SCRATCH' >&2
    exit 2
fi
package="$(realpath -e -- "$1")"
scratch="$(realpath -m -- "$2")"
pin=eb6425199b9ecd4a997a834be40dbef6ccf3974da9fe6b2c07cfed5d56423c40
if [[ ! -f "$package" || $(stat -c %s -- "$package") != 184532 ||
      $(sha256sum -- "$package" | cut -d ' ' -f1) != "$pin" ]]; then
    printf '%s\n' 'The Debian Sodium development package does not match the recorded pin.' >&2
    exit 2
fi
umask 077
mkdir -- "$scratch"
cd -- "$scratch"
/usr/bin/dpkg-deb -x "$package" stage
header=stage/usr/include/sodium.h
archive=stage/usr/lib/x86_64-linux-gnu/libsodium.a
printf '%s\n' \
    "510bd520da2545bc9cfe3060230f4dffb345f1e96ccf25b53e4b8a3d73d1984b  $header" \
    "833a51696619af739e0c22f130bcdb7240bf2287f28d921c720a275c977d6eb6  $archive" \
    | /usr/bin/sha256sum -c
/usr/bin/nm -g --defined-only "$archive" > symbols.txt
for name in crypto_core_ristretto255_add crypto_scalarmult_ristretto255_base crypto_scalarmult_ristretto255; do
    grep -Eq "[[:space:]]${name}$" symbols.txt
done
if grep -Eq '[[:space:]]crypto_scalarmult(_base)?_noclamp$' symbols.txt; then
    printf '%s\n' 'Unexpected custom Montgomery symbol in the staged archive.' >&2
    exit 1
fi

cat > smoke.c <<'C'
#include <sodium.h>

int main(void)
{
    const unsigned char one[crypto_scalarmult_ristretto255_SCALARBYTES] = {1};
    const unsigned char two[crypto_scalarmult_ristretto255_SCALARBYTES] = {2};
    unsigned char g[crypto_scalarmult_ristretto255_BYTES];
    unsigned char two_g[sizeof g], added[sizeof g], scaled[sizeof g];
    if (sodium_init() < 0 ||
        crypto_scalarmult_ristretto255_base(g, one) != 0 ||
        crypto_scalarmult_ristretto255_base(two_g, two) != 0 ||
        crypto_core_ristretto255_add(added, g, g) != 0 ||
        crypto_scalarmult_ristretto255(scaled, two, g) != 0)
        return 1;
    return sodium_memcmp(two_g, added, sizeof two_g) != 0 ||
           sodium_memcmp(two_g, scaled, sizeof two_g) != 0;
}
C
/usr/bin/timeout -k 2s 20s /usr/bin/env -i PATH=/usr/bin:/bin LC_ALL=C \
    /usr/bin/cc -std=c17 -Wall -Wextra -Werror -Istage/usr/include smoke.c "$archive" -o smoke
/usr/bin/timeout -k 2s 5s /usr/bin/env -i PATH=/usr/bin:/bin LC_ALL=C ./smoke
printf '%s\n' 'Staged Ristretto static link and smoke passed; custom Montgomery symbols absent.'
