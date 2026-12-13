"""Basic checks for public names (usernames and display names).

Children use this app, so offensive or impersonating names are rejected.
This is a simple word list, not a full moderation system: it catches the
common cases, and you can extend the lists below.
"""
import re

# Unambiguous words: blocked anywhere inside a name ("xXfuckXx").
_BLOCK_ANYWHERE = (
    "fuck", "shit", "cunt", "bitch", "whore", "slut", "pussy", "nigger", "nigga",
    "faggot", "retard", "bastard", "porn", "penis", "vagina", "boob",
    "dildo", "jizz", "twat", "killyourself", "hitler", "asshole", "dickhead", "cocksuck",
)
# Short words that appear inside innocent words ("class", "grape", "sussex"):
# blocked only as a whole word ("big_ass", "Ass Man").
_BLOCK_WHOLE_WORD = (
    "ass", "arse", "dick", "cock", "tit", "tits", "sex", "sexy", "rape", "nazi",
    "kkk", "hoe", "nude", "nudes", "anal", "piss", "crap", "damn", "hell",
    "cum", "fag", "kys", "wank",
)
# Names that could be mistaken for staff or the app itself.
_RESERVED = (
    "admin", "administrator", "moderator", "mod", "quickmind", "support", "official",
    "staff", "system", "root", "owner", "help", "null", "undefined", "anonymous",
    "privateplayer",
)
# Words that are fine even though they contain a blocked fragment.
_ALLOW = ("scunthorpe", "shitake")

_LEET = str.maketrans({"0": "o", "1": "i", "3": "e", "4": "a", "5": "s", "7": "t", "@": "a", "$": "s", "!": "i", "|": "i"})


def _normalize(text: str) -> str:
    return text.lower().translate(_LEET)


def problem_with(name: str) -> str | None:
    """Return a short reason if `name` isn't allowed, else None."""
    norm = _normalize(name)
    words = [w for w in re.split(r"[^a-z]+", norm) if w]
    squashed = "".join(words)

    for allowed in _ALLOW:
        squashed = squashed.replace(allowed, "")

    if any(bad in squashed for bad in _BLOCK_ANYWHERE):
        return "Please choose a different name. That one isn't allowed."
    if any(w in _BLOCK_WHOLE_WORD for w in words):
        return "Please choose a different name. That one isn't allowed."
    letters = re.sub(r"[^a-z]", "", name.lower())  # "Admin_1" -> "admin"
    if letters in _RESERVED or any(r in letters for r in ("admin", "moderator", "quickmind")):
        return "That name is reserved. Please choose another."
    return None
