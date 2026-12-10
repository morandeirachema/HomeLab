# LG C5 (webOS) — YouTube ads

Not configurable as code: the TV runs webOS and the YouTube app is signed by Google, so the cluster can't change it.

## Options on webOS

1. **YouTube Premium.** The only fully supported option. Removes ads in the native app on the TV.
2. **YouTube AdFree (unofficial, webOS homebrew).** An IPK installed through Developer Mode with the webOS Dev Manager. Project: [webosbrew/youtube-webos](https://github.com/webosbrew/youtube-webos/releases). Caveats from the sources I found:
   - Developer Mode sessions expire. The app can disappear when the session ends, so it has to be renewed.
   - It can stop working after a YouTube or webOS update. Check the project's releases before installing.
   - It breaks YouTube's terms of service, and it's a manual install (not code).
3. **Dedicated streaming box** (Google TV / Android TV) with an ad-blocking YouTube client such as SmartTube, on the TV's network. The TV itself isn't modified. Confirm the install before doing it.
4. **Casting from a browser with uBlock Origin.** Works, but a phone or PC must be running.

## What doesn't work well

- **DNS blocking (Pi-hole on the NAS).** Removes only some ads. YouTube serves ads and video from the same infrastructure. Pi-hole still helps other devices. See [`dns/README.md`](../dns/README.md).
- **Debloat scripts for webOS.** They disable features; they don't block YouTube playback ads.

## Status

I didn't find a confirmed current SmartTube build for webOS. Sources were mostly from March 2026 or earlier, so check the webosbrew project before relying on any option.
