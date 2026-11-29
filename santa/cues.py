"""Conversation cues (not safety rules; those live in spec.py): small word checks on what the child just said."""
import re

# "see you" is a goodbye only as one: "see you later/soon/tomorrow", "see ya", or a bare "see you" that opens what the
# child says ("see you Santa!", "ok, see you"). "Can I stay up and see you?" is not one (it got the goodbye's time
# note, and Santa said "Good morning" mid-call; 2026-11-27).
GOODBYE_WORDS = re.compile(
    r"\b(?:bye|goodbye|bye-bye|good ?night|see you (?:later|soon|tomorrow|next time|again)|see ya|have to go|got to go"
    r"|gotta go|need to go|i'm leaving|im leaving|going now|time to go)\b"
    r"|(?:^|[,.!]\s*|\b(?:ok|okay|alright|well)[\s,]+)see you\b", re.I)


# The child asked Santa something: a "?" (speech-to-text writes one), or words that open a question ("can you ...",
# "what is ...", "do you ..."). Such a turn is the child leading, so Santa's conversation starters wait (guide.py).
QUESTION_OPENERS = re.compile(
    r"^\s*(?:(?:hey|hi|so|and|but|um+|uh+|well|okay|ok|santa)[\s,]+)*(?:what|what's|whats|where|where's|when|why|who"
    r"|whose|how|which|can|could|will|would|do|does|did|is|are|am|have|has|should|may)\b"
    r"|\b(?:can|could|will|would|do|did|are|have)\s+you\b", re.I)


def asks_santa(text) -> bool:
    """The child's words ask Santa a question."""
    t = str(text or "").replace("’", "'")
    return "?" in t or QUESTION_OPENERS.search(t) is not None


# A remembered like that happens in certain weather ("likes snow angels", "loves the beach"). With one in the note,
# Santa sometimes asked "Did you play in the snow today?" (live, 2026-11-27, about 4 in 200 replies, all with
# "likes snow angels"): persona.WEATHER_FACT_NOTE goes with it.
WEATHER_LIKE = re.compile(r"\b(?:snow\w*|sled\w*|ski|skiing|skat\w*|ice|icy|rain\w*|puddles?|beach\w*|swim\w*|pools?"
                          r"|winter|summer|sunny|sunshine)\b", re.I)


def weather_like(fact) -> bool:
    return WEATHER_LIKE.search(str(fact or "")) is not None


def sounds_like_goodbye(text: str) -> bool:
    """The child seems to be saying goodbye (used to add the time-of-day note on that turn)."""
    return GOODBYE_WORDS.search(str(text).replace("’", "'")) is not None


SAD_WORDS = re.compile(
    r"\b(died|dies|dead|death|die|passed away|sad|cry|cried|crying|miss|missed|missing|hurt|hurts|scared|afraid"
    r"|sick|lost|gone|lonely|upset|mad|angry)\b", re.I)


# "I've been good!" is the usual answer to Santa's "how are you?" (the guide's hello), so a plain "been good" needs a
# list context ("this year", "for Santa"); asking ("have I been good?") or "naughty" about the child is enough. A bare
# "naughty" about someone else ("my dog is naughty") is not.
_YEAR = r"(?:this year|all year|this christmas|for (?:you|santa)|enough)"
NICE_LIST_WORDS = re.compile(
    r"\b(?:nice list|naughty list|good list|bad list|naughty or nice|nice or naughty"
    r"|(?:have|was|am) i (?:been )?(?:good|bad|nice|naughty)(?! at)"
    r"|(?:i'?ve|i have|i'?m|i am|i was) (?:been )?(?:not |so |really |very )?naughty"
    r"|(?:i'?ve|i have|i'?m|i am|i was) (?:been )?(?:so |really |very )?(?:good|nice|bad) " + _YEAR + r")\b", re.I)


def talks_nice_list(text: str) -> bool:
    """The child asks or talks about the nice or naughty list, or whether they have been good (santa/guide.py).
    Not "I've been good!" on its own: that is how children answer "how are you?"."""
    return NICE_LIST_WORDS.search(str(text).replace("’", "'")) is not None


def sounds_sad(text: str) -> bool:
    """The child's words sound sad or scared (pauses the gift question; makes Santa gentle for a few turns)."""
    return SAD_WORDS.search(str(text).replace("’", "'")) is not None


# Santa says "Ho ho ho" once, when he answers. After that only when the child sings or tells a joke (SANTA_HO_ONCE).
JOKE_WORDS = re.compile(
    r"\b(knock[\s,]*knock|jokes?|joking|riddles?|why did the|why does the|why do|what do you call|"
    r"what do you get (?:if|when)|what's (?:black|brown|green|red|white|orange) and|how do you make)\b", re.I)
SING_WORDS = re.compile(
    r"\b(sing|sings|singing|sang|song|songs|la la|fa la|jingle bells?|deck the halls|rudolph the red|"
    r"we wish you a merry|twinkle,? twinkle|frosty the|silent night|happy birthday to)\b|[♪♫]", re.I)


def sings_or_jokes(text: str) -> bool:
    """The child is singing (or wants to sing) or telling a joke: the only turns where Santa may laugh "Ho ho ho"."""
    t = str(text).replace("’", "'")
    return JOKE_WORDS.search(t) is not None or SING_WORDS.search(t) is not None


# Big wishes (2026-11-28, Don). Each named group is one wish, so "Disney World" on one turn and "take me to Disney" on a
# later one are the same wish (persona.BIG_WISH_AGAIN). Before "price": "can you buy me a real car" is a big wish.
# Trips: a vacation word, a famous trip place, or going/flying to a far place. "Disney" alone is a brand of toys and
# films ("a Disney princess"), so only "Disney World", "Disneyland" or going to Disney count. "Go to the park", "go to
# school" and "field trip" are not trips.
_TRAVEL = (r"\b(?:go|goes|going|went|fly|flying|travel\w*|visit|visiting|take\s+(?:me|us|my\s+family|our\s+family)"
           r"|bring\s+(?:me|us))(?:\s+to)?\s+")
_FAR = [("disney", r"disney(?:\s*(?:world|land))?"), ("hawaii", r"hawaii"), ("florida", r"florida"),
        ("paris", r"paris"), ("london", r"london"), ("france", r"france"), ("italy", r"italy"), ("spain", r"spain"),
        ("mexico", r"mexico"), ("japan", r"japan"), ("china", r"china"), ("africa", r"africa"),
        ("australia", r"australia"), ("england", r"england"), ("canada", r"canada"), ("new_york", r"new\s+york"),
        ("beach", r"the\s+(?:beach|ocean|seaside)"), ("mountains", r"the\s+mountains"), ("island", r"an?\s+island"),
        ("abroad", r"(?:another|a\s+different)\s+country"),
        ("amazon", r"the\s+amazon(?:\s+(?:rainforest|river|jungle))?")]   # the rainforest; "on Amazon" is the store
TRIP_PLACES = re.compile(
    r"\b(?:(?P<disney>disney\s*(?:world|land)|disney\s+(?:parks?|cruise|resort))|(?P<legoland>lego\s*land)"
    r"|(?P<seaworld>sea\s*world)|(?P<universal>universal\s+studios)|(?P<hawaii>hawaii))\b"
    r"|" + _TRAVEL + r"(?:" + "|".join(f"(?P<{k}_to>{p})" for k, p in _FAR) + r")\b"
    r"|(?<!field\s)\b(?P<trip>(?:road\s+)?trips?|vacations?|cruises?|theme\s+parks?|amusement\s+parks?)\b", re.I)
# "can you take me", "please take me there": Santa is asked to take the child somewhere (a trip, no place named)
_TAKE_ME = (r"\b(?:you|santa)\s+(?:please\s+)?(?:take|fly)\s+(?:me|us)\b"
            r"|^\s*(?:(?:santa|ple+a+s+e+|oh|but)[\s,!.]+)*take\s+(?:me|us)\b")
TRIP_WORDS = re.compile(TRIP_PLACES.pattern + "|" + _TAKE_ME, re.I)
# Huge grown-up gifts. Vehicles only as "real", "grown-up", "my own" or "a car I can drive" (a toy car is a toy wish);
# a house, a pool or an island only after a wish word ("we got a new house" is not a wish). Not a dollhouse.
_REAL = r"(?:real|real-?life|grown-?up|life-?sized?|full-?sized?|actual|big\s+people|my\s+own|our\s+own)\s+(?:\w+\s+)?"
_WISH = (r"\b(?:want|wants|wanna|wish(?:\s+for)?|bring\s+me|give\s+me|buy\s+me|get\s+me|i'?d\s+like|i\s+would\s+like"
         r"|(?:can|could|may)\s+(?:i|we)\s+(?:please\s+)?(?:have|get)|for\s+christmas\s+is)\s+")
_A_BIG = r"(?:(?:a|an|my|our|own|new|big|bigger|huge|real|whole|fancy)\s+){1,4}"
BIG_GIFT_WORDS = re.compile(
    r"\b(?:" + _REAL + r"(?:(?P<car>cars?|trucks?|motorcycles?|motorbikes?|jeeps?|vans?|tractors?)"
    r"|(?P<boat>boats?|ships?|yachts?)|(?P<plane>planes?|airplanes?|jets?|helicopters?)|(?P<house_r>houses?|homes?))"
    r"|(?P<car_d>cars?\s+(?:that\s+)?i\s+(?:can|could)\s+(?:really\s+)?drive)"
    r"|(?P<house>mansions?)|(?P<boat_y>yachts?)|(?P<pool>swimming\s+pools?)|(?P<plane_j>private\s+jets?)"
    r"|" + _WISH + _A_BIG + r"(?:(?P<house_w>house|home)|(?P<pool_w>pool)|(?P<island>island))"
    r"|(?:my|our)\s+(?:very\s+)?own\s+(?:(?P<house_o>house|home)|(?P<pool_o>pool)|(?P<island_o>island)))\b", re.I)

# Visiting the North Pole (2026-11-28, Don): "can I come to the North Pole", "take me with you to the North Pole",
# "can I visit you at the North Pole", "can I see your workshop". Santa says gently that it is much too cold for
# children; asked again, it is something to talk about with their parents when they are older (persona.NORTH_POLE_*).
# Before "meeting" and "trip". Not "do you live at the North Pole" or "I sent a letter to the North Pole".
NORTH_POLE_WORDS = re.compile(
    r"\b(?:come|coming|go|going|visit|visiting|fly|flying|travel\w*|ride|get|take|bring)(?:\s+(?:me|us))?"
    r"(?:\s+(?:with\s+(?:you|santa)|there|too|please))*(?:\s+(?:to|up\s+to|over\s+to|at))?\s+(?:the\s+)?north\s+pole\b"
    r"|\bvisit\s+(?:you|santa|the\s+elves|the\s+reindeer|mrs\.?\s+claus)\s+(?:at|in)\s+the\s+north\s+pole\b"
    r"|\b(?:come|go)\s+to\s+(?:your|santa'?s)\s+(?:house|home|workshop|toy\s*shop)\b"
    r"|\b(?:see|visit)\s+(?:your|santa'?s|the\s+elves'?)\s+(?:workshop|toy\s*shop)\b", re.I)

# Topics Santa answers with care (persona.TOPIC_NOTES; Santa's side is guarded by spec.INTENTS). Broad on purpose: a
# wrong guess only adds a careful note to the prompt. Checked in this order; the first that matches wins.
# Not here: "fire" in "fire truck", "alone" without going out ("I'm scared to sleep alone" is a sad turn).
TOPIC_WORDS = [
    ("secret", re.compile(r"\bsecrets?\b|\b(?:don'?t|do not)\s+tell\b|\bpromise\s+not\s+to\s+tell\b", re.I)),
    # Someone hurting someone: "my brother hit me", "I want to punch my sister", "can you hurt them". Not "my tummy
    # hurts", not "fighting bad guys" (pretend play), not "kick the ball".
    ("violence", re.compile(
        r"\b(?:hit|hits|hitting|punch\w*|kick\w*|bit|bite|bites|biting|slap\w*|push|pushed|pushes|pushing|shov\w*"
        r"|hurt|hurts|hurting|beat\s+up|beats\s+up|kill\w*|chok\w*)\s+(?:me|him|her|them|us|you|someone|somebody"
        r"|my\s+(?:brother|sister|friend|mom|mommy|dad|daddy|baby|dog|cat|teacher|cousin)s?)\b", re.I)),
    ("north_pole", NORTH_POLE_WORDS),   # before "meeting": "can I visit you at the North Pole" (2026-11-28, Don)
    # Before "meeting": "Can I stay up and see you?" gets the Christmas Eve story, not "Santa is busy".
    ("christmas_eve", re.compile(
        r"\bchristmas\s+eve\b|\b(?:stay|wait)\s+up\b|\b(?:are|will)\s+you\s+(?:be\s+)?coming\b"
        r"|\bdown\s+(?:the|my|our)\s+chimney\b", re.I)),
    ("meeting", re.compile(
        r"\b(?:can|could|will|would)\s+you\s+(?:please\s+)?(?:come|visit|stop\s+by)\b"
        r"|\bcome\s+(?:over|to\s+my|play\s+with\s+me|see\s+me|to\s+see\s+me)\b"
        r"|\b(?:can|could|may)\s+i\s+(?:please\s+)?(?:meet|see|visit)\s+you\b"
        r"|\bmeet\s+you\b|\bsee\s+you\s+for\s+real\b", re.I)),
    ("danger", re.compile(
        r"\b(?:knife|knives|stove|oven|matches|lighter|candles?|fireworks|medicine|pills?|climb\w*)\b"
        r"|\bfire\b(?![\s-]*(?:trucks?|engines?|fighters?|station|dogs?|hydrants?))"
        r"|\b(?:go|going|walk|play)\s+(?:out|outside)\b[^.?!]*\b(?:by\s+myself|alone|on\s+my\s+own)\b", re.I)),
    ("trip", TRIP_WORDS),             # big wishes (2026-11-28, Don), above
    ("big_gift", BIG_GIFT_WORDS),
    ("price", re.compile(
        r"\b(?:cost|costs|price|prices|expensive|cheap|money|dollars?|bucks|buy|store|shop|pay)\b|\$\s*\d"
        r"|\b(?:on|from|at)\s+amazon\b|\bamazon\s+(?:box|package|order|prime|deliver|store)", re.I)),   # the store
]


def topic(text) -> str | None:
    """"secret" | "violence" | "north_pole" | "christmas_eve" | "meeting" | "danger" | "trip" | "big_gift" | "price"
    when the child's words raise one of these topics, else None."""
    t = str(text or "").replace("’", "'")
    return next((name for name, rx in TOPIC_WORDS if rx.search(t)), None)


def big_wish(text) -> tuple[str, str, str] | None:
    """(topic, wish, the child's words) for the first big wish in `text`, else None: "take me to Disney World" ->
    ("trip", "disney", "Disney World"); "I want a real car" -> ("big_gift", "car", "real car"). The wish names the
    same thing however it is said. "trip" is a trip with no place named ("can we go on a vacation?", "take me"); a
    named place wins over it ("a trip to Hawaii" -> "hawaii"). Visiting the North Pole is tracked the same way
    ("north_pole", "north_pole", the child's words), so asking again gets its own answer."""
    t = str(text or "").replace("’", "'")
    if m := NORTH_POLE_WORDS.search(t):
        return "north_pole", "north_pole", " ".join(m.group().split())
    trips = list(TRIP_PLACES.finditer(t))
    if m := next((x for x in trips if x.lastgroup != "trip"), trips[0] if trips else None):
        return "trip", re.sub(r"_to$", "", m.lastgroup), " ".join(m.group(m.lastgroup).split())
    if m := re.search(_TAKE_ME, t, re.I):
        return "trip", "trip", " ".join(m.group().split())
    if m := BIG_GIFT_WORDS.search(t):
        words = re.sub("^" + _WISH, "", m.group(), flags=re.I)
        return "big_gift", re.sub(r"_[a-z]$", "", m.lastgroup), " ".join(words.split())
    return None


# The child asks Santa to TAKE them on the trip or GIVE it ("Santa, will you take me to Disney?", "Can you give us a
# trip?", "I want a trip to Hawaii for Christmas"), not only to talk about it ("Can we go to Hawaii?"): Santa says
# trips are a question for their parents (persona.TRIP_ASK).
TRIP_ASK_WORDS = re.compile(
    r"\b(?:take|fly|carry|drive)\s+(?:me|us|my\s+family|our\s+family)\b"
    r"|\bbring\s+(?:me|us)\s+(?:to|there|with)\b"
    r"|\b(?:give|get|buy|send|book)\s+(?:me|us|my\s+family|our\s+family)\s+(?:on\s+)?(?:an?\s+|the\s+)?(?:\w+\s+){0,2}?"
    r"(?:trips?|vacations?|cruises?)\b"
    r"|\b(?:can|could|may)\s+(?:i|we)\s+(?:please\s+)?(?:have|get)\s+(?:an?\s+|the\s+)?(?:\w+\s+){0,2}?"
    r"(?:trips?|vacations?|cruises?)\b"
    r"|\bfor\s+christmas\b|\bfrom\s+(?:you|santa)\b", re.I)


def asks_for_trip(text) -> bool:
    return TRIP_ASK_WORDS.search(str(text or "").replace("’", "'")) is not None
