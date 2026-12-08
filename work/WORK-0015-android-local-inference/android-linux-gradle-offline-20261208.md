# Linux Android Gradle with an explicitly staged Maven repository

WORK-0015, run `goal-android-linux-offline-gradle-20261208`, source parent
`97e371cc6509645c16c83c73f15dd74d62c9323a`.

The [G114 tool canary](android-linux-sdk-staged-20261208.md) ran the
approved SDK binaries directly and did not verify Android Gradle Plugin
(AGP) discovery. This iteration adds an opt-in
[Gradle initialization script](../../tools/android-offline-maven.init.gradle)
and a public one-class fixture. The script requires Gradle offline mode,
explicitly disabled SDK installation, and an absolute readable local Maven
directory. It replaces only plugin and project dependency repositories for
this Gradle invocation. It does not retrieve or certify Maven artifacts,
activate in ordinary builds, or substitute for locked dependencies or a
complete repository.

## Inputs and procedure

- Exact SDK archives from G114, freshly staged by the same offline
  installer, with no package metadata or license files added manually.
- Gradle 8.11.1 archive from the
  [official distribution](https://downloads.gradle.org/distributions/gradle-8.11.1-bin.zip),
  verified against the existing Gradle wrapper SHA-256
  `f397b287023acdba1e9f6fc5ea72d22dd63669d59ed4a289a29b1a76eee151c6`.
- Linux Temurin JDK 17.0.21.1+2 from the
  [official release](https://github.com/adoptium/temurin17-binaries/releases/tag/jdk-17.0.21.1%2B2),
  193630735 bytes, SHA-256
  `0b0ac5eab6db6abaec68c9913bcddb31321e5da411c45073d520d9c125e6f7b4`
  matching the Adoptium asset metadata. This is the Linux canary toolchain,
  not a change to the Windows JDK lock.
- Gradle fixture configuration pins AGP 8.9.0, Build Tools 35.0.0, API 35,
  min API 26 and Java 17. The plugin and ordinary Maven dependencies have
  a separate provenance boundary from SDK package authorization.
  Stage trusted Maven artifacts in a dedicated directory before execution.

```sh
export JAVA_HOME=/absolute/jdk17
export ANDROID_HOME=/absolute/verified-sdk
export ANDROID_SDK_ROOT="$ANDROID_HOME"
/absolute/gradle-8.11.1/bin/gradle --no-daemon --offline \
  -Pandroid.builder.sdkDownload=false \
  -Dp2p.android.mavenRepo=/absolute/staged-maven \
  -I "$PWD/tools/android-offline-maven.init.gradle" \
  -p tests/fixtures/android-gradle-sdk assembleDebug
```

With the normal remote repositories, Java's proxy connection failed before
resolving the AGP marker. The opt-in script rejected an online invocation.
In offline mode with an empty Maven directory, Gradle reported the missing
pinned marker and listed only the requested local repository. No SDK
auto-install or fallback to a remote Maven repository occurred in this mode.

## Observed offline builds and product boundary

The tracked fixture ran the real pinned Gradle/AGP `assembleDebug` twice
offline (32 executed tasks in each run, 31 s and 26 s respectively). The
first build observed AGP parsing both exact staged packages as legacy
packages from their raw layout. AGP wrote two package-local `package.xml`
files itself, and no SDK license directory was created. AGP's Maven AAPT2
`8.9.0-12782657-linux` is separate from the SDK AAPT2 tested in G114.

A second run used a fresh Gradle cache and only the
[recorded staged Maven files](android-linux-gradle-canary-maven-20261208.json)
(687 files, 108056425 bytes). That receipt lists official origins, paths,
sizes and SHA-256 measured on the staged bytes. It includes metadata beyond
the actual selected binaries. It is not a curated minimum, does not certify
all transitive provenance and does not cover the product's dependencies.
Rehydration means obtaining those public files from their listed origins
and comparing sizes/hashes before enabling the offline build; no binaries
are committed.

The 6,865-byte APK from the first run was debuggable, package
`org.p2pai.sdkcanary`, min/API target 26/35, with DEX, resources and a
verified v2 signature. Its observed SHA-256 was
`c318d990ba3163d77247229c7ae5292a90534e11e7768e8c1eacb66bdfb29e71`.
The separate replay APK also passed signature and alignment checks.
Fresh debug keys may change the APK bytes; neither APK was installed or
shared.

Using the same offline init on the actual repository, the first missing
product dependency was the Kotlin Android Gradle plugin marker
`org.jetbrains.kotlin.android:org.jetbrains.kotlin.android.gradle.plugin:2.0.21`.
Its Compose plugin and locked app dependencies must be staged before
product Kotlin compilation and before the existing Qwen/Rust packaging
path. No repository APK, product execution, LAN or independent review was
demonstrated.
