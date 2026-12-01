# Instagram setup (Meta Graph API)

optea-studio publishes reels through Meta's official Content Publishing API and reads their insights. It uploads
the MP4 straight from disk (resumable upload), so the video never needs a public URL — that upload is documented for
the **Facebook Login** flavour of the API (`graph.facebook.com`, an Instagram professional account linked to a
Facebook Page), which is what this guide sets up. Meta's screens change often: check each step against
<https://developers.facebook.com/docs/instagram-platform/content-publishing/>.

What you end up with in `.env`:

```
META_ACCESS_TOKEN=<system-user token, never expires>
META_IG_USER_ID=<numeric id, from `bin/studio meta-accounts`>
META_GRAPH_HOST=graph.facebook.com
```

## 1. Account and Page (probably done already)

If you already use Meta Business Suite with the Instagram account, this is done. Otherwise: switch the Instagram
account to *Business* (Settings → Account type and tools), link it to a Facebook Page, and have both in a Meta
Business portfolio (business.facebook.com → Settings → Accounts).

## 2. A Meta app

developers.facebook.com → My Apps → **Create app** → use case *Other* → type **Business** → connect it to your
business portfolio. In the app, add the product **Instagram** and choose *API setup with Facebook login*. Leave it
in development mode: an app used only with your own business's assets does not need App Review.

## 3. A system user and its token (does not expire)

business.facebook.com → Settings → Users → **System users** → Add (role *Admin*). Then on that system user:

1. **Assign assets**: the app (full control), the Facebook Page, and the Instagram account (content and insights).
2. **Generate new token** → choose the app → expiration **Never** → permissions:
   `instagram_basic`, `instagram_content_publish`, `instagram_manage_insights`, `pages_show_list`,
   `pages_read_engagement`, `business_management`.
3. Copy the token into `.env` as `META_ACCESS_TOKEN=…` (do not paste it anywhere else).

## 4. The account id

```bash
bin/studio meta-accounts
```

prints `page «…» instagram @… META_IG_USER_ID=…` for every Page the token reaches. Copy that line's id into `.env`.

## 5. Check

```bash
bin/studio limit          # publishing quota used in the last 24 h: proves the token and the id work
bin/studio metrics        # insights of the account's reels -> metrics.csv
```

## 6. The timer that publishes the agenda

```bash
scripts/install-timer.sh            # systemd user timer: `bin/studio due` every 5 min inside STUDIO_WINDOW
systemctl --user list-timers optea-studio-due.timer
loginctl enable-linger "$USER"      # optional: keep it running when you are logged out
```

The machine must be on during the window. A slot it misses moves to the next free day.

Limits to know: an account can publish a limited number of posts through the API per rolling 24 hours
(`bin/studio limit` shows the real figure); a caption has at most 2,200 characters and 30 hashtags; containers that
are not published expire after 24 hours. The Instagram-Login flavour (`graph.instagram.com`) also works for
`metrics`, but its publishing takes only a public video URL, so `publish`/`due` need Facebook Login.
