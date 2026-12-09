"""
GAME ZONE - Telegram group mini-games bot
Python 3.10+
Framework: python-telegram-bot 21.x

Setup:
  1) Create a bot with @BotFather and copy its token.
  2) Set BOT_TOKEN in your environment:
       Windows PowerShell: $env:BOT_TOKEN="YOUR_TOKEN"
       macOS/Linux: export BOT_TOKEN="YOUR_TOKEN"
  3) Install: pip install -r requirements.txt
  4) Run: python game_zone_bot.py

Commands:
  /start, /games, /play <game>, /join, /startgame, /stopgame
  /rules, /score, /leaderboard, /profile

Each match supports a maximum of 3 players. This bot uses virtual points only.
"""

import asyncio
import os
import random
import re
import time
from collections import defaultdict

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.constants import ChatType
from telegram.ext import (
    Application,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()
MAX_PLAYERS = 3
DEFAULT_QUESTION_SECONDS = 20
QUIZ_QUESTIONS_PER_MATCH = 5

# In-memory match state. For persistent scores/matches, add a database later.
SESSIONS = {}  # chat_id -> match dict
TOTAL_POINTS = defaultdict(int)  # user_id -> points
TOTAL_WINS = defaultdict(int)    # user_id -> wins
TOTAL_GAMES = defaultdict(int)   # user_id -> games played

GAME_NAMES = {
    "last": "Last Player Standing",
    "tap": "Quick Tap Challenge",
    "number": "Guess My Number",
    "word": "Word Chain Battle",
    "emoji": "Emoji Battle",
    "spy": "Find the Spy",
    "king": "King of the Group",
    "flag": "Guess the Flag",
    "country": "Guess the Country",
    "player": "Guess the Player",
    "cricket": "Guess the Cricket Team",
    "movie": "Guess the Emoji Movie",
}

GAME_ALIASES = {
    "last": "last", "lastplayer": "last", "last_player_standing": "last",
    "tap": "tap", "quicktap": "tap", "quick_tap": "tap",
    "number": "number", "guess": "number", "guessnumber": "number",
    "word": "word", "wordchain": "word", "word_chain": "word",
    "emoji": "emoji", "emojibattle": "emoji",
    "spy": "spy", "findspy": "spy", "find_the_spy": "spy",
    "king": "king", "kingofthegroup": "king",
    "flag": "flag", "guessflag": "flag",
    "country": "country", "guesscountry": "country",
    "player": "player", "guessplayer": "player",
    "cricket": "cricket", "team": "cricket",
    "movie": "movie", "emojimovie": "movie",
}

QUIZZES = {
    "emoji": [
        ("What does 🐝 + 🍯 represent?", ["Honey bee", "Bee movie", "Sweet home", "Yellow"], 0),
        ("What does 🌧️ + ☂️ represent?", ["Sunny day", "Rainy day", "Winter", "Storm chaser"], 1),
        ("What does 🦁 + 👑 represent?", ["Madagascar", "The Lion King", "King Kong", "Jungle Book"], 1),
        ("What does 🕷️ + 👨 represent?", ["Ant-Man", "Batman", "Spider-Man", "Superman"], 2),
        ("What does 🐠 + 🔍 represent?", ["Finding Nemo", "Shark Tale", "The Reef", "Ocean's Eleven"], 0),
        ("What does 🚢 + 🧊 + ❤️ represent?", ["Frozen", "Titanic", "Life of Pi", "Cast Away"], 1),
    ],
    "flag": [
        ("🇮🇳", ["India", "Ireland", "Niger", "Italy"], 0),
        ("🇯🇵", ["China", "Japan", "South Korea", "Thailand"], 1),
        ("🇧🇷", ["Portugal", "Brazil", "Argentina", "Mexico"], 1),
        ("🇨🇦", ["Denmark", "Austria", "Canada", "Peru"], 2),
        ("🇦🇺", ["Australia", "New Zealand", "United Kingdom", "Fiji"], 0),
        ("🇿🇦", ["Kenya", "South Africa", "Ghana", "Nigeria"], 1),
        ("🇫🇷", ["Netherlands", "Russia", "France", "Luxembourg"], 2),
    ],
    "country": [
        ("I am home to the Taj Mahal.", ["India", "Pakistan", "Nepal", "Bangladesh"], 0),
        ("My capital is Tokyo.", ["China", "Japan", "Thailand", "Vietnam"], 1),
        ("The Eiffel Tower is in this country.", ["Italy", "Spain", "France", "Germany"], 2),
        ("The Great Pyramids of Giza are here.", ["Egypt", "Greece", "Turkey", "Morocco"], 0),
        ("This country is famous for the city of Rio de Janeiro.", ["Chile", "Brazil", "Peru", "Cuba"], 1),
    ],
    "player": [
        ("Which cricketer is nicknamed the 'King' by many fans?", ["Virat Kohli", "Jasprit Bumrah", "Rohit Sharma", "Shubman Gill"], 0),
        ("Which footballer is famous for the 'Siuuu' celebration?", ["Lionel Messi", "Cristiano Ronaldo", "Neymar", "Kylian Mbappé"], 1),
        ("Which Indian cricketer is known as the 'Hitman'?", ["MS Dhoni", "Hardik Pandya", "Rohit Sharma", "Suryakumar Yadav"], 2),
        ("Which tennis player is from Spain and is known for his clay-court success?", ["Roger Federer", "Novak Djokovic", "Rafael Nadal", "Andy Murray"], 2),
    ],
    "cricket": [
        ("Which team is known as the Men in Blue?", ["Australia", "India", "England", "Pakistan"], 1),
        ("Which IPL team uses a yellow jersey?", ["Mumbai Indians", "RCB", "Chennai Super Kings", "Delhi Capitals"], 2),
        ("Which team is nicknamed the Proteas?", ["South Africa", "New Zealand", "Sri Lanka", "West Indies"], 0),
        ("Which IPL team is associated with the colour pink?", ["Rajasthan Royals", "Punjab Kings", "Sunrisers Hyderabad", "Gujarat Titans"], 0),
        ("Which country has the Black Caps cricket team?", ["Australia", "New Zealand", "England", "Afghanistan"], 1),
    ],
    "king": [
        ("How many players are on the field for one cricket team?", ["9", "10", "11", "12"], 2),
        ("Which planet is known as the Red Planet?", ["Venus", "Mars", "Jupiter", "Mercury"], 1),
        ("What is the largest ocean?", ["Atlantic", "Indian", "Arctic", "Pacific"], 3),
        ("How many sides does a hexagon have?", ["5", "6", "7", "8"], 1),
    ],
    "last": [
        ("Which is the largest land animal?", ["Elephant", "Giraffe", "Rhino", "Hippo"], 0),
        ("How many days are there in a leap year?", ["364", "365", "366", "367"], 2),
        ("Which gas do plants absorb?", ["Oxygen", "Carbon dioxide", "Nitrogen", "Hydrogen"], 1),
        ("Which is the closest star to Earth?", ["Sirius", "Polaris", "The Sun", "Vega"], 2),
        ("What is 9 × 7?", ["56", "63", "72", "79"], 1),
    ],
}

MOVIE_QUESTIONS = QUIZZES["emoji"]
WORD_BANK = ["apple", "tiger", "river", "planet", "cricket", "orange", "window", "garden", "rocket", "silver"]
SPY_WORD_PAIRS = [
    ("Tea", "Coffee"), ("Beach", "Pool"), ("Cricket", "Football"),
    ("Pizza", "Burger"), ("Moon", "Sun"), ("Train", "Bus"),
]


def display_name(user):
    return user.full_name or user.username or str(user.id)


def get_session(chat_id):
    return SESSIONS.get(chat_id)


def game_list_text():
    lines = ["🎮 *GAME ZONE — Games*"]
    for key, name in GAME_NAMES.items():
        lines.append(f"• `{key}` — {name}")
    lines += [
        "",
        "Start a lobby with `/play game_key`.",
        "Players use `/join`, then the host uses `/startgame`.",
        "Maximum 3 players per match.",
    ]
    return "\n".join(lines)


def rules_text(key=None):
    general = (
        "📜 *General rules*\n"
        "• Maximum 3 players in each match.\n"
        "• The player who creates the lobby is the host.\n"
        "• Use /join before the host starts the match.\n"
        "• One active match per chat at a time.\n"
        "• No real-money prizes or betting; scores are for fun.\n"
        "• The bot's scores reset when it restarts."
    )
    if not key:
        return general + "\n\nUse `/rules game_key` for a game's rules."
    rules = {
        "last": "Last Player Standing: answer each multiple-choice question before time runs out. Wrong or late answers are eliminated. The last active player wins.",
        "tap": "Quick Tap: wait until the TAP button appears, then press it. Early taps do not count. First valid tap wins.",
        "number": "Guess My Number: guess a secret number from 1–100 by sending a number in the chat. The bot says higher or lower. First exact guess wins.",
        "word": "Word Chain: take turns sending a word that begins with the last letter of the previous word. No repeats. Invalid or late words lose the turn; three missed/invalid turns eliminate a player.",
        "emoji": "Emoji Battle: answer emoji clues using buttons. Correct answers score 10 points; the first correct answer gets 5 bonus points. Highest score wins.",
        "spy": "Find the Spy: everyone receives a secret word privately. Most players share one word; the spy gets a related word. Discuss, then vote. Civilians win by identifying the spy; the spy wins by surviving the vote.",
        "king": "King of the Group: players answer general-knowledge questions. The top scorer becomes King. Ties are decided by a sudden-death question.",
        "flag": "Guess the Flag: identify the country represented by the flag. Correct answer scores 10 points; first correct answer gets 5 bonus points.",
        "country": "Guess the Country: identify a country from clues. Earlier clues are worth more points.",
        "player": "Guess the Player: answer sports-player trivia. Correct answer scores 10 points; first correct answer gets 5 bonus points.",
        "cricket": "Guess the Cricket Team: identify the national or franchise team from cricket clues. Correct answer scores 10 points; first correct answer gets 5 bonus points.",
        "movie": "Guess the Emoji Movie: identify the movie from emoji clues. Correct answer scores 10 points; first correct answer gets 5 bonus points.",
    }
    return f"📜 *{GAME_NAMES[key]} Rules*\n{rules[key]}\n\nMaximum players: 3."


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "🎮 Welcome to *GAME ZONE*!\n\n"
        "Play 12 mini-games with up to 3 players in a chat.\n\n"
        "Use /games to see games.\n"
        "Use /play flag to create a game lobby.\n"
        "Use /help to see commands.",
        parse_mode="Markdown",
    )


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "🎮 *GAME ZONE Commands*\n"
        "/games — list all games\n"
        "/play <game_key> — create a lobby\n"
        "/join — join the current lobby\n"
        "/startgame — host starts the game\n"
        "/stopgame — host/admin stops the game\n"
        "/rules [game_key] — game rules\n"
        "/score — scores in current match\n"
        "/leaderboard — top players in this bot session\n"
        "/profile — your game stats\n\n"
        "Example: `/play tap`",
        parse_mode="Markdown",
    )


async def games_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(game_list_text(), parse_mode="Markdown")


async def play_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    user = update.effective_user
    if chat_id in SESSIONS:
        await update.message.reply_text("A game lobby or match is already active here. Finish it or use /stopgame.")
        return
    raw = context.args[0].lower().replace("-", "_") if context.args else ""
    key = GAME_ALIASES.get(raw)
    if not key:
        await update.message.reply_text("Choose a valid game key:\n" + "\n".join(f"`{k}` — {v}" for k, v in GAME_NAMES.items()), parse_mode="Markdown")
        return
    SESSIONS[chat_id] = {
        "key": key,
        "host": user.id,
        "players": {user.id: display_name(user)},
        "status": "lobby",
        "scores": defaultdict(int),
        "round": 0,
        "created": time.time(),
        "used_questions": [],
        "alive": [],
        "votes": {},
        "answers": {},
    }
    await update.message.reply_text(
        f"🎮 *{GAME_NAMES[key]} lobby created!*\n\n"
        f"Host: {display_name(user)}\n"
        f"Players: 1/{MAX_PLAYERS}\n\n"
        "Other players: press Join below or send /join.\n"
        "Host: use /startgame when ready.",
        reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("➕ Join game", callback_data="join")]]),
        parse_mode="Markdown",
    )


async def join_session(chat_id, user):
    session = get_session(chat_id)
    if not session:
        return False, "There is no active game. Use /play game_key."
    if session["status"] != "lobby":
        return False, "This game has already started."
    if user.id in session["players"]:
        return False, "You are already in this lobby."
    if len(session["players"]) >= MAX_PLAYERS:
        return False, "This lobby is full. Maximum is 3 players."
    session["players"][user.id] = display_name(user)
    return True, f"✅ {display_name(user)} joined! ({len(session['players'])}/{MAX_PLAYERS})"


async def join_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    ok, msg = await join_session(update.effective_chat.id, update.effective_user)
    await update.message.reply_text(msg)


async def startgame_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    session = get_session(chat_id)
    if not session:
        await update.message.reply_text("No lobby found. Create one with /play game_key.")
        return
    if update.effective_user.id != session["host"]:
        await update.message.reply_text("Only the lobby host can start this game.")
        return
    if session["status"] != "lobby":
        await update.message.reply_text("This game has already started.")
        return
    if len(session["players"]) < 2:
        await update.message.reply_text("At least 2 players are required.")
        return
    session["status"] = "playing"
    session["started"] = time.time()
    key = session["key"]
    for uid in session["players"]:
        TOTAL_GAMES[uid] += 1
    if key == "tap":
        await start_tap(chat_id, context)
    elif key == "number":
        session["secret"] = random.randint(1, 100)
        session["attempts"] = defaultdict(int)
        await context.bot.send_message(chat_id, "🔢 Guess My Number has started! I'm thinking of a number from 1 to 100. Send your guess as a number.")
    elif key == "word":
        session["turn_order"] = list(session["players"])
        random.shuffle(session["turn_order"])
        session["turn_index"] = 0
        session["current_word"] = random.choice(WORD_BANK)
        session["word_used"] = {session["current_word"]}
        session["misses"] = defaultdict(int)
        await context.bot.send_message(chat_id, f"🔤 Word Chain started!\nStarting word: *{session['current_word']}*\nNext word must begin with `{session['current_word'][-1].upper()}`.\n{turn_text(session)}", parse_mode="Markdown")
    elif key == "spy":
        await start_spy(chat_id, context)
    elif key == "last":
        session["alive"] = list(session["players"])
        session["scores"] = defaultdict(int)
        await send_quiz_round(chat_id, context, "last")
    else:
        await send_quiz_round(chat_id, context, key)


def turn_text(session):
    uid = session["turn_order"][session["turn_index"] % len(session["turn_order"])]
    return f"Next turn: {session['players'][uid]}"


async def start_tap(chat_id, context):
    session = get_session(chat_id)
    await context.bot.send_message(chat_id, "⚡ Quick Tap is starting! Wait for the TAP button. Do not press early.")
    await asyncio.sleep(random.randint(2, 5))
    if get_session(chat_id) is not session or session["status"] != "playing":
        return
    session["tap_open"] = True
    session["tap_winner"] = None
    session["tap_started"] = time.time()
    await context.bot.send_message(
        chat_id, "TAP NOW! ⚡",
        reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("⚡ TAP!", callback_data="tap_hit")]]),
    )


async def start_spy(chat_id, context):
    session = get_session(chat_id)
    players = list(session["players"])
    spy = random.choice(players)
    pair = random.choice(SPY_WORD_PAIRS)
    civilian_word, spy_word = pair
    session["spy_id"] = spy
    session["spy_word"] = spy_word
    session["civilian_word"] = civilian_word
    for uid in players:
        word = spy_word if uid == spy else civilian_word
        try:
            await context.bot.send_message(uid, f"🕵️ Your secret word is: *{word}*\nDon't reveal it directly. Give a clue in the group.", parse_mode="Markdown")
        except Exception:
            await context.bot.send_message(session["host"], f"⚠️ Could not privately message {session['players'][uid]}. Ask them to open the bot and press /start, then restart the game.")
            SESSIONS.pop(session_chat_id(session), None)
            return
    session["status"] = "voting"
    buttons = [[InlineKeyboardButton(name, callback_data=f"vote:{uid}") for uid, name in session["players"].items()]]
    await context.bot.send_message(
        chat_id,
        "🕵️ *Find the Spy!*\nSecret words have been sent privately. Discuss clues, then vote for who you think is the spy.",
        reply_markup=InlineKeyboardMarkup(buttons),
        parse_mode="Markdown",
    )


def session_chat_id(session):
    for cid, value in SESSIONS.items():
        if value is session:
            return cid
    return None


async def send_quiz_round(chat_id, context, key):
    session = get_session(chat_id)
    if not session:
        return
    pool = MOVIE_QUESTIONS if key == "movie" else QUIZZES.get(key, QUIZZES["king"])
    if session["round"] >= QUIZ_QUESTIONS_PER_MATCH:
        await finish_quiz(chat_id, context, key)
        return
    available = [i for i in range(len(pool)) if i not in session["used_questions"]]
    if not available:
        session["used_questions"] = []
        available = list(range(len(pool)))
    idx = random.choice(available)
    session["used_questions"].append(idx)
    question, options, answer = pool[idx]
    session["round"] += 1
session["question"] = {
        "text": question,
        "options": options,
        "answer": answer,
        "first_correct": None,
        "answered": {}
    }
    session["status"] = "playing"
    rows = []
    for i, option in enumerate(options):
        rows.append([InlineKeyboardButton(
    for i, option in enumerate(options):
        rows.append([InlineKeyboardButton(option, callback_data=f"ans:{i}")])
    title = f"Round {session['round']}/{QUIZ_QUESTIONS_PER_MATCH}"
    await context.bot.send_message(
        chat_id,
        f"🧠 *{GAME_NAMES[key]}*\n{title}\n\n{question}",
        reply_markup=InlineKeyboardMarkup(rows),
        parse_mode="Markdown",
    )
    this_question = session["question"]
    await asyncio.sleep(DEFAULT_QUESTION_SECONDS)
    # Only time out the question that this coroutine created. A newer round may
    # already be running if every player answered early.
    if get_session(chat_id) is session and session["status"] == "playing" and session.get("question") is this_question:
        await resolve_quiz_round(chat_id, context, key, timed_out=True)


async def resolve_quiz_round(chat_id, context, key, timed_out=False):
    session = get_session(chat_id)
    if not session or not session.get("question"):
        return
    q = session["question"]
    session["question"] = None
    correct_text = q["options"][q["answer"]]
    if key == "last":
        for uid in list(session["alive"]):
            if q["answered"].get(uid) != q["answer"]:
                session["alive"].remove(uid)
        if len(session["alive"]) <= 1:
            if session["alive"]:
                winner = session["alive"][0]
                TOTAL_WINS[winner] += 1
                await context.bot.send_message(chat_id, f"🏆 {session['players'][winner]} is the Last Player Standing!")
            else:
                await context.bot.send_message(chat_id, "Nobody survived this round! No winner this time.")
            SESSIONS.pop(chat_id, None)
            return
        await context.bot.send_message(chat_id, f"Correct answer: *{correct_text}*\nStill in the game: {', '.join(session['players'][u] for u in session['alive'])}", parse_mode="Markdown")
        await asyncio.sleep(2)
        await send_quiz_round(chat_id, context, "last")
        return
    await context.bot.send_message(chat_id, f"✅ Correct answer: *{correct_text}*\n" + score_lines(session), parse_mode="Markdown")
    await asyncio.sleep(2)
    await send_quiz_round(chat_id, context, key)


def score_lines(session):
    return "\n".join(f"• {name}: {session['scores'][uid]} pts" for uid, name in session["players"].items())


async def finish_quiz(chat_id, context, key):
    session = get_session(chat_id)
    if not session:
        return
    ranking = sorted(session["players"], key=lambda uid: session["scores"][uid], reverse=True)
    top_score = session["scores"][ranking[0]]
    winners = [uid for uid in ranking if session["scores"][uid] == top_score]
    if key == "king":
        title = "👑 King of the Group"
    else:
        title = "🏆 Game Winner"
    if len(winners) == 1:
        TOTAL_WINS[winners[0]] += 1
        result = f"{title}: *{session['players'][winners[0]]}* with {top_score} points!"
    else:
        result = f"🤝 It's a tie between: {', '.join(session['players'][u] for u in winners)} ({top_score} points)."
        for uid in winners:
            TOTAL_WINS[uid] += 1
    await context.bot.send_message(chat_id, result + "\n\n" + score_lines(session), parse_mode="Markdown")
    SESSIONS.pop(chat_id, None)


async def callback_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    chat_id = query.message.chat_id if query.message else update.effective_chat.id
    session = get_session(chat_id)
    data = query.data
    if data == "join":
        ok, msg = await join_session(chat_id, query.from_user)
        await query.answer("Joined!" if ok else msg, show_alert=not ok)
        await query.message.reply_text(msg)
        return
    if not session:
        await query.answer("No active game.", show_alert=True)
        return
    uid = query.from_user.id
    if data == "tap_hit":
        if uid not in session["players"]:
            await query.answer("You are not in this match.", show_alert=True)
            return
        if not session.get("tap_open"):
            await query.answer("Too early! Wait for the button.", show_alert=True)
            return
        if session.get("tap_winner"):
            await query.answer("Someone already won this round.", show_alert=True)
            return
        session["tap_winner"] = uid
        session["tap_open"] = False
        elapsed = time.time() - session["tap_started"]
        session["scores"][uid] += 1
        TOTAL_POINTS[uid] += 1
        TOTAL_WINS[uid] += 1
        await query.message.reply_text(f"⚡ {session['players'][uid]} wins! Reaction time: {elapsed:.3f}s")
        SESSIONS.pop(chat_id, None)
        return
    if data.startswith("ans:"):
        if uid not in session["players"]:
            await query.answer("Join the match first.", show_alert=True)
            return
        q = session.get("question")
        if not q or uid in q["answered"]:
            await query.answer("You have already answered or the round ended.", show_alert=True)
            return
        chosen = int(data.split(":")[1])
        q["answered"][uid] = chosen
        if chosen == q["answer"]:
            session["scores"][uid] += 10
            TOTAL_POINTS[uid] += 10
            if q["first_correct"] is None:
                q["first_correct"] = uid
                session["scores"][uid] += 5
                TOTAL_POINTS[uid] += 5
            await query.answer("Correct! + points", show_alert=False)
        else:
            await query.answer("Not quite!", show_alert=False)
        if len(q["answered"]) >= len(session["players"]):
            await resolve_quiz_round(chat_id, context, session["key"])
        return
    if data.startswith("vote:"):
        if session["status"] != "voting" or uid not in session["players"]:
            await query.answer("Voting is not open for you.", show_alert=True)
            return
        target = int(data.split(":")[1])
        if target == uid:
            await query.answer("You cannot vote for yourself.", show_alert=True)
            return
        session["votes"][uid] = target
        await query.answer("Vote recorded.")
        if len(session["votes"]) >= len(session["players"]):
            counts = defaultdict(int)
            for target_id in session["votes"].values():
                counts[target_id] += 1
            max_votes = max(counts.values())
            accused = [u for u, count in counts.items() if count == max_votes]
            if len(accused) == 1 and accused[0] == session["spy_id"]:
                TOTAL_WINS.update({u: TOTAL_WINS[u] + 1 for u in session["players"] if u != session["spy_id"]})
                result = f"🎉 Civilians win! {session['players'][session['spy_id']]} was the spy."
            elif len(accused) == 1:
                TOTAL_WINS[session["spy_id"]] += 1
                result = f"🕵️ Spy wins! The group voted for {session['players'][accused[0]]}, but the spy was {session['players'][session['spy_id']]}."
            else:
                result = f"🤝 Vote tied! The spy was {session['players'][session['spy_id']]}."
            await query.message.reply_text(result)
            SESSIONS.pop(chat_id, None)
        return


async def message_game_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    session = get_session(chat_id)
    if not session or session["status"] != "playing":
        return
    uid = update.effective_user.id
    if uid not in session["players"]:
        return
    text = (update.message.text or "").strip()
    key = session["key"]
    if key == "number":
        if not text.isdigit():
            return
        guess = int(text)
        if not 1 <= guess <= 100:
            await update.message.reply_text("Guess a number from 1 to 100.")
            return
        session["attempts"][uid] += 1
        if guess == session["secret"]:
            TOTAL_WINS[uid] += 1
            TOTAL_POINTS[uid] += 10
            await update.message.reply_text(f"🎉 {session['players'][uid]} guessed it! The number was {guess}.")
            SESSIONS.pop(chat_id, None)
        elif guess < session["secret"]:
            await update.message.reply_text("⬆️ Too low! Guess higher.")
        else:
            await update.message.reply_text("⬇️ Too high! Guess lower.")
    elif key == "word":
        expected_uid = session["turn_order"][session["turn_index"] % len(session["turn_order"])]
        if uid != expected_uid:
            return
        word = re.sub(r"[^a-zA-Z]", "", text).lower()
        if not word:
            return
        if word in session["word_used"] or word[0] != session["current_word"][-1]:
            session["misses"][uid] += 1
            await update.message.reply_text(f"❌ Invalid word. It must start with '{session['current_word'][-1].upper()}' and cannot be repeated. Misses: {session['misses'][uid]}/3")
            if session["misses"][uid] >= 3:
                session["players"].pop(uid, None)
                session["turn_order"] = [p for p in session["turn_order"] if p != uid]
                if len(session["players"]) <= 1:
                    winner = next(iter(session["players"]), None)
                    if winner:
                        TOTAL_WINS[winner] += 1
                        await update.message.reply_text(f"🏆 {session['players'][winner]} wins Word Chain!")
                    SESSIONS.pop(chat_id, None)
                    return
        else:
            session["current_word"] = word
            session["word_used"].add(word)
            session["turn_index"] += 1
            session["misses"][uid] = 0
            await update.message.reply_text(f"✅ {word}\n{turn_text(session)} — next word starts with *{word[-1].upper()}*.", parse_mode="Markdown")


async def stopgame_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    session = get_session(chat_id)
    if not session:
        await update.message.reply_text("There is no active game.")
        return
    member = await context.bot.get_chat_member(chat_id, update.effective_user.id)
    is_admin = member.status in ("administrator", "creator")
    if update.effective_user.id != session["host"] and not is_admin:
        await update.message.reply_text("Only the host or a group admin can stop this game.")
        return
    SESSIONS.pop(chat_id, None)
    await update.message.reply_text("🛑 Game stopped.")


async def rules_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    raw = context.args[0].lower().replace("-", "_") if context.args else ""
    key = GAME_ALIASES.get(raw) if raw else None
    await update.message.reply_text(rules_text(key), parse_mode="Markdown")


async def score_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    session = get_session(update.effective_chat.id)
    if not session:
        await update.message.reply_text("No active match.")
        return
    await update.message.reply_text("📊 *Current score*\n" + score_lines(session), parse_mode="Markdown")


async def leaderboard_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not TOTAL_POINTS:
        await update.message.reply_text("No scores yet. Play a game to appear here!")
        return
    ranked = sorted(TOTAL_POINTS.items(), key=lambda item: item[1], reverse=True)[:10]
    lines = ["🏆 *GAME ZONE Leaderboard*"]
    for i, (uid, points) in enumerate(ranked, 1):
        lines.append(f"{i}. Player {uid} — {points} points")
    await update.message.reply_text("\n".join(lines), parse_mode="Markdown")


async def profile_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    await update.message.reply_text(
        f"👤 *Your GAME ZONE Profile*\n"
        f"Games played: {TOTAL_GAMES[uid]}\n"
        f"Wins: {TOTAL_WINS[uid]}\n"
        f"Points: {TOTAL_POINTS[uid]}",
        parse_mode="Markdown",
    )


def main():
    if not BOT_TOKEN:
        raise SystemExit(
            "BOT_TOKEN is missing. Set your token as an environment variable. "
            "Never share your bot token with anyone."
        )
    app = Application.builder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(CommandHandler("games", games_command))
    app.add_handler(CommandHandler("play", play_command))
    app.add_handler(CommandHandler("join", join_command))
    app.add_handler(CommandHandler("startgame", startgame_command))
    app.add_handler(CommandHandler("stopgame", stopgame_command))
    app.add_handler(CommandHandler("rules", rules_command))
    app.add_handler(CommandHandler("score", score_command))
    app.add_handler(CommandHandler("leaderboard", leaderboard_command))
    app.add_handler(CommandHandler("profile", profile_command))
    app.add_handler(CallbackQueryHandler(callback_handler))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, message_game_handler))
    print("GAME ZONE bot is running...")
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
