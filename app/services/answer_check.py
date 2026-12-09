"""Correction STRICTE des réponses orales : c'est Python qui décide, jamais l'IA.

Règles :
- majuscules, accents, ponctuation et petits mots de politesse sont ignorés
  (« It's a dog! » -> « dog ») ;
- la réponse doit être EXACTEMENT la bonne réponse (ou l'une des variantes acceptées) ;
- « dog or cat » est refusé : on ne peut pas gagner en citant plusieurs mots ;
- une faute de frappe d'une lettre n'est tolérée que sur les mots longs (6 lettres ou plus).
"""

import re
import unicodedata
from difflib import SequenceMatcher

# Mots qui n'apportent rien à la réponse : « it is a », « I think »...
_FILLERS = {
    "it", "its", "is", "are", "a", "an", "the", "i", "think", "they", "this", "that",
    "maybe", "um", "uh", "er", "hmm", "answer", "my", "was", "were",
}

MAX_WORDS = 12  # au-delà, ce n'est plus une réponse courte
FUZZY_MIN_LENGTH = 6
FUZZY_RATIO = 0.9


def normalize(text):
    """Minuscules, sans accents, sans ponctuation, espaces compactés."""
    text = unicodedata.normalize("NFKD", str(text or "").lower())
    text = "".join(c for c in text if not unicodedata.combining(c))
    text = text.replace("'", "").replace("’", "")
    text = re.sub(r"[^a-z0-9 ]+", " ", text)
    return " ".join(text.split())


def core_tokens(text):
    """Les mots utiles de la réponse, sans les petits mots de remplissage."""
    return [w for w in normalize(text).split() if w not in _FILLERS]


def is_unclear(text):
    """Vrai si on ne peut pas juger : vide, ou beaucoup trop long pour une réponse courte."""
    words = normalize(text).split()
    return not words or len(words) > MAX_WORDS


def is_correct(given, expected, accepted=()):
    """Vrai seulement si `given` est la bonne réponse (ou une variante acceptée)."""
    given_core = " ".join(core_tokens(given))
    if not given_core:
        return False

    for candidate in (expected, *accepted):
        wanted = " ".join(core_tokens(candidate)) or normalize(candidate)
        if not wanted:
            continue
        if given_core == wanted:
            return True
        # Petite faute de frappe, seulement sur un mot long : « elephnat » ~ « elephant ».
        if (
            len(wanted) >= FUZZY_MIN_LENGTH
            and " " not in wanted
            and " " not in given_core
            and SequenceMatcher(None, given_core, wanted).ratio() >= FUZZY_RATIO
        ):
            return True
    return False
