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
- **Market and trading:** live prices, price history, player trades, and auctions.
- **PvP:** monthly seasons, Elo rating, card or coin stakes, and season rewards.
- **Clans:** Constructor's Cup, clan treasury, invites, and leaderboards.
- **P4/9 Bank:** loans, refinancing, early repayment, and a trust score.
- **Winter event:** advent calendar, winter shop, and snowflake rewards.
- **Indy+:** subscription bonuses, a daily case, and exclusive rewards.
- **Economy and progression:** daily rewards, quests, referrals, achievements, and the premium shop.
- **Support and moderation:** tickets, roles, warnings, mutes, and bans.
- **Mini app:** collection, market, PvP, winter shop, and animated drop ×10.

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
| `WEBHOOK_URL` | Yes | Public HTTPS base URL; the app adds `/webhook`. |
| `WEBHOOK_SECRET` | Yes | Secret token for the Telegram webhook. |
| `ADMIN_IDS` | No | JSON list of administrator Telegram IDs. |
| `OWNER_IDS` | No | JSON list of owner Telegram IDs. |
| `PORT` | No | HTTP port; defaults to `8000`. |

Start the application with:

```bash
python -m indycarts
```

`main.py` is kept as a compatibility entry point, so `python main.py` also works.

### Mini app

```bash
cd frontend
npm install
npm run build
```

FastAPI serves the built files from `frontend/dist` when they exist.

### Tests

Tests are in `tests/` and can be run with:

```bash
pytest
```

## Bot commands

Start with `/start`. The in-bot `/help` command shows the commands available for your role, and most actions are also available through menu buttons.

The role-based command list is maintained in [bot/handlers/help.py](bot/handlers/help.py).

## Project structure

```text
.
├── api/                 # FastAPI routers
├── bot/                 # Telegram handlers, keyboards, and middleware
├── core/                # Configuration and application constants
├── db/                  # Database models and sessions
├── services/            # Game logic
├── indycarts/           # Application entrypoint and background tasks
│   ├── bot.py
│   ├── web.py
│   ├── runner.py
│   └── tasks/
├── frontend/            # TypeScript + Vite mini app
├── scripts/             # Data generation and transformation scripts
├── tests/               # Tests
├── main.py              # Compatibility entry point
└── Dockerfile
```

## Deploy to Render

1. Create a web service from this repository.
2. Select Python 3.12 and add the environment variables listed above.
3. Use `pip install -r requirements.txt` as the build command.
4. Use `python -m indycarts` as the start command.
5. Set `WEBHOOK_URL` to the service's public HTTPS URL.

The app registers the Telegram webhook at `/webhook` on startup. The health endpoint is `/health`.

## Contributing

Bug reports and pull requests are welcome. Please discuss large features before starting work, and never commit secrets. See [CONTRIBUTING.md](CONTRIBUTING.md) for the details.

## License

The code is available under the [MIT License](LICENSE). Card artwork, the Indy Carts name, and project logos are not covered by the code license.

## Credits

Stack icons are from [Simple Icons](https://github.com/simple-icons/simple-icons); see [their license disclaimer](https://github.com/simple-icons/simple-icons/blob/develop/DISCLAIMER.md) and the [local icon sources](docs/icons/README.md). Badges are generated by [Shields.io](https://shields.io/).
