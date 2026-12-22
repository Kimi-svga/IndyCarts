
# 🏁 Indy Carts

**Card trading game for IndyCar fans in Telegram**

**Collect. Trade. Risk. Become a paddock legend.**

---

## 📖 About

**Indy Carts** is an unofficial fan project by **P4/9 Development**.

A Telegram card game where players collect IndyCar driver cards, trade on a live market, battle in PvP duels, take loans from **P4/9 Bank**, lead their **Constructor's Cup** clans, and survive the **Winter Event**.

> **Not affiliated** with IndyCar, its teams, drivers, or rights holders. All cards are hand-drawn in a custom style.

**Bot:** @IndyCarts_bot  
**Channel:** @IndyCarts

---

## ✨ Features

### 🃏 Cards & Collection
- **7 rarities** — Basic, Rare, Epic, Mythic, Legendary, Limited, Season
- **Limited supply** — Limited & Season cards have `max_supply`
- **Serial numbers** — each limited card has `#1/50`
- **INDY Winner (IW)** — rare overlay, ×3 price multiplier
- **Cursed cards** — Halloween-only cards with a debt mechanic
- **Merge 3→1** — Legendary → Limited with 20% chance
- **Craft & Scrap** — create and dismantle cards
- **Collection progress** — see % collected and missing cards
- **Limited supply tracker** — see how many cards left in circulation

### 💹 Live Market
- **Buy cards from the bot** — any rarity, any time
- **Price history** — 1h / 6h / 24h / 7 days
- **Price decay** — prices slowly return to base
- **Market events** — admin can boost/drop prices
- **Sale fee** — 10%

### ⚔️ PvP Seasons
- **Season lasts 1 month** — rating reset every month
- **Multi-stakes** — up to **3 cards** per side
- **Money stakes** — winner takes all
- **Elo rating** — 6 titles from Rookie to Legend
- **Top-10 rewards** — coins + attempts + exclusive card
- **Eternal titles** — «👑 Champion S1» stays forever
- **Automated** — cron ends season and creates new one

### 🏰 Clans & Constructor's Cup
- **Free to create** — no entry fee
- **Daily norm** — earn points for drops, PvP, trades, deposits
- **Constructor's Cup** — weekly rating of clans
- **Sponsors** — bonus buffs for the whole clan as level grows
- **Clan leaderboard** — see your position by contribution
- **Clan treasury** — invest coins to level up your team
- **Clan log** — audit of all actions
- **Invites** — leader/officer can invite players

### 🏦 P4/9 Bank 2.0
- **Loans** — up to **1,000,000** coins
- **Dynamic rate** — 15–30% of amount
- **Trust score** — rating with 6 ranks
- **Refinancing** — move debt to new term
- **Early repayment** — 2% discount
- **Overdue** — trust −15, 3 days to pay
- **Default** — 10 cards confiscated, PvP block 7 days
- **FAQ inside bank** — 9 topics

### 💎 Indy+ Subscription
- **Price:** 20 ⭐ / 200,000 coins
- **Duration:** 30 days
- **Bonuses:**
  - +5 daily attempts
  - ×1.2 PvP rating
  - 7% royalty on creator cards
  - 5% auction commission
  - +10% rare drop chance
  - **Daily case** with rare card
  - Exclusive card every month
  - Priority support
  - +10% clan points
  - Free clan creation

### 🎁 Winter Event (Advent + Winter Shop)
- **Advent calendar** — 20 days (12–31 December), daily rewards
- **Winter Shop** — exclusive cards, bundles, and items for snowflakes
- **Snowflakes** — earn for drops, merges, crafts, quests
- **48-hour window** — open each day within 2 days
- **Snowball item** — freeze another player for 1 hour

### 🔄 Trade & Auction
- **Multi-card trades** — up to 5 cards + money from each side
- **Auction** — bids, buyout, anti-snipe logic
- **Friends system** — add, list, remove, duel

### 🏆 Quests & Achievements
- **Daily & weekly quests** — earn rewards for actions
- **Progress tracking** — see what's left to complete
- **Claim rewards** — coins, attempts, cards

### 🎮 Garage & Grand Prix
- **Upgrade your car** — engine, tires, aero
- **Grand Prix races** — calendar of IndyCar tracks
- **Track bonuses** — each track requires a specific part
- **Clan points** — win races to help your clan in the Cup

### 💎 Premium Shop (Indy Gems)
- **Nickname change** — 50 💎
- **Attempts bundle (5)** — 30 💎
- **Attempts bundle (15)** — 80 💎
- **Colored nickname** — 100 💎
- **Buy gems** — via Telegram Stars
- **No daily limits** — buy as many as you want

### 👥 Referral System 2.0
- **+1,000 coins + 3 attempts** per friend
- **Milestones** — rewards for 5, 10, 25, 50, 100 friends
- **Top referrers** — leaderboard
- **Achievements** — track your progress

### 🛡 Support System
- **Tickets** — player creates, support responds
- **8 categories** — bug, balance, cards, PvP, bank, Indy+, report, other
- **Auto-priority** — bug/balance/cards → urgent
- **Support panel** — filters, stats, replies
- **FAQ** — quick answers before ticket
- **Roles** — 5 levels: owner, admin, moderator, helper, support

### 🔨 Ban Hammer
- **3 levels:** warn → mute → ban
- **Auto-rules:** profanity, spam, wintrading
- **Punishment history** — all actions logged
- **Auto-lift** — bans expire automatically

### 📱 WebApp (Beta)
- **React (Vite)** frontend for mobile version
- Served via FastAPI (`/frontend/dist`)
- API endpoints for game data

---

## 🚀 Quick Start

### 1. Clone
```bash
git clone https://github.com/kimi-svga/indycarts.git
cd indycarts
```

2. Virtual environment

```bash
python -m venv .venv
source .venv/bin/activate  # Linux / macOS
.venv\Scripts\activate     # Windows
```

3. Dependencies

```bash
pip install -r requirements.txt
```

4. Configure environment

```bash
cp .env.example .env
```

Fill in .env:
```
Variable Description
BOT_TOKEN Token from @BotFather
DATABASE_URL PostgreSQL URL (Supabase)
WEBHOOK_URL Service URL on Render
WEBHOOK_SECRET Webhook secret
OWNER_IDS Owner Telegram IDs (JSON)
ADMIN_IDS Admin Telegram IDs (JSON)
```
5. Run

```bash
python -m indycarts
```

---

🌐 Deploy on Render

1. Web Service

· Repository: your GitHub repo
· Build Command: pip install -r requirements.txt
· Start Command: python -m indycarts
· Environment: Python 3.12

2. Environment Variables

All keys from .env.example → Render → Environment.

3. Webhook

Webhook is set automatically on start.
Check: https://your-app.onrender.com/health

---

🎮 Commands

Player
```
Command | Description
/start Register / menu
/menu Main menu
/help Help by role
/support Support (tickets)
/promo Activate promo code
/loan 50000 Take a loan
/repay 5000 Repay loan
/refinance Refinance
/duel @user Challenge to PvP
/clans Clans menu
/quests Quests menu
/garage Garage & Grand Prix
```
Admin
```
Command Description
/admin Admin panel
/hire @user role Assign role
/fire @user Remove role
/ban @user 30d reason Ban 30 days
/mute @user 24h reason Mute 24 hours
/warn @user reason Warning
/unban @user Lift punishment
/banlist Active punishments
/userinfo @user Player card
/givecard @user ID Give card
/resetpvp @user Reset PvP
/broadcast Broadcast
/announce text Post to channel
/stats General stats
/winter_add Add winter shop item
/winter_list List winter shop items
/winter_remove ID Remove winter shop item
/winter_toggle ID Toggle winter shop item
/setgems @user N Set Indy Gems
/resetgems @user Reset Indy Gems
/checkgems @user Check Indy Gems
```
Owner
```
Command Description
/setbalance @user N Set balance
/addmoney @user N Add coins
/giveaway @user N Gift
/setseasonreward Season rewards
/event ID multiplier Market event
/support_panel Support panel
```
Full list — /help in bot.

---

🧮 Price Formula

```
Price = base_price × (demand / supply) × event × IW_multiplier
```

Limits:

```
floor = base_price × 0.3
ceiling = base_price × 5.0
```

Base prices:
```
Rarity | Base
🔵 Basic 100
🟢 Rare 300
🟣 Epic 1,000
🟠 Mythic 5,000
🟡 Legendary 20,000
🔴 Limited 50,000
⭐ Season 100,000
```
---

🛠️ Stack

· Python 3.12
· aiogram 3.x — Telegram bot
· FastAPI — webhook server + API
· SQLAlchemy 2.0 (async) — ORM
· PostgreSQL (Supabase) — database
· Render — hosting
· React (Vite) — WebApp frontend

---

📁 Project Structure

```
indycarts/
├── bot/
│   ├── handlers/       # Command handlers
│   ├── keyboards/      # Keyboards
│   ├── middlewares/    # Middleware (log, user, ban)
│   └── utils/          # Utilities (stable, decorators, actions)
├── core/
│   ├── config.py       # Settings (pydantic-settings)
│   ├── constants.py    # Game constants
│   ├── logger.py       # Logger
│   └── exceptions.py   # Custom exceptions
├── db/
│   ├── models.py       # SQLAlchemy models
│   └── session.py      # AsyncSession
├── services/
│   ├── drop.py         # Drop logic
│   ├── economy.py      # Price formulas
│   ├── market.py       # Market
│   ├── merge.py        # Card merge
│   ├── pvp.py          # Elo & seasons
│   ├── bank.py         # Loans
│   ├── clan.py         # Clans & Constructor's Cup
│   ├── winter.py       # Winter event
│   └── trade_ai.py     # (optional) Trade AI
├── frontend/           # React WebApp
│   └── dist/           # Build output
├── api/                # API endpoints (domain routers)
├── bot_instance.py     # Bot instance
├── indycarts/          # Application package
├── main.py             # Compatibility entry point
├── requirements.txt
├── .env.example
└── README.md
```

---

🗺️ Roadmap

✅ Done (v2.5)
```
· Registration with usernames
· Cards + drop + 7 rarities
· Card editor + bulk upload
· Daily bonus + streaks
· Market (buy/sell) + live market
· PvP duels with Elo + seasons
· Bank with loans & trust score
· Promo codes
· Referral system 2.0
· Indy+ subscription
· Ban Hammer (warn/mute/ban)
· Roles (5 levels)
· Support System (tickets + panel)
· Statistics (6 commands)
· /help by role
· Clans & Constructor's Cup
· Trade & Auction
· Storage & craft protection
· Collection progress + Limited supply tracker
· Mass drop (×10)
· Winter Event (Advent + Winter Shop)
· Premium Shop (Indy Gems)
· Quests & Achievements
· Garage & Grand Prix
· WebApp (Beta)
```
⏳ In Progress (v3.0+)
```
· 🎭 Creator S1 — players create cards, get royalties
· 🧩 Matchmaking — quick opponent finder
· 🏎️ F1 cards — mixed series
· 🎁 Cases — buy loot boxes with in-game coins
· 📱 WebApp — full mobile version
· 🏁 Season Pass — battle pass with rewards
· 🔧 Card tuning — visual customization
```
---

🤝 Contributing

Pull Requests are welcome.

What you can do:
```
· Bugs — open Issue with template
· Features — first discuss in Issue, then PR
· Documentation — README edits, comments
· Tests — pytest for services
```
What we don't accept:
```
· Secrets in commits
· Spam features (casino, betting)
· Huge PRs (>500 lines without discussion)
```
More details — CONTRIBUTING.md.

---

👥 Team

· P4/9 Development — code, architecture, economy
· Gabi — card design, logo, visuals

---

📜 License

Code — MIT. See LICENSE.

What's NOT under MIT:

· 🎨 Cards and graphics — property of Indy Carts
· 🏷️ Name «Indy Carts» and logo — property of Indy Carts

---

💬 Links

· Bot: @IndyCarts_bot
· Channel: @IndyCarts
· Issues: GitHub Issues

---

P4/9 Development · 2026

Made with 🏁 for the IndyCar community
егщэзэ
