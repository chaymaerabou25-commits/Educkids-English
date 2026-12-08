import random

WORDS = {
    "beginner": {
        "Animals": ["dog", "bird", "fish", "horse", "rabbit", "duck"],
        "Food": ["apple", "bread", "milk", "banana", "cheese", "egg"],
        "School": ["book", "pen", "desk", "bag", "chair", "ruler"],
        "Colors": ["red", "blue", "green", "yellow", "purple", "orange"],
    },
    # ajoutez "elementary" et "intermediate" (mots plus longs)
}

def pick_word(level, topic, recent):
    topics = WORDS.get(level, WORDS["beginner"])
    pool = topics.get(topic) or [w for ws in topics.values() for w in ws]
    fresh = [w for w in pool if w not in recent] or pool
    return random.choice(fresh)