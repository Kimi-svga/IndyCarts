# 🏎️ Indy Carts

**A Telegram card game for IndyCar fans.**

Collect driver cards, trade on the market, compete in PvP seasons, and build a clan. The repository also includes a TypeScript/Vite mini app.

[![License: MIT](https://img.shields.io/github/license/Kimi-svga/IndyCarts.svg)](https://github.com/Kimi-svga/IndyCarts/blob/main/LICENSE)
![Python 3.12](https://img.shields.io/badge/Python-3.12-3776AB.svg?logo=python&logoColor=white)
![Telegram bot](https://img.shields.io/badge/Telegram-bot-26A5E4.svg?logo=telegram&logoColor=white)
![GitHub issues](https://img.shields.io/github/issues/Kimi-svga/IndyCarts.svg)

## About

Indy Carts is an unofficial fan project by **P4/9 Development**.

- [Telegram bot](https://t.me/IndyCarts_Bot)
- [Telegram channel](https://t.me/IndyCarts)
- [Report a bug](https://github.com/Kimi-svga/IndyCarts/issues)

> Indy Carts is not affiliated with IndyCar, its teams, drivers, or rights holders. The cards use original fan artwork.

## What is inside

- **Cards and collection:** seven rarities, drops, merging, crafting, limited editions, and collection progress.
- **Bot collection:** fixed five-card browsing rows, compact emoji actions, and rarity, team, and duplicate filters.
- **Market and trading:** live prices, price history, player trades, and auctions.
- **PvP:** monthly seasons, Elo rating, card or coin stakes, and season rewards.
- **Clans:** 30-day Constructor's Cup, daily norm claims, clan treasury upgrades and boosts, personal bolide/pilot garage, invites, public member directories, clan settings, leaderboards, Visual Merge management, and Indy+ owner badges.
- **P4/9 Bank:** loans, refinancing, early repayment, and a trust score.
- **Winter event:** advent calendar, winter shop, and snowflake rewards.
- **Indy+:** monthly and annual subscriptions with a discount, a daily case, exclusive rewards, and a daily snowflake bonus for subscribers.
- **Economy and progression:** daily rewards, quests, referrals, achievements, and the premium shop.
- **Cron notifications:** hourly reminders for available daily rewards and Indy+ cases, plus a one-time message after three days without bot activity.
- **Admin events:** Telegram `/admin` section for shop, market, and Indy+ discounts plus an expanded daily shop attempt limit.
- **Promo campaigns:** temporary promo codes with MSK expiry dates or durations, activation limits, and New Year push broadcasts with an activation button.
- **Support and moderation:** tickets, roles, warnings, mutes, and bans.
- **Mini app:** collection, market, PvP, winter shop, animated drop ×10, and beta 2.5D arcade racing with AI bots, laps, track penalties, fullscreen landscape mode, wheel/pedal touch controls with steering sensitivity, automatic/manual transmissions, analog speed/RPM dashboard with shift lights, PBR asphalt, dense CC0 forest, and speed-sensitive bicycle-model handling.
- **Themes:** five art-directed presets (Indy, Aurora, Sunset, Ocean, Monochrome) with complete dark/light palettes, liquid-glass navigation, accessible UI and screen transitions, and Google Fonts (Unbounded, Onest, JetBrains Mono) with Cyrillic support.

## Tech stack

| Icon | Technology | Purpose |
| --- | --- | --- |
| <img src="docs/icons/python.svg" alt="Python" width="20" height="20"> | Python 3.12 | Backend |
| <img src="docs/icons/fastapi.svg" alt="FastAPI" width="20" height="20"> | FastAPI | Webhook and API |
| <img src="docs/icons/postgresql.svg" alt="PostgreSQL" width="20" height="20"> | PostgreSQL | Database |
| <img src="docs/icons/telegram.svg" alt="Telegram" width="20" height="20"> | aiogram 3 + Telegram Bot API | Telegram bot |
| <img src="docs/icons/typescript.svg" alt="TypeScript" width="20" height="20"> | TypeScript | Mini app |
| <img src="docs/icons/vite.svg" alt="Vite" width="20" height="20"> | Vite | Frontend build |
| <img src="docs/icons/docker.svg" alt="Docker" width="20" height="20"> | Docker | Container image |

## Run locally

### Requirements

- Python 3.12
- PostgreSQL
- Node.js 20+ if you want to build the mini app

### Backend

```bash
git clone https://github.com/Kimi-svga/IndyCarts.git
cd IndyCarts
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

On Windows, activate the environment with:

```powershell
.venv\Scripts\Activate.ps1
```

The application reads environment variables. Do not commit tokens or other secrets.

| Variable | Required | Description |
| --- | --- | --- |
| `BOT_TOKEN` | Yes | Token from [@BotFather](https://t.me/BotFather). |
| `DATABASE_URL` | Yes | Asynchronous PostgreSQL connection URL. |
| `WEBHOOK_URL` | Yes locally | Public HTTPS base URL; optional override on Render. |
| `RENDER_EXTERNAL_URL` | No | Render sets this automatically; used when `WEBHOOK_URL` is empty. |
| `WEBHOOK_SECRET` | Yes | Secret token for the Telegram webhook. |
| `ADMIN_IDS` | No | JSON list of administrator Telegram IDs. |
| `OWNER_IDS` | No | JSON list of owner Telegram IDs. |
| `PORT` | No | HTTP port; defaults to `8000`. |

Start the application with:

```bash
python -m backend
```

`main.py` and `indycarts.py` are kept as compatibility entry points, so `python main.py` and `python -m indycarts` also work.

### Mini app

```bash
cd frontend
npm install
npm run build
```

FastAPI serves the built files from `frontend/dist` when they exist.

The mini-app terminal's `system stats` and `system health` commands use live API and database data.

### Tests

Tests are in `backend/tests/` and can be run with:

```bash
pytest
```

Frontend racing tests and TypeScript checks can be run with:

```bash
cd frontend
npm install
npm run test:racing
npx tsc --noEmit -p tsconfig.json
```

## Bot commands

Start with `/start`. The in-bot `/help` command shows the commands available for your role, and most actions are also available through menu buttons.

The role-based command list is maintained in [backend/bot/handlers/help.py](backend/bot/handlers/help.py).

Admins can use `/health` for database, Telegram API, webhook, and event-loop diagnostics.

## Automatic GitHub Releases

The **GitHub Release** workflow automatically creates and publishes a GitHub Release when a tag in `vMAJOR.MINOR.PATCH` format is pushed. It does not deploy the app.

1. Update the application version and merge the change to `main`.
2. Create and push a tag:

   ```bash
   git tag v2.6.0
   git push origin v2.6.0
   ```

3. Open **Actions → GitHub Release** and wait for the workflow to publish the release with generated notes.

You can also run the workflow manually with an existing tag. Tags with other formats are rejected.

## Project structure

```text
.
├── backend/             # Python backend, scripts, data, and tests
│   ├── api/
│   ├── bot/
│   ├── core/
│   ├── data/
│   ├── db/
│   ├── indycarts/
│   ├── scripts/
│   ├── services/
│   └── tests/
├── frontend/            # TypeScript + Vite mini app
├── docs/                # Documentation and README assets
├── main.py              # Compatibility entry point
├── indycarts.py         # Legacy module entry point
└── Dockerfile
```

## Deploy to Render

1. Create a web service from this repository.
2. Select Python 3.12 and add the environment variables listed above.
3. Use `pip install -r requirements.txt` as the build command.
4. Use `python -m backend` as the start command.
5. Nothing else is needed on Render: the app uses `RENDER_EXTERNAL_URL` automatically. Set `WEBHOOK_URL` only to override it.

The app registers the Telegram webhook at `/webhook` on startup. The bot health endpoint is `/health`; the mini-app API health endpoint is `/api/health` and reports API and database status.

## Contributing

Bug reports and pull requests are welcome. Please discuss large features before starting work, and never commit secrets. See [CONTRIBUTING.md](CONTRIBUTING.md) for the details.

## License

The code is available under the [MIT License](LICENSE). Card artwork, the Indy Carts name, and project logos are not covered by the code license.

## Credits

Stack icons are from [Simple Icons](https://github.com/simple-icons/simple-icons); see [their license disclaimer](https://github.com/simple-icons/simple-icons/blob/develop/DISCLAIMER.md) and the [local icon sources](docs/icons/README.md). Badges are generated by [Shields.io](https://shields.io/).
