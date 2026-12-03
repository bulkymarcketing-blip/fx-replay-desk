# FX Replay Desk

A forex replay trainer: a year of real M15 candles (Nov 2025 – Nov 2026) for 10 major pairs,
revealed one candle at a time so you can practise reading price and placing trades with practice money.

Open the site, press Play (or Space), and trade from the order ticket or by right-clicking the chart.

## Using it on any device

- It is a normal website: no account, no sign-in.
- **Install it:** on a phone, open the site and use *Add to Home Screen* (iPhone: Share → Add to Home Screen;
  Android Chrome: ⋮ → Install app). On a computer, Chrome and Edge show an install icon in the address bar.
- **Offline:** after the first visit the page and all price history are kept on the device, so it opens without internet.
- **Your progress is saved in that browser only.** To move it to another device, or to keep a copy,
  use **Settings → Backup → Save backup**, then **Restore…** on the other device.
  Phones can clear website storage for sites you haven't opened in a while, so installing it and
  saving a backup now and then is the safe habit.

## Files

- `app.src.html` — the app (the one file to edit). It also runs as a Claude artifact.
- `build.py` — builds the website into `docs/` (`python build.py`): adds install details, icons and offline support.
- `docs/` — the published website. `docs/data/*.json` holds the price history.

## Price data

Bid prices from FXCM's public candle archive, with 3 May – 7 Aug 2026 filled from Dukascopy's historical
data feed (the two sources agree within about half a pip). For practice only; not for real trading decisions.
