# Signed Debian inputs complete the small native compile/link preflight

WORK-0003, run `goal-mascot-native-staged-probes-20261207`, baseline
`9e6d4326b5a550f0443bf258b71bc1c223edc30f`. The [previous probe](mascot-native-prereqs-20261207.md)
stopped at missing Sodium and Boost headers. This run downloaded seven exact
Debian trixie amd64 archives and extracted them with `dpkg-deb -x` into a
scratch directory. No system packages were installed and no maintainer
scripts were invoked. Versions and bytes are in the
[package lock](mascot-native-staged-packages-20261207.json); they are a
reproduction input, not a recommendation to ship these versions.

## Signed provenance and observed result

APT verified the [archive release](https://deb.debian.org/debian/dists/trixie/InRelease)
using the host Debian archive keyring; repository authentication was not
disabled. A second `sqv --cleartext` verification of the same InRelease
returned three signing fingerprints. The uncompressed amd64 Packages index
matched the SHA-256 and length inside that signed release. All seven exact
archives matched their names, versions, architecture, size and SHA-256 in
that index before extraction.

The `--dev-root` flag now checks the selected headers and requires explicit
staged shared-library files inside the extracted root. It never substitutes
a similarly named host library for a missing direct staged input. The system
compiler, standard C++ headers, GMP and OpenSSL remain in use. This is a
scratch overlay, not a complete sysroot. No full transitive dependency lock,
license decision or shared-object run occurred.

```sh
python3 tools/check_mascot_native_prereqs.py --compiler g++ --cmake /path/to/cmake --dev-root /path/to/extracted/root
python3 -m unittest discover -s tests -p test_check_mascot_native_prereqs.py -v
```

All five small C++20 sources compiled and linked on the Debian Linux x86-64
host, exit 0. The [probe receipt](mascot-native-staged-probes-20261207.json)
records which three staged headers and corresponding shared files were used.
Six unit tests passed, including explicit paths, no system fallback for
missing staged direct input, and outside-root symlink rejection. No probe
executables or upstream Make/CMake were run.

Next: resolve immutable libOTe 2 build-time inputs outside the Gitlink
inventory and select an environment that can enforce offline builds.
Then pin actual consumed includes/archives, loader and transitive shared
objects before the native experiment. No MASCOT executable, peer, field,
security or privacy proof exists from these probes.
