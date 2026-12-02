#!/bin/bash
# Check the finished kernel and pack it, labelled as an Xcode 16 build everywhere.
set -euo pipefail
die() { echo "STOP: $*" >&2; exit 1; }
python3 "$SAGIT_REPO/scripts/audit.py" after "$SAGIT_WORK/xnu" "$SAGIT_OUT"
kernel=$SAGIT_WORK/fakeroot/System/Library/Kernels/kernel.development.sweet
[[ -s $kernel ]] || die "no kernel was built"
for s in "WRITE BLOCK refused op" "ufsrw ignored, this kernel is built with the write block" "SAGIT UFS PROBE" \
	"$KERNEL_BUILDER:$KERNEL_BUILD_OBJROOT"; do
	LC_ALL=C grep -aqF "$s" "$kernel" || die "the kernel lacks the text: $s"
done
r=$SAGIT_OUT/sagit-XCODE16-kernel
mkdir "$r"
cp "$kernel" "$r/kernel.development.sweet.XCODE16"
cp "$SAGIT_OUT/source-tree.json" "$r/"
gzip -9c "$SAGIT_OUT/kernel-build.log" >"$r/kernel-build-XCODE16.log.gz"
cat >"$r/REPORT-XCODE16.txt" <<REPORT
XCODE 16 BUILD. Not the Xcode 15.0 reference build. Never booted on the phone when this was written.
Toolchain:
$(xcodebuild -version)
$(xcrun clang --version | sed -n 1p)
macOS SDK $(xcrun --sdk macosx --show-sdk-version)
Runner: macOS $(sw_vers -productVersion) ($(sw_vers -buildVersion))
KDK: none, KDKROOT was an empty folder
Version text in the kernel: $KERNEL_BUILDER:$KERNEL_BUILD_OBJROOT
Repository commit: ${GITHUB_SHA:-unknown}
Extra source changes against the Xcode 15 bundle:
$(cd "$SAGIT_REPO/compat-xcode16" && shasum -a 256 -- *)
REPORT
(cd "$r" && shasum -a 256 -- * >SHA256SUMS && cat SHA256SUMS REPORT-XCODE16.txt)
