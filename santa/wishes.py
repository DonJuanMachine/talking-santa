"""Big wishes asked again (2026-11-28, Don's request). A trip ("take me to Disney World") or a huge grown-up gift ("a
real car") gets its topic note the first time (persona.TOPIC_NOTES). A child who asks for the SAME big wish again on a
later turn of the call is sent to their parents by name instead, or to their grown-up (persona.BIG_WISH_AGAIN).

"The same wish" is cues.big_wish's wish name: "Disney World" and "take me to Disney" are both "disney". A trip with no
place named ("trip": "can we go on a vacation?", "please take me") is the same wish as any trip, so "take me to Hawaii"
then "pleeease take me" counts as asking again.

A wish counts as asked once Santa answered that turn (the caller decides: not on FALLBACK, not when Hang up cut the
reply off). Each child, and the unnamed guest, is tracked separately, for this conversation only (a new Santa = a new
Call). Pure logic: no I/O, no model.
"""
from dataclasses import dataclass, field

TRIP = "trip"     # cues.big_wish's wish name for a trip with no place named


@dataclass
class ChildWishes:
    asked: set[tuple[str, str]] = field(default_factory=set)   # (topic, wish) answered earlier this call


class BigWishes:
    def __init__(self):
        self.kids: dict[str, ChildWishes] = {}

    @staticmethod
    def _key(name: str | None) -> str:
        return str(name).casefold() if name else ""

    def again(self, name: str | None, wish: tuple[str, str, str] | None) -> bool:
        """Did this child already ask for this big wish (cues.big_wish) on an earlier turn of this call? Pure."""
        if wish is None:
            return False
        topic, what = wish[0], wish[1]
        asked = self.kids.get(self._key(name), ChildWishes()).asked
        if topic == "trip" and (what == TRIP or any(t == "trip" and w == TRIP for t, w in asked)):
            return any(t == "trip" for t, _ in asked)
        return (topic, what) in asked

    def count(self, name: str | None, topic: str) -> int:
        """How many different big wishes of this topic the child asked for this call. Pure. For the trip note's
        example question (persona.TRIP_QUESTIONS), so a second trip does not repeat the first one's."""
        return sum(t == topic for t, _ in self.kids.get(self._key(name), ChildWishes()).asked)

    def advance(self, name: str | None, wish: tuple[str, str, str] | None) -> None:
        """Record that Santa answered this turn's big wish (None: the turn had none)."""
        if wish is not None:
            self.kids.setdefault(self._key(name), ChildWishes()).asked.add((wish[0], wish[1]))
