# Pocket Option signal bot

Telegram Mini App, deployed on Vercel. It gives signals only and never places trades. Signals are untested and can lose.

Set these in Vercel, never in the code: `TG_TOKEN`, `TG_USER_ID`, `PO_SSID`, `WEBHOOK_SECRET`.

After deploying, open `/api/webhook` once to register the bot.

Pushes to `main` deploy automatically once the repository is connected in Vercel.
