# Instagram setup (Meta Graph API)

`bin/studio publish` posts a finished reel through Meta's official Content Publishing API. It uploads the MP4
straight from disk (resumable upload), so the video never needs a public URL. One-time setup, done by the account
owner — Meta's screens change often, so check each step against Meta's current documentation:
<https://developers.facebook.com/docs/instagram-platform/content-publishing/>.

1. **Professional account.** In the Instagram app: Settings → Account type and tools → switch to a
   *Business* (or *Creator*) account.
2. **Facebook Page + Business portfolio.** Link the Instagram account to a Facebook Page, and have both in a
   Meta Business portfolio (business.facebook.com). Publishing with the Instagram-Login flavour of the API does not
   need the Page; the Facebook-Login flavour does.
3. **Meta app.** At developers.facebook.com → My Apps → Create app → type *Business*. Add the Instagram product
   (use case: manage content on Instagram). While the app is in development mode it can publish to accounts that
   have a role on the app — your own account — without App Review.
4. **Permissions.** Facebook Login: `instagram_basic`, `instagram_content_publish`, `pages_show_list`,
   `pages_read_engagement`. Instagram Login: `instagram_business_basic`, `instagram_business_content_publish`.
5. **Token.** For a token that does not expire, create a *system user* in the Business portfolio
   (Settings → Users → System users), give it the app and the Instagram account as assets, and generate a token
   with the permissions above. A user token from the Graph API Explorer works too but lasts 60 days at most.
6. **Account id.** Facebook Login: `GET /me/accounts?fields=instagram_business_account{id,username}` with the token.
   Instagram Login: `GET https://graph.instagram.com/me?fields=user_id,username`.
7. **`.env`.**
   ```
   META_IG_USER_ID=<the numeric id>
   META_ACCESS_TOKEN=<the token>
   META_GRAPH_HOST=graph.facebook.com     # graph.instagram.com for Instagram Login tokens
   ```
8. **Check.** `bin/studio limit` returns your publishing quota usage. Then `bin/studio publish <project> <reel>`
   shows a dry run; add `--yes` to publish.

Limits to know: an account can publish a limited number of posts through the API per rolling 24 hours (50 at
the time of writing — `bin/studio limit` shows the real figure); a caption has at most 2,200 characters and
30 hashtags; containers that are not published expire after 24 hours.
