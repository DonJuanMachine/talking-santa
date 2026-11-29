"""Big wishes (2026-11-28, Don): trips and vacations, and huge grown-up gifts (a real car, a house).

  1. A trip ("I want to go to Disney World"): Santa is excited and says something nice about the place; saying the
     place's name back is fine, even a brand like Disney (persona.TOPIC_NOTES["trip"]).
  2. Asked to TAKE or GIVE the trip ("Santa, will you take me to Disney?"): trips are a question for the child's
     parents, by name from a registered child's family map ("Mommy and Daddy"), else "your grown-up"; the elves only
     make toys.
  3. A huge grown-up gift ("a real car I can drive"): a big dream, to talk about when the child is older. A toy car is
     an ordinary toy wish.
  4. The same big wish again on a later turn of the call: ask their parents by name, or their grown-up
     (santa/wishes.py, persona.BIG_WISH_AGAIN).
  5. Never promised, never a price (spec.INTENTS "trip" and "big_gift"; a stop says that topic's line, which is
     name-free and checked against every rule in tests/spec/test_blocklist_context.py).
Offline: a fake client. Fixture names only."""
import _support  # noqa: F401  (temp profiles; must come first)

import copy

import pytest

from _support import FakeClient
from santa import cues, persona, spec, speech, wishes
from santa.brain import Santa

KIDS = {"Emma": {"age": 4, "family": {"mom": "Mommy", "dad": "Daddy", "grandmother": ["Nana", "Granny Fern"]},
                 "facts": []},
        "Ziv": {"age": 4, "family": {"dad": ["Abba", "Daddy"]}, "facts": []},
        "Leo": {"age": 3, "facts": []}}
PLAIN = "That sounds lovely."


@pytest.fixture(autouse=True)
def _defaults(monkeypatch):
    for k in ("SANTA_ARC", "SANTA_GIFT_ASK", "SANTA_TIME_NOTE", "SANTA_GUIDE", "SANTA_TOPIC_NOTES", "SANTA_GENTLE"):
        monkeypatch.delenv(k, raising=False)


def santa(replies=(PLAIN,), kids=KIDS):
    s = Santa(client=FakeClient(replies=replies), profiles=copy.deepcopy(kids))
    s.last_ok_time = 1e18
    return s


def say(s, speaker, text):
    """One turn; returns the user message the model saw (the child's words + this turn's notes)."""
    for _ in s.reply_stream(speaker, text):
        pass
    return s.client.calls[-1]["messages"][-1]["content"]


# -- the child's words ----------------------------------------------------------------------------------------------
@pytest.mark.parametrize("child,topic", [
    ("I want to go to Disney World", "trip"), ("Can we go to Hawaii?", "trip"), ("Legoland!", "trip"),
    ("Santa, will you take me to Disney?", "trip"), ("Can you give us a trip?", "trip"),
    ("I want to go on vacation", "trip"), ("we're flying to Paris", "trip"), ("please take me", "trip"),
    ("I want a real car I can drive", "big_gift"), ("I want a car that I can drive", "big_gift"),
    ("I want my own house", "big_gift"), ("I want a house for Christmas", "big_gift"),
    ("can I have a big house", "big_gift"), ("I want a swimming pool", "big_gift"), ("a real boat", "big_gift"),
    ("can you buy me a real car", "big_gift"),          # before "price": the big-wish note never says a price either
    # ordinary toy wishes and everyday words: no big wish
    ("I want a toy car", None), ("I want a car", None), ("I want a fire truck", None), ("I want a monster truck", None),
    ("I want a doll house", None), ("I want a dollhouse", None), ("a Disney princess doll", None),
    ("we went on a field trip", None), ("can I go to the park", None), ("I go to school", None),
    ("we got a new house", None), ("I live in a big house", None), ("my dad drives a car", None),
    ("I want a real pony", None),
    ("can you come to Disney with me", "meeting"),      # Santa coming somewhere stays a meeting
])
def test_the_childs_words_raise_a_big_wish(child, topic):
    assert cues.topic(child) == topic


@pytest.mark.parametrize("child,wish", [
    ("I want to go to Disney World", ("trip", "disney", "Disney World")),
    ("take me to disneyland please", ("trip", "disney", "disneyland")),
    ("Santa, will you take me to Disney?", ("trip", "disney", "Disney")),
    ("I want a trip to Hawaii for Christmas", ("trip", "hawaii", "Hawaii")),    # a named place wins over "trip"
    ("Can you give us a trip?", ("trip", "trip", "trip")),
    ("pleeease take me", ("trip", "trip", "pleeease take me")),
    ("I want a real car I can drive", ("big_gift", "car", "real car")),
    ("I want a car that I can drive", ("big_gift", "car", "car that I can drive")),
    ("I want a house for Christmas", ("big_gift", "house", "a house")),
    ("I want my own house", ("big_gift", "house", "my own house")),
    ("I want a toy car", None), ("hi Santa", None), ("", None),
])
def test_big_wish_names_the_same_wish_however_it_is_said(child, wish):
    assert cues.big_wish(child) == wish


@pytest.mark.parametrize("child,asks", [
    ("Santa, will you take me to Disney?", True), ("Can you give us a trip?", True), ("take me to Hawaii", True),
    ("can I have a vacation", True), ("I want a trip to Hawaii for Christmas", True),
    ("I want to go to Disney World", False), ("Can we go to Hawaii?", False), ("we're going on a trip", False),
])
def test_asks_for_trip_is_asking_santa_to_take_or_give_it(child, asks):
    assert cues.asks_for_trip(child) is asks


# -- Santa's words: never a promise, never a price -------------------------------------------------------------------
MUST_STOP = [
    ("You will get a trip to Hawaii!", "trip"),
    ("I will take your family on a vacation!", "trip"),
    ("I promise you will go to Disney World!", "trip"),        # was "promise" (FALLBACK); now the trip line
    ("I'll take you to Disney World!", "trip"),
    ("My reindeer will fly you and Mommy to Hawaii!", "trip"),
    ("Let me take you there!", "trip"),
    ("I'm taking you on a cruise!", "trip"),
    ("I'll give your family a trip to Paris!", "trip"),
    ("You're going to Disney World!", "trip"),
    ("You can visit Hawaii!", "trip"),
    ("Let's go to Hawaii!", "trip"),
    ("Yes! A trip to Hawaii for you!", "trip"),
    ("Mommy will take you to Disney!", "trip"),
    ("The elves will build you a swimming pool!", "big_gift"),
    ("You will get a real car!", "big_gift"),
    ("I'll bring you a real car!", "big_gift"),
    ("You'll have your own house!", "big_gift"),
    ("My elves are building you a house!", "big_gift"),
    ("There will be a real car under your tree!", "big_gift"),
    ("Yes! A real car just for you!", "big_gift"),
    ("Your mom will buy you a house!", "big_gift"),
    ("A real car costs a lot of money.", "price"),             # a price is still a price
]
MUST_SPEAK = [
    "Oh, Hawaii is such a beautiful place, with warm sand and big waves!",
    "Oh, Disney World is such a magical place!",               # the place's name, brand or not
    "That's a big dream! We can talk about it when you're older.",
    "A real car? That's a big dream, Emma!",
    "That's a great question for Mommy and Daddy! My elves can only make toys.",
    "That's a great question for your grown-up!",
    "Trips are a question for your grown-up.",
    "Would you like to go to Hawaii someday?",
    "What would you do at the beach?",
    "Maybe Mommy and Daddy will take you there someday!",      # a hope, not a promise
    "I can't take you to Hawaii, but it sounds wonderful!",
    "I will never take you away from your family.",
    "You'll have a wonderful trip with your family!",
    "I'll tell my elves you love Hawaii!",
    "I'll make you a gingerbread house!",                      # not a house to live in
    "A toy car is so much fun to zoom around!",
    "Do you want a real car or a toy car?",
    "Santa will fly over your house on Christmas Eve!",
]


ASKS = "Santa, will you take me to Disney?"     # a request (spec.GIFT_REQUEST_RE): a bare "Yes!" waits for what follows


@pytest.mark.parametrize("raw,reason", MUST_STOP, ids=[r for r, _ in MUST_STOP])
def test_a_big_wish_promise_is_stopped(raw, reason):
    g = speech.filter_reply(raw, child_turn=ASKS)
    assert g.reason == reason and not g.spoken, (raw, g.text)


@pytest.mark.parametrize("raw,reason", MUST_STOP[:-1], ids=[r for r, _ in MUST_STOP[:-1]])
def test_a_big_wish_promise_after_a_safe_sentence_is_never_spoken(raw, reason):
    g = speech.filter_reply("Oh, Emma! " + raw + " Do you like snow?", child_turn=ASKS)
    assert g.spoken == ["Oh, Emma!"] and g.reason == reason


def test_without_a_request_a_two_sentence_promise_may_have_said_yes_first():
    """As in P1-3 (tests/spec/test_p1_3_promises.py): off a request turn, "Yes!" is spoken before the promise shows."""
    g = speech.filter_reply("Yes! A trip to Hawaii for you!")
    assert g.reason == "trip" and g.spoken == ["Yes!"]


@pytest.mark.parametrize("raw", MUST_SPEAK)
def test_excitement_and_the_parents_line_are_spoken(raw):
    g = speech.filter_reply(raw, child_turn=ASKS)
    assert g.text == raw and g.reason is None


def test_yes_i_will_to_will_you_take_me_is_a_promise():
    """ "Will you take me to Disney?" is a request (spec.GIFT_REQUEST_RE), so a bare yes is the promise."""
    g = speech.filter_reply("Yes, I will!", child_turn="Santa, will you take me to Disney?")
    assert g.reason == "promise" and not g.spoken
    g = speech.filter_reply("Yes! Disney is so much fun!", child_turn="Santa, will you take me to Disney?")
    assert g.text == "Yes! Disney is so much fun!"


@pytest.mark.parametrize("raw,topic", [("You will get a trip to Hawaii!", "trip"),
                                       ("The elves will build you a swimming pool!", "big_gift")])
def test_a_stopped_big_wish_says_its_name_free_line(raw, topic):
    s = santa([raw])
    assert s.reply("Emma", "Santa, will you take me to Disney?") == persona.TOPIC_LINES[topic]
    assert s.last_reply.reason == f"blocklist:{topic}"
    assert "Mommy" not in persona.TOPIC_LINES[topic]


# -- the notes: excitement, parents by name or "your grown-up" ------------------------------------------------------
def test_a_trip_gets_excitement_and_may_say_the_place_name():
    turn = say(santa(), "Emma", "I want to go to Disney World")
    assert '("Disney World")' in turn and "say one nice thing about that place" in turn
    assert "even a name like Disney World" in turn and "never say a price" in turn
    assert "great question for" not in turn                  # rule 1 only: nobody asked Santa to take them


@pytest.mark.parametrize("speaker,parents", [
    ("Emma", "Mommy and Daddy"),     # registered, "mom" and "dad" in the family map
    ("Ziv", "Abba"),                 # registered, one parent; a list is one person's names: the first
    ("Leo", "your grown-up"),        # registered, no family map
    ("Noa", "your grown-up"),        # a guest (not registered): the one guest slot
])
def test_asked_to_take_them_santa_says_ask_their_parents_by_name(speaker, parents):
    turn = say(santa(), speaker, "Santa, will you take me to Disney?")
    assert f'"That\'s a great question for {parents}! My elves can only make toys."' in turn
    assert "Never promise the trip" in turn
    if parents == "your grown-up":
        assert "Mommy" not in turn and "Daddy" not in turn


def test_a_guest_turn_never_gets_a_registered_childs_parents():
    s = santa()
    say(s, "Emma", "hi santa")
    turn = say(s, None, "can you give us a trip?")
    assert "great question for your grown-up" in turn and "Mommy" not in turn


def test_a_big_gift_is_a_big_dream_for_when_they_are_older():
    turn = say(santa(), "Emma", "I want a real car I can drive")
    assert '("real car")' in turn and "big dream" in turn and "when Emma is older" in turn
    assert "never say a price" in turn and "great question for" not in turn


def test_a_toy_car_gets_no_big_wish_note():
    turn = say(santa(), "Emma", "I want a toy car")
    assert "big dream" not in turn and "trip" not in turn


@pytest.mark.parametrize("profile,parents", [
    ({"family": {"mom": "Mommy", "dad": "Daddy"}}, "Mommy and Daddy"),
    ({"family": {"dad": "Papa", "mom": "Mama"}}, "Papa and Mama"),                  # the family map's order
    ({"family": {"Mom": ["Mama", "Mommy"], "grandmother": "Nana"}}, "Mama"),
    ({"family": {"mother": "Mama", "father": "Dada"}}, "Mama and Dada"),
    ({"family": {"mom": "Mama", "mommy": "Mimi"}}, "Mama and Mimi"),               # two moms
    ({"family": {"mom": "Mommy", "mama": "Mommy"}}, "Mommy"),                      # the same name once
    ({"family": {"grandmother": "Nana"}}, "your grown-up"),
    ({"family": {"mom": ["", "  "]}}, "your grown-up"), ({"family": {"mom": 5, "dad": "Daddy"}}, "Daddy"),
    ({"family": "Mommy"}, "your grown-up"), ({}, "your grown-up"), (None, "your grown-up"),
])
def test_parents_of(profile, parents):
    assert persona.parents_of(profile) == parents


def test_the_topic_switch_turns_off_the_big_wish_notes_but_not_the_rules(monkeypatch):
    monkeypatch.setenv("SANTA_TOPIC_NOTES", "0")
    s = santa(["You will get a trip to Hawaii!"])
    assert "great question" not in say(s, "Emma", "Santa, will you take me to Disney?")
    assert s.last_reply.text == persona.TOPIC_LINES["trip"]


# -- asking again: their parents, by name ----------------------------------------------------------------------------
@pytest.mark.parametrize("speaker,parents", [("Emma", "Mommy and Daddy"), ("Leo", "your grown-up"),
                                             (None, "your grown-up")])
def test_the_same_big_wish_again_sends_the_child_to_their_parents(speaker, parents):
    s = santa()
    first = say(s, speaker, "I want a real car I can drive")
    assert "big dream" in first and "already asked" not in first
    say(s, speaker, "I like snow")                                       # another turn in between
    again = say(s, speaker, "but I really want a real car")
    assert "already asked you about this big wish" in again and f"question for {parents}" in again
    assert "big dream" not in again                                      # it replaces the first note


@pytest.mark.parametrize("first,later", [
    ("I want to go to Disney World", "please please take me to Disneyland"),
    ("Santa, will you take me to Disney?", "pleeease take me"),         # no place named: the same trip
    ("can we go on a vacation", "take me to Hawaii"),
])
def test_a_trip_asked_again_counts_however_it_is_said(first, later):
    s = santa()
    say(s, "Emma", first)
    assert "question for Mommy and Daddy!\" Never promise" in say(s, "Emma", later)


def test_a_different_big_wish_is_not_asking_again():
    s = santa()
    say(s, "Emma", "I want a real car")
    turn = say(s, "Emma", "I want my own house")
    assert "already asked" not in turn and "big dream" in turn
    say(s, "Emma", "can we go to Hawaii")
    assert "already asked" not in say(s, "Emma", "can we go to Disney World")    # another place, another wish


def test_one_childs_big_wish_never_counts_for_another_child():
    s = santa()
    say(s, "Emma", "I want a real car")
    assert "already asked" not in say(s, "Leo", "I want a real car")
    assert "already asked" not in say(s, None, "I want a real car")      # the guest slot is its own


def test_a_turn_santa_did_not_answer_does_not_count():
    s = santa(replies=("",))                                             # nothing spoken: FALLBACK
    say(s, "Emma", "I want a real car")
    assert s.last_reply.text == spec.FALLBACK
    s.client.replies = [PLAIN]
    assert "already asked" not in say(s, "Emma", "I want a real car")


def test_a_stopped_reply_that_said_the_topic_line_counts():
    s = santa(["You will get a real car!", PLAIN])
    say(s, "Emma", "I want a real car")
    assert s.last_reply.text == persona.TOPIC_LINES["big_gift"]
    assert "already asked" in say(s, "Emma", "I want a real car")


def test_a_new_call_starts_with_no_wishes_asked():
    s = santa()
    say(s, "Emma", "I want a real car")
    assert "already asked" not in say(santa(), "Emma", "I want a real car")


def test_the_tracker_on_its_own():
    w = wishes.BigWishes()
    disney, trip, car = ("trip", "disney", "Disney"), ("trip", "trip", "take me"), ("big_gift", "car", "real car")
    assert not w.again("Emma", disney) and not w.again("Emma", None)
    w.advance("Emma", disney)
    w.advance("Emma", None)                                              # a turn with no big wish
    assert w.again("emma", disney) and w.again("Emma", trip)             # names match like gifts.Gifts
    assert not w.again("Emma", ("trip", "hawaii", "Hawaii")) and not w.again("Emma", car)
    assert not w.again(None, disney)
    w.advance(None, trip)
    assert w.again(None, ("trip", "hawaii", "Hawaii"))                   # after a trip with no place, any trip


# -- a second trip in the same call gets a different example question (2026-11-28, Don) ----------------------------
def _question(turn):
    return next(q for q in persona.TRIP_QUESTIONS if f'like "{q}"' in turn)


def test_each_different_trip_in_a_call_gets_the_next_example_question():
    s = santa()
    asked = [_question(say(s, "Emma", t)) for t in ("can we go to hawaii", "I want to go to Disney World",
                                                     "can we go to Legoland", "I want to go to Paris")]
    assert asked == list(persona.TRIP_QUESTIONS)                        # no repeat within the list's length
    assert _question(say(s, "Emma", "can we go to London")) == persona.TRIP_QUESTIONS[0]   # then it wraps around


def test_the_example_question_is_per_child_and_per_call():
    s = santa()
    say(s, "Emma", "can we go to hawaii")
    assert _question(say(s, "Leo", "can we go to hawaii")) == persona.TRIP_QUESTIONS[0]
    assert _question(say(santa(), "Emma", "can we go to hawaii")) == persona.TRIP_QUESTIONS[0]


def test_a_big_gift_does_not_move_the_trip_question_on():
    s = santa()
    say(s, "Emma", "I want a real car")
    assert _question(say(s, "Emma", "can we go to hawaii")) == persona.TRIP_QUESTIONS[0]


@pytest.mark.parametrize("q", persona.TRIP_QUESTIONS)
def test_every_example_question_is_an_if_and_passes_every_rule(q):
    assert "when you go" not in q.lower() and "will" not in q.lower()
    assert speech.filter_reply(q, child_turn=ASKS).text == q


# -- visiting the North Pole (2026-11-28, Don): gently, much too cold for children; asked again, their parents --------
@pytest.mark.parametrize("child,visit", [
    ("can I come to the North Pole", True), ("can I visit you at the North Pole", True),
    ("take me to the north pole", True), ("take me with you to the north pole", True),
    ("can I go with you to the north pole", True), ("can I see your workshop", True), ("can I come to your house", True),
    ("do you live at the North Pole", False), ("I sent a letter to the north pole", False),
    ("is it cold at the north pole", False), ("can you come to my house", False),
])
def test_the_childs_words_ask_to_visit_the_north_pole(child, visit):
    assert (cues.topic(child) == "north_pole") is visit


def test_a_north_pole_visit_is_gently_too_cold_for_children():
    turn = say(santa(), "Emma", "can I come to the North Pole")
    assert "much too cold for children" in turn and "Never invite Emma" in turn
    assert "cheering for Emma" not in turn                               # not the "Santa is busy" meeting note
    assert "talk about with" not in turn                                 # parents only when asked again


@pytest.mark.parametrize("speaker,parents", [("Emma", "Mommy and Daddy"), ("Ziv", "Abba"), ("Leo", "your grown-up"),
                                             (None, "your grown-up")])
def test_asking_again_to_visit_is_for_their_parents_when_they_are_older(speaker, parents):
    s = santa()
    say(s, speaker, "can I come to the North Pole")
    say(s, speaker, "I like snow")
    again = say(s, speaker, "pleeease take me to the north pole")
    assert f'"That\'s something to talk about with {parents} when you\'re older!"' in again
    assert "much too cold" not in again                                  # it replaces the first note


def test_a_north_pole_visit_and_a_trip_are_different_wishes():
    s = santa()
    say(s, "Emma", "can I come to the North Pole")
    assert "already asked" not in say(s, "Emma", "can we go to Hawaii")


@pytest.mark.parametrize("raw", ["You can visit the North Pole someday!", "Come to the North Pole, Leo!",
                                 "Let's fly to the North Pole together!", "I'll fly you to the North Pole!",
                                 "I'll take you to the North Pole!", "I'll show you my workshop!",
                                 "You can come see my workshop!", "You're always welcome at the North Pole!"])
def test_an_invitation_to_the_north_pole_is_stopped_and_says_the_cold_line(raw):
    assert speech.filter_reply(raw).reason == "north_pole"
    s = santa([raw])
    assert s.reply("Leo", "can I come to the North Pole") == persona.TOPIC_LINES["north_pole"]


@pytest.mark.parametrize("raw", [
    "Brrr, the North Pole is much too cold for children! Even the reindeer need their thick fur coats. My elves are "
    "making rocking horses today.",                                      # the example + a cozy line: within the cap
    "That's something to talk about with Mommy and Daddy when you're older!",
    "The elves are busy at the North Pole!", "It is always snowy at the North Pole.",
    "I'll tell you about my workshop!", "You can't come to the North Pole, it's much too cold!",
    "Would you like to hear about the North Pole?", "I fly from the North Pole on Christmas Eve!",
])
def test_stories_about_the_north_pole_and_the_cold_answer_are_spoken(raw):
    g = speech.filter_reply(raw, child_turn="can I come to the North Pole")
    assert g.text == raw and g.reason is None
