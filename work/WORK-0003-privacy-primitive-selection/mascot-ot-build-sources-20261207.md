# Selected libOTe 2 build-time source pins

WORK-0003, run `goal-mascot-ot-build-sources-20261207`, baseline
`59de40e83b0e2cf142581397af5396396d818e92`. The [root source lock](mascot-native-source-lock-20261207.md)
covered committed Gitlinks; that inventory did not cover CMake retrieval.
The [new source receipt](mascot-ot-build-sources-20261207.json) binds the
chosen libOTe 2 and its cryptoTools source plus three selected build-time
fetch edges at exact commit/tree and audited CMake byte hashes.

| Source edge | Exact candidate |
| --- | --- |
| cryptoTools → coproto | `8dce3918b06c80dbcd65baeb899f1a694433f926` |
| coproto → macoro | `ee5fa61a9bc2e4cd4cdddea8d4a6485332e8d58e` |
| coproto → function2 | `02ca99831de59c7c3a4b834789260253cace0ced` |

These objects were obtained from the upstream repositories documented in
the lock, not substituted with remote HEADs. The checker validates a local
folder containing named pristine Git checkouts of `libOTe2`, `cryptoTools`,
`coproto`, `macoro` and `function2` and never invokes CMake or networking.
The three edges are not the full configure-time resolution. Optional
library branches, test-only dependency choices (including function2's
googletest Gitlink, recorded but not populated here), staged Debian ABI,
runtime loading, flags and licensing decisions remain separate.
The scope does not include libOTe 1, any unreviewed alternate ref, or
an approval to use previously staged packages in production.

## Why a populated directory does not suffice

In the pinned [cryptoTools retrieval recipe](https://github.com/mkskeller/cryptotools/blob/f70175e0cbd36b808475c0c1bbf585304e43d3d0/thirdparty/getCoproto.cmake),
the default `GIT_TAG` is the coproto commit ID, but the code tests
`git show-ref --tags [commit] --quiet`; status nonzero leads to a Git fetch
before checkout. The intended commit object was present (confirmed with
`git cat-file -t`), yet the exact local tag probe returned 1. This was an
observation of the branch condition; no CMake or fetch triggered by that
recipe ran. Do not invent a tag to satisfy it or presume a populated cache
prevents retrieval. Next: review an explicit fetch-off resolution using
verified local sources, with unpinned fallbacks and unexpected dependencies
rejected under real offline isolation. Record effective options and actual
link/runtime closure before any bounded authorized protocol experiment.

```sh
python3 tools/check_mascot_ot_sources.py /path/to/selected-local-checkouts
python3 -m unittest discover -s tests -p test_check_mascot_ot_sources.py -v
```

Local pristine check exited 0; a deliberately altered scratch CMake file
caused exit 2 with no positive receipt. Restoring it returned exit 0.
Three unit tests passed. No native build, VM/party, approved backend or
privacy evidence.

The separate [lower build probe](mascot-lower-ot-build-20261207.md) now
exercises configuration and archives for function2/Macoro/coproto only.
It does not upgrade the source lock to full libOTe or privacy evidence.
