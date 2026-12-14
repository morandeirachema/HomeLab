# Not managed as code

Three things in the lab can't be described in this repository: the subscriptions, the TV, and the Wallix appliances' own configuration ([Deferred: Wallix](Deferred-Wallix.md)).

## Subscriptions

Record the plan and the owner here, not the credentials.

| Service | Used on | Setup |
|---|---|---|
| Claude (Pro or Max) | Mac mini desktop app, Claude Code on the laptop and the Mac mini | Sign in once per device |
| Google Antigravity | Mac mini (`antigravity-ide` cask in the Brewfile), the laptop if used | Sign in with the Google account |
| Obsidian Sync (optional) | Phone and laptop access to the notes | Enable in Obsidian's settings. It copies the notes to Obsidian's servers, which the second brain otherwise never does ([privacy](../brain/_brain/docs/privacy.md)) |

- Don't write account emails, tokens or API keys into the repo. Secrets that code needs go through SOPS ([Secrets](Secrets.md)).
- The local models (Qwen on Ollama) need no subscription: they run on the Mac mini.

## LG C5 TV (webOS) and YouTube ads

The TV runs webOS and the YouTube app is signed by Google, so the cluster can't change it. Options, roughly from most to least effective:

1. **YouTube AdFree (unofficial, webOS homebrew).** An IPK installed through Developer Mode with the webOS Dev Manager. Project: [webosbrew/youtube-webos](https://github.com/webosbrew/youtube-webos/releases).
   - Developer Mode sessions expire, and the app can disappear when one ends, so it has to be renewed.
   - A YouTube or webOS update can break it. Check the project's releases before installing.
   - It breaks YouTube's terms of service.
2. **A separate streaming box** (Google TV or Android TV) with an ad-blocking YouTube client such as SmartTube. The TV itself isn't modified. No confirmed current SmartTube build for webOS was found.
3. **Casting from a browser with uBlock Origin.** Works while a phone or PC is running.

What doesn't work well:

- **DNS blocking on the Pi-hole** removes only some ads, because YouTube serves ads and video from the same servers. The Pi-hole still helps every other device ([DNS (Pi-hole)](DNS-Pi-hole.md)).
- **Debloat scripts for webOS** disable features; they don't block YouTube's playback ads.

The sources behind this were mostly from March 2026 or earlier, so check the webosbrew project before relying on any option.
