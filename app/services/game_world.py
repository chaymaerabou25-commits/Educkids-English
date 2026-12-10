import json
from datetime import date
from app.database.connection import get_db_connection

AVATARS = [
    {"id": "leo-lion", "name": "Leo the Lion", "category": "Animals", "personality": "Brave & Cheerful", "color": "#FF9F1C", "bg": "#FFF1D6", "emoji": "🦁", "unlock_cost": 0},
    {"id": "pip-panda", "name": "Pip the Panda", "category": "Animals", "personality": "Calm & Curious", "color": "#2EC4B6", "bg": "#E0FBF8", "emoji": "🐼", "unlock_cost": 0},
    {"id": "finn-fox", "name": "Finn the Fox", "category": "Animals", "personality": "Clever & Quick", "color": "#FF6B35", "bg": "#FFE8DF", "emoji": "🦊", "unlock_cost": 0},
    {"id": "ruby-rabbit", "name": "Ruby the Rabbit", "category": "Animals", "personality": "Energetic & Kind", "color": "#FF70A6", "bg": "#FFE5F0", "emoji": "🐰", "unlock_cost": 0},
    {"id": "taro-tiger", "name": "Taro the Tiger", "category": "Animals", "personality": "Bold Explorer", "color": "#F77F00", "bg": "#FFF0DB", "emoji": "🐯", "unlock_cost": 0},
    {"id": "milo-monkey", "name": "Milo the Monkey", "category": "Animals", "personality": "Playful & Funny", "color": "#8AC926", "bg": "#EEFAD9", "emoji": "🐵", "unlock_cost": 0},
    {"id": "byte-bot", "name": "Byte the Robot", "category": "Robots", "personality": "Smart & Musical", "color": "#3A86FF", "bg": "#E2EEFF", "emoji": "🤖", "unlock_cost": 0},
    {"id": "rex-dino", "name": "Rex the T-Rex", "category": "Dinosaurs", "personality": "Friendly Giant", "color": "#38B000", "bg": "#E3F9D8", "emoji": "🦖", "unlock_cost": 0},
    {"id": "trixie-trike", "name": "Trixie Triceratops", "category": "Dinosaurs", "personality": "Creative Star", "color": "#8338EC", "bg": "#EFE5FF", "emoji": "🦕", "unlock_cost": 0},
    {"id": "nova-bot", "name": "Nova Astro-Bot", "category": "Robots", "personality": "Cosmic Champion", "color": "#FF006E", "bg": "#FFE0EE", "emoji": "🚀", "unlock_cost": 150},
]

ACCESSORIES = [
    {"id": "none", "name": "Classic Look", "emoji": "✨", "cost": 0},
    {"id": "explorer-hat", "name": "Jungle Explorer Hat", "emoji": "🤠", "cost": 40},
    {"id": "star-glasses", "name": "Superstar Glasses", "emoji": "😎", "cost": 60},
    {"id": "royal-crown", "name": "Golden Crown", "emoji": "👑", "cost": 100},
    {"id": "magic-headphones", "name": "DJ Headphones", "emoji": "🎧", "cost": 80},
    {"id": "hero-cape", "name": "Candy Hero Cape", "emoji": "🦸", "cost": 120},
]

WORLDS = [
    {
        "id": "world-1",
        "name": "World 1 — Jungle Adventure",
        "theme": "jungle",
        "subtitle": "Master first words, greetings, colors & jungle animals!",
        "reward_badge": "jungle-explorer",
        "reward_coins": 100,
        "levels": [
            {"code": "w1-l1", "number": 1, "title": "Greetings", "topic": "Everyday English", "game": "pronunciation", "difficulty": "beginner", "boss": False, "icon": "👋", "x": 22},
            {"code": "w1-l2", "number": 2, "title": "Colors", "topic": "Colors", "game": "vocabulary-listening", "difficulty": "beginner", "boss": False, "icon": "🌈", "x": 68},
            {"code": "w1-l3", "number": 3, "title": "Animals", "topic": "Animals", "game": "oral-quiz", "difficulty": "beginner", "boss": False, "icon": "🦁", "x": 30},
            {"code": "w1-l4", "number": 4, "title": "Numbers", "topic": "Everyday English", "game": "vocabulary-listening", "difficulty": "beginner", "boss": False, "icon": "🔢", "x": 72},
            {"code": "w1-l5", "number": 5, "title": "Basic Words", "topic": "School", "game": "pronunciation", "difficulty": "beginner", "boss": False, "icon": "🎒", "x": 28},
            {"code": "w1-boss", "number": 6, "title": "Jungle Boss", "topic": "Animals", "game": "oral-quiz", "difficulty": "beginner", "boss": True, "icon": "🏆", "x": 50},
        ],
    },
    {
        "id": "world-2",
        "name": "World 2 — Candy Kingdom",
        "theme": "candy",
        "subtitle": "Explore delicious foods, family & everyday expressions!",
        "reward_badge": "candy-master",
        "reward_coins": 150,
        "levels": [
            {"code": "w2-l1", "number": 7, "title": "Yummy Food", "topic": "Food", "game": "pronunciation", "difficulty": "elementary", "boss": False, "icon": "🧁", "x": 25},
            {"code": "w2-l2", "number": 8, "title": "Sweet Fruits", "topic": "Food", "game": "vocabulary-listening", "difficulty": "elementary", "boss": False, "icon": "🍓", "x": 70},
            {"code": "w2-l3", "number": 9, "title": "My Family", "topic": "Family", "game": "oral-quiz", "difficulty": "elementary", "boss": False, "icon": "👨‍👩‍👧", "x": 32},
            {"code": "w2-l4", "number": 10, "title": "Expressions", "topic": "Everyday English", "game": "vocabulary-listening", "difficulty": "elementary", "boss": False, "icon": "💬", "x": 68},
            {"code": "w2-boss", "number": 11, "title": "Candy Master", "topic": "Food", "game": "oral-quiz", "difficulty": "elementary", "boss": True, "icon": "👑", "x": 50},
        ],
    },
    {
        "id": "world-3",
        "name": "World 3 — Robot City",
        "theme": "robot",
        "subtitle": "Power up your grammar, sentences & listening skills!",
        "reward_badge": "robo-champion",
        "reward_coins": 250,
        "levels": [
            {"code": "w3-l1", "number": 12, "title": "School Tech", "topic": "School", "game": "pronunciation", "difficulty": "intermediate", "boss": False, "icon": "🤖", "x": 24},
            {"code": "w3-l2", "number": 13, "title": "Smart Grammar", "topic": "Everyday English", "game": "oral-quiz", "difficulty": "intermediate", "boss": False, "icon": "⚡", "x": 72},
            {"code": "w3-l3", "number": 14, "title": "Story Listening", "topic": "Family", "game": "vocabulary-listening", "difficulty": "intermediate", "boss": False, "icon": "🎧", "x": 30},
            {"code": "w3-boss", "number": 15, "title": "Robo Champion", "topic": "Everyday English", "game": "oral-quiz", "difficulty": "intermediate", "boss": True, "icon": "🚀", "x": 50},
        ],
    },
]

PLACEMENT_QUESTIONS = [
    {"id": "q1", "skill": "vocabulary", "difficulty": 1, "prompt": "What color is a ripe banana?", "audio": "", "options": ["Yellow", "Blue", "Purple", "Black"], "correct": 0},
    {"id": "q2", "skill": "vocabulary", "difficulty": 1, "prompt": "Which animal says 'Meow'?", "audio": "", "options": ["Dog", "Cat", "Cow", "Duck"], "correct": 1},
    {"id": "q3", "skill": "listening", "difficulty": 1, "prompt": "Listen carefully and pick what you hear:", "audio": "I have three red apples.", "options": ["Two green apples", "Three red apples", "Three blue balls", "Five red pears"], "correct": 1},
    {"id": "q4", "skill": "grammar", "difficulty": 2, "prompt": "Complete the sentence: 'She ___ to school every day.'", "audio": "", "options": ["go", "goes", "going", "gone"], "correct": 1},
    {"id": "q5", "skill": "reading", "difficulty": 2, "prompt": "Read: 'Tom wears a warm coat because it is snowing.' Why does Tom wear a coat?", "audio": "", "options": ["It is hot.", "It is cold and snowing.", "He is swimming.", "It is bedtime."], "correct": 1},
    {"id": "q6", "skill": "listening", "difficulty": 2, "prompt": "Listen to the teacher and answer: When does Anna play football?", "audio": "Anna plays football with her brother on Saturday morning.", "options": ["On Monday night", "On Friday afternoon", "On Saturday morning", "On Sunday evening"], "correct": 2},
    {"id": "q7", "skill": "grammar", "difficulty": 3, "prompt": "Choose the right past tense: 'Yesterday we ___ to the science museum.'", "audio": "", "options": ["go", "goed", "went", "going"], "correct": 2},
    {"id": "q8", "skill": "reading", "difficulty": 3, "prompt": "Read: 'Although Mia was tired, she finished her English homework before dinner.' What did Mia do?", "audio": "", "options": ["She went to sleep early.", "She completed her homework.", "She forgot her book.", "She skipped dinner."], "correct": 1},
]

BADGES = {
    "first-step": {"title": "First Adventure", "icon": "🌟", "desc": "Completed your placement quest!"},
    "jungle-explorer": {"title": "Jungle Explorer", "icon": "🌴", "desc": "Conquered World 1: Jungle Adventure!"},
    "candy-master": {"title": "Candy Master", "icon": "🍭", "desc": "Conquered World 2: Candy Kingdom!"},
    "robo-champion": {"title": "Robo Champion", "icon": "🤖", "desc": "Conquered World 3: Robot City!"},
    "voice-star": {"title": "Golden Voice", "icon": "🎤", "desc": "Scored 90+ in AI Pronunciation!"},
    "streak-3": {"title": "3-Day Streak", "icon": "🔥", "desc": "Practiced English 3 days in a row!"},
}


def evaluate_placement(answers: dict) -> dict:
    """Compute proficiency level from actual answers (never from user age)."""
    weights = {1: 10, 2: 15, 3: 20}
    total_weight = sum(weights[q["difficulty"]] for q in PLACEMENT_QUESTIONS)
    earned_weight = 0
    skill_totals = {"vocabulary": [0, 0], "grammar": [0, 0], "reading": [0, 0], "listening": [0, 0]}

    for q in PLACEMENT_QUESTIONS:
        w = weights[q["difficulty"]]
        skill_totals[q["skill"]][1] += 1
        chosen = answers.get(q["id"])
        if isinstance(chosen, int) and chosen == q["correct"]:
            earned_weight += w
            skill_totals[q["skill"]][0] += 1

    pct = round(100 * earned_weight / total_weight)
    skill_pct = {
        k: round(100 * v[0] / max(1, v[1])) for k, v in skill_totals.items()
    }

    if pct >= 75:
        level, cefr, unlock_until = "intermediate", "Intermediate (B1)", 12
        summary = "Awesome! You understand stories, grammar, and spoken English very well. Robot City is unlocked for you!"
    elif pct >= 42:
        level, cefr, unlock_until = "elementary", "Elementary (A2)", 7
        summary = "Great job! You know everyday words and sentences. You can jump straight into Candy Kingdom or replay Jungle Adventure!"
    else:
        level, cefr, unlock_until = "beginner", "Beginner (Pre-A1 / A1)", 1
        summary = "Welcome explorer! We will start step-by-step in Jungle Adventure with fun words, colors, and animals!"

    weakest = min(skill_pct, key=skill_pct.get)
    strongest = max(skill_pct, key=skill_pct.get)
    return {
        "score": pct,
        "level": level,
        "cefr": cefr,
        "unlock_until": unlock_until,
        "skill_scores": skill_pct,
        "strongest": strongest,
        "weakest": weakest,
        "summary": summary,
    }


def get_student_state(username: str) -> dict:
    conn = get_db_connection()
    user = conn.execute("SELECT * FROM users WHERE username = ?", (username.lower(),)).fetchone()
    if not user:
        conn.close()
        return {}

    uid = user["id"]
    today = date.today().isoformat()
    conn.execute(
        """INSERT OR IGNORE INTO daily_missions (user_id, mission_date, mission_type, target_count, reward_coins)
           VALUES (?, ?, 'complete_2_games', 2, 40)""",
        (uid, today),
    )
    conn.commit()

    profile = conn.execute("SELECT * FROM student_learning_profile WHERE user_id = ?", (uid,)).fetchone()
    progress_rows = conn.execute("SELECT * FROM level_progress WHERE user_id = ?", (uid,)).fetchall()
    badges_rows = conn.execute("SELECT badge_code FROM student_badges WHERE user_id = ?", (uid,)).fetchall()
    mission = conn.execute(
        "SELECT * FROM daily_missions WHERE user_id = ? AND mission_date = ?", (uid, today)
    ).fetchone()
    history = conn.execute(
        "SELECT * FROM learning_history WHERE user_id = ? ORDER BY id DESC LIMIT 6", (uid,)
    ).fetchall()
    conn.close()

    progress_map = {r["level_code"]: dict(r) for r in progress_rows}
    avatar = next((a for a in AVATARS if a["id"] == user["avatar_id"]), AVATARS[0])
    accessory = next((ac for ac in ACCESSORIES if ac["id"] == user["avatar_accessory"]), ACCESSORIES[0])

    # Build map state with sequential unlocking
    worlds_state = []
    previous_completed = True
    next_level = None
    total_levels = 0
    completed_levels = 0

    for w in WORLDS:
        w_copy = dict(w)
        w_levels = []
        for idx, lvl in enumerate(w["levels"]):
            total_levels += 1
            rec = progress_map.get(lvl["code"])
            is_completed = bool(rec and rec["completed"])
            if is_completed:
                completed_levels += 1
            unlocked = (w["id"] == "world-1" and idx == 0) or previous_completed or is_completed
            if unlocked and not is_completed and next_level is None:
                next_level = lvl
            w_levels.append({
                **lvl,
                "unlocked": unlocked,
                "completed": is_completed,
                "stars": rec["stars_earned"] if rec else 0,
                "best_score": rec["best_score"] if rec else 0,
            })
            previous_completed = is_completed
        w_copy["levels"] = w_levels
        worlds_state.append(w_copy)

    if next_level is None:
        next_level = WORLDS[0]["levels"][0]

    return {
        "user": dict(user),
        "avatar": avatar,
        "accessory": accessory,
        "profile": dict(profile) if profile else {},
        "worlds": worlds_state,
        "next_level": next_level,
        "completed_levels": completed_levels,
        "total_levels": total_levels,
        "badges": [BADGES[b["badge_code"]] for b in badges_rows if b["badge_code"] in BADGES],
        "mission": dict(mission) if mission else None,
        "history": [dict(h) for h in history],
        "unlocked_accessories": json.loads(user["unlocked_accessories"] or '["none"]'),
        "unlocked_avatars": json.loads(user["unlocked_avatars"] or '["leo-lion"]'),
    }


def record_activity_result(username: str, game_type: str, topic: str, level: str, score: int, level_code: str = "", new_words=(), weak_concept: str = ""):
    conn = get_db_connection()
    user = conn.execute("SELECT * FROM users WHERE username = ?", (username.lower(),)).fetchone()
    if not user:
        conn.close()
        return {}

    uid = user["id"]
    stars = 3 if score >= 85 else (2 if score >= 65 else (1 if score >= 40 else 0))
    coins = 10 + (stars * 10)
    today = date.today().isoformat()

    conn.execute(
        """INSERT INTO learning_history (user_id, game_type, topic, level, score, stars_earned, coins_earned)
           VALUES (?, ?, ?, ?, ?, ?, ?)""",
        (uid, game_type, topic, level, score, stars, coins),
    )

    if level_code:
        existing = conn.execute(
            "SELECT * FROM level_progress WHERE user_id = ? AND level_code = ?", (uid, level_code)
        ).fetchone()
        if existing:
            star_diff = max(0, stars - existing["stars_earned"])
            conn.execute(
                """UPDATE level_progress
                   SET stars_earned = MAX(stars_earned, ?),
                       best_score = MAX(best_score, ?),
                       completed = CASE WHEN ? >= 1 THEN 1 ELSE completed END
                   WHERE user_id = ? AND level_code = ?""",
                (stars, score, stars, uid, level_code),
            )
            conn.execute("UPDATE users SET stars = stars + ? WHERE id = ?", (star_diff, uid))
        else:
            conn.execute(
                """INSERT INTO level_progress (user_id, level_code, stars_earned, best_score, completed)
                   VALUES (?, ?, ?, ?, ?)""",
                (uid, level_code, stars, score, 1 if stars >= 1 else 0),
            )
            conn.execute("UPDATE users SET stars = stars + ? WHERE id = ?", (stars, uid))

    conn.execute("UPDATE users SET coins = coins + ?, last_active_date = ? WHERE id = ?", (coins, today, uid))
    conn.execute(
        """UPDATE daily_missions
           SET current_count = MIN(target_count, current_count + 1)
           WHERE user_id = ? AND mission_date = ?""",
        (uid, today),
    )

    # Adaptive AI difficulty adjustment
    prof = conn.execute("SELECT * FROM student_learning_profile WHERE user_id = ?", (uid,)).fetchone()
    if prof:
        c_ok = prof["consecutive_correct"] + 1 if score >= 75 else 0
        c_bad = prof["consecutive_wrong"] + 1 if score < 50 else 0
        diff = prof["adaptive_difficulty"]
        order = ["beginner", "elementary", "intermediate"]
        idx = order.index(diff) if diff in order else 0
        if c_ok >= 3 and idx < 2:
            diff = order[idx + 1]
            c_ok = 0
        elif c_bad >= 2 and idx > 0:
            diff = order[idx - 1]
            c_bad = 0

        mastered = set(json.loads(prof["vocabulary_mastered"] or "[]"))
        if score >= 75:
            mastered.update(w for w in new_words if w)
        weak = set(json.loads(prof["difficult_concepts"] or "[]"))
        if score < 50 and weak_concept:
            weak.add(weak_concept)

        conn.execute(
            """UPDATE student_learning_profile
               SET adaptive_difficulty = ?,
                   consecutive_correct = ?,
                   consecutive_wrong = ?,
                   vocabulary_mastered = ?,
                   difficult_concepts = ?,
                   total_activities = total_activities + 1,
                   recommended_topic = ?,
                   updated_at = CURRENT_TIMESTAMP
               WHERE user_id = ?""",
            (diff, c_ok, c_bad, json.dumps(list(mastered)[-40:]), json.dumps(list(weak)[-15:]), topic, uid),
        )

    if game_type == "pronunciation" and score >= 90:
        conn.execute("INSERT OR IGNORE INTO student_badges (user_id, badge_code) VALUES (?, 'voice-star')", (uid,))

    conn.commit()
    conn.close()
    return {"stars": stars, "coins": coins}