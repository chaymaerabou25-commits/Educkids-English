"""Mémoire des quiz en cours.

La bonne réponse reste ICI, côté serveur : le navigateur ne reçoit que la question et
un identifiant aléatoire. (Un cookie de session est lisible par l'enfant et limité à
4 Ko, donc on ne peut pas y mettre les réponses.)

Limite à connaître : cette mémoire est vidée quand le serveur redémarre. Pour une vraie
mise en production, on la remplacerait par une table SQLite ou Redis.
"""

import secrets
import threading
import time

MAX_AGE_SECONDS = 2 * 60 * 60  # un quiz oublié est supprimé au bout de 2 h
MAX_QUIZZES = 500

_quizzes = {}
_lock = threading.Lock()


def _cleanup(now):
    old = [k for k, q in _quizzes.items() if now - q["created"] > MAX_AGE_SECONDS]
    for key in old:
        del _quizzes[key]
    # Si c'est encore trop plein, on supprime les plus anciens.
    while len(_quizzes) > MAX_QUIZZES:
        oldest = min(_quizzes, key=lambda k: _quizzes[k]["created"])
        del _quizzes[oldest]


def create(user, kind, level, items):
    """Crée un quiz et renvoie son identifiant. Un joueur n'a qu'un quiz actif par jeu."""
    now = time.time()
    with _lock:
        _cleanup(now)
        for key in [k for k, q in _quizzes.items() if q["user"] == user and q["kind"] == kind]:
            del _quizzes[key]
        quiz_id = secrets.token_urlsafe(16)
        _quizzes[quiz_id] = {
            "user": user,
            "kind": kind,
            "level": level,
            "items": items,
            "index": 0,        # numéro de la question en cours
            "attempts": 0,     # essais déjà faits sur la question en cours
            "points": 0,       # 2 points du premier coup, 1 point au 2e essai
            "finished": False,
            "created": now,
        }
        return quiz_id


def get(quiz_id, user, kind):
    """Le quiz s'il appartient bien à ce joueur et à ce jeu, sinon None."""
    with _lock:
        quiz = _quizzes.get(quiz_id) if isinstance(quiz_id, str) else None
        if quiz is None or quiz["user"] != user or quiz["kind"] != kind:
            return None
        return quiz
