"""English word handling shared by keyword extraction and search."""

import unicodedata

STOPWORDS = frozenset(
    """a about after again all also am an and any are as at be because been before being
    but by can could did do does doing done each few for from further get gets
    getting go goes going gonna got had has have having he her here hers him his how i
    if in into is it its itself just kind know let lets like lot make makes many may me
    mean might more most much must my no nor not now of off oh ok okay on once one only
    or other our ours out over own really right said same say says see she should so
    some something sort such than thank thanks that the their theirs them then there
    these they thing things think this those through to too uh um under until up us very
    want was way we well were what when where which while who whom whose why will with
    would yeah yes you your yours
    s t d m ll re ve don didn doesn isn wasn aren won wouldn couldn shouldn hasn haven
    happen happened happens tell explain discussed mentioned video recording""".split()
)


def words(text: str) -> list[str]:
    normalized = unicodedata.normalize("NFC", text.casefold())
    return "".join(
        c if c.isalnum() or unicodedata.category(c).startswith("M") else " "
        for c in normalized
    ).split()


def content_words(text: str) -> list[str]:
    """Drop filler words, unless the text contains nothing else."""
    found = words(text)
    return [w for w in found if w not in STOPWORDS] or found
