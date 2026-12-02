# XNU for the Xiaomi Mi 6 (sagit): Xcode 16 kernel build

Patches and build scripts that compile Apple's open-source XNU kernel (`xnu-8796.141.3`) for the Snapdragon 835 in the Xiaomi Mi 6. This is a hobby port for a phone its owner boots from RAM. Nothing here flashes a phone.

**This repository builds with Xcode 16.0.** The reference builds of this port use Xcode 15.0, which GitHub's runners no longer have. Everything built here is labelled `XCODE16`: the file names, the report and the kernel's version line. An Xcode 16 kernel counts as untested until it has booted on the phone.

## What is here

| Path | Contents |
|---|---|
| `patches/` | The patch series, the same bytes as in the Xcode 15 builds. `patches.sha256` lists them. |
| `compat-xcode16/` | Build compatibility only. One patch: the `kernelContent` field from Apple's later open-source XNU. |
| `scripts/` | Fetch and patch the sources, check them, keep KDK downloads out, list errors, pack the kernel. |
| `expected-source.sha256` | Hashes of the most important source files after patching. The build stops if one differs. |
| `.github/workflows/xnu-xcode16.yml` | The build. It only starts by hand (Actions, Run workflow). |

## What is not here

No iOS files, no IPSW, no Xcode, no Kernel Debug Kit, no phone firmware and no boot images. The build fetches public source code from GitHub and bearssl.org at fixed commits or release tags, and uses the Xcode that GitHub's runner already has.

**No KDK.** XNU links KDK libraries only for a few Apple machine types, not for this one. `KDKROOT` is an empty folder, the KDK download is cut out of the build script, its download hosts are blocked, and the run fails if a KDK shows up anyway.

**UFS write block.** Patch `0196` makes the kernel refuse every command that could write to the phone's storage. The build stops if that patch or the file it changes is different, or if the finished kernel lacks it.

## Result

The run's `sagit-XCODE16-kernel` artifact holds `kernel.development.sweet.XCODE16`, the build log, the list of source hashes, a report and `SHA256SUMS`. If the build fails, the run page lists each different compiler error once.

## Licences

See [LICENSES.md](LICENSES.md).
