# GAME ZONE — Telegram Group Games Bot

A Telegram group mini-games bot built with Python and `python-telegram-bot`.

## Features

- Group games with a maximum of 3 players per match
- Commands: `/start`, `/games`, `/play`, `/join`, `/startgame`, `/stopgame`, `/rules`, `/score`, `/leaderboard`, `/profile`
- Virtual points only; no real-money play

## Run locally

1. Install Python 3.10 or newer.
2. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

3. Set the Telegram bot token as an environment variable named `BOT_TOKEN`.
4. Start the bot:

   ```bash
   python game_zone_bot.py
   ```

Never commit your bot token or `.env` file to GitHub.

## Deploy on Render

This repository includes `render.yaml` for a Render Background Worker.

1. Push this repository to your GitHub account.
2. In Render, create a new Blueprint and select this GitHub repository.
3. Render reads `render.yaml`. Set `BOT_TOKEN` in the service environment variables when prompted.
4. Review the service plan and any charges before confirming deployment.

**Cost note:** Telegram bots using long polling need a continuously running worker. Render Background Workers require a paid compute plan; this Blueprint uses the Starter plan. Check the current price in your Render dashboard before deploying.

## Notes

- Match state and score totals are stored in memory in this starter implementation, so they reset when the process restarts or redeploys.
- This is a starter project; test every game in a private Telegram group before inviting others.
