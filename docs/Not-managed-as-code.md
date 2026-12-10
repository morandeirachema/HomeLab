# Not managed as code

## Subscriptions

| Service | Used on | Setup |
|---|---|---|
| Claude | Mac mini app, Claude Code on the laptop | Sign in per device |
| Google Antigravity | Mac mini (`antigravity-ide` cask) | Sign in with the Google account |
| Obsidian Sync (optional) | Phone and laptop | Enable in Obsidian |

Don't write account emails, tokens or API keys into the repo or the wiki.

## LG C5 TV (webOS) and YouTube ads

The TV runs webOS and the YouTube app is signed by Google, so the cluster can't change it. Options, roughly from most to least effective:

1. **YouTube AdFree (unofficial, webOS homebrew).** Installed through Developer Mode with the webOS Dev Manager. Project: `webosbrew/youtube-webos`. Developer Mode sessions expire, updates can break it, and it breaks YouTube's terms.
2. **A separate streaming box** (Google TV or Android TV) running an ad-blocking YouTube client such as SmartTube. Leaves the TV untouched. No confirmed current SmartTube build for webOS was found.
3. **Casting from a browser with uBlock Origin.** Works while a phone or PC is running.

DNS blocking on the Pi-hole removes only some ads, because ads and video share YouTube's servers. See [DNS (Pi-hole)](DNS-Pi-hole.md).
