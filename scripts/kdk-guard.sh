#!/bin/bash
# kdk-guard.sh before|after: this kernel does not use Apple's Kernel Debug Kit, and nothing may download one.
# KDKROOT is an empty, read-only folder. "before" makes it and blocks the download hosts. "after" fails if a KDK appeared.
set -euo pipefail
hosts=(download.developer.apple.com developer.apple.com release-assets.githubusercontent.com objects.githubusercontent.com)
kdks=/Library/Developer/KDKs
die() { echo "KDK GUARD FAILED: $*" >&2; exit 1; }
listing() { ls -A "$kdks" 2>/dev/null | LC_ALL=C sort || true; }
case $1 in
before)
	mkdir "$KDKROOT"
	chmod 555 "$KDKROOT"
	listing >"$SAGIT_OUT/kdks-before.txt"
	for h in "${hosts[@]}"; do printf '127.0.0.1 %s\n::1 %s\n' "$h" "$h"; done | sudo tee -a /etc/hosts >/dev/null
	sudo dscacheutil -flushcache
	sudo killall -HUP mDNSResponder || true
	for h in "${hosts[@]}"; do
		a=$(python3 -c 'import socket,sys; print(socket.gethostbyname(sys.argv[1]))' "$h")
		[[ $a == 127.0.0.1 ]] || die "$h is not blocked ($a)"
	done
	echo "KDK guard: empty KDKROOT, download hosts blocked"
	;;
after)
	[[ -d $KDKROOT && -z $(ls -A "$KDKROOT") ]] || die "KDKROOT is not an empty folder any more"
	[[ $(listing) == "$(cat "$SAGIT_OUT/kdks-before.txt")" ]] || die "something was installed in $kdks"
	[[ -z $(find /tmp/ "$RUNNER_TEMP" -maxdepth 2 \( -iname 'KDK*.dmg' -o -iname '*Debug*Kit*' \) 2>/dev/null) ]] || die "a KDK download was found"
	log=$SAGIT_OUT/kernel-build.log
	if [[ -f $log ]] && LC_ALL=C grep -anE 'FORBIDDEN DOWNLOAD|KdkSupportPkg|Installing KDK|System/Library/KernelSupport/' "$log" | cut -c1-300; then
		die "the build log above mentions a KDK download or a KDK library"
	fi
	echo "KDK guard: no KDK was downloaded or used"
	;;
*) die "usage: before|after" ;;
esac
