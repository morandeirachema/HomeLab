# LG C5 (webOS) — YouTube ads

Not configurable as code: the TV runs webOS and the YouTube app is signed by Google, so there is no supported way to ad-block it from the cluster.

Options, in order of effectiveness:

1. **YouTube Premium** — the only option that is fully supported.
2. **Dedicated streaming box** (Google TV / Android TV, e.g. a Shield or a cheap box) on the TV's network, running an ad-blocking YouTube client such as SmartTube. Install is a manual step, so confirm before doing it.
3. **DNS blocking (Pi-hole / AdGuard Home on the cluster)** — only partially effective. YouTube serves ads and video from the same infrastructure, so DNS blocking removes some ads but not most. Useful for other devices.
4. **Casting from a browser with uBlock Origin** — works, but a phone or PC must be running.

Terms of service: ad blocking on YouTube violates its terms and can break at any time.
