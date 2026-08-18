# Clip Autoposter

Splits a source video into ~1 minute clips and auto-posts them to Instagram
Reels and TikTok on a schedule, with a Streamlit front end.

## ⚠️ Before you use this

This is built for content you have the rights to post — your own footage,
licensed footage, or public domain films (e.g. from archive.org). Posting
copyrighted movie clips without permission is copyright infringement and
will likely get flagged/removed by the platforms regardless. The source
allowlist in `config.py` (`ALLOWED_SOURCE_DOMAINS`) is intentionally
restrictive — only add a domain there if you have the rights to what's on it.

## Setup

```bash
pip install -r requirements.txt
# ffmpeg must be installed and on PATH (e.g. `apt install ffmpeg` / `brew install ffmpeg`)

cp .env.example .env
# fill in .env with your own credentials (see below)
```

### Instagram credentials
1. Convert your IG account to a Business or Creator account, link it to a
   Facebook Page.
2. Create an app at https://developers.facebook.com, add the Instagram
   Graph API product, and request the `instagram_content_publish`
   permission (App Review needed for non-test users).
3. Get a long-lived access token and your IG Business Account ID, put them
   in `.env` as `IG_ACCESS_TOKEN` / `IG_BUSINESS_ACCOUNT_ID`.

### TikTok credentials
1. Register at https://developers.tiktok.com, create an app, request
   Content Posting API access.
2. Complete the OAuth flow for your account to get an access token, put it
   in `.env` as `TIKTOK_ACCESS_TOKEN`.
3. `privacy_level` in `posters/tiktok.py` defaults to `SELF_ONLY` — TikTok
   requires this until your app passes review for public posting.

### Public hosting for clips
Both platforms' APIs pull the video from a public URL rather than accepting
a direct byte upload for this flow. Point `PUBLIC_CLIP_BASE_URL` in `.env`
at any static file host (S3 + CloudFront, Cloudflare R2, nginx server, etc.)
that serves the `clips/` directory this app writes to.

## Run

```bash
streamlit run app.py
```

Then, in the browser UI:
1. **Add video** — paste an allowed URL or upload your own file, set a
   caption template and posting cadence.
2. The app downloads (if URL) → splits into clips with ffmpeg → queues them
   in SQLite with staggered `scheduled_for` times.
3. A background scheduler (APScheduler) checks the queue every
   `POST_INTERVAL_MINUTES` and posts the next due clip to both platforms.
4. **Queue** tab shows status per clip (posted / pending / errors).

## Project structure

```
app.py              Streamlit UI
config.py            Central settings (.env-backed)
db.py                SQLite models (Job, Clip)
downloader.py         Fetches source video (allowlisted URLs or local upload)
splitter.py           ffmpeg-based fixed-length clip splitting
scheduler.py           Background job that posts due clips
posters/instagram.py    Meta Graph API Reels posting
posters/tiktok.py       TikTok Content Posting API posting
```

## Notes / limitations

- This scaffold uses SQLite + APScheduler for simplicity; for a
  multi-account or high-volume setup you'd want a real task queue
  (Celery/RQ) and a proper object store instead of a local `clips/` folder.
- Neither platform's automated posting is "set and forget" risk-free —
  expect to handle token refresh, occasional API errors, and each
  platform's content/spam policies.
