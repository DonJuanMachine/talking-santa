"""Listen while thinking (session.py, settings.listen_while_thinking): until Santa makes his first sound in a turn, a
child who goes on talking is still heard. The reply being prepared is dropped (the brain keeps nothing of it) and the
turn is answered with everything the child said. Once Santa has made a sound, the mic is closed as before."""
import _support  # noqa: F401  (temp profiles; must come first)

import asyncio
import threading

from _support import FakeClient
from santa.web.brain_adapter import Fate
from test_stage_h import (PROFILES, FakeSTT, FakeTTS, SlowStreamClient, fast_settings, make, pcm, say, start_call,
                          until, wait_state)
from santa.web.session import State


def user_turns(brain):
    return [m["content"] for m in brain.santa.history if m["role"] == "user"]


def santa_turns(brain):
    return [m["content"] for m in brain.santa.history if m["role"] == "assistant"][1:]   # [0] is the greeting


async def go_on_talking(sess, seconds=0.6, silence=2.0):
    """The child talks again while Santa is thinking (frames pushed at once, like say())."""
    await sess.audio_in(pcm(seconds, True) + pcm(silence, False))


# ================================================================================================ the session
def test_child_goes_on_talking_during_speech_recognition_and_santa_answers_the_whole_sentence():
    async def go():
        stt = FakeSTT(texts=("I want a", "I want a red bike"), delay=0.3)
        client = FakeClient(replies=["A red bike sounds wonderful!"])
        sess, b, brain, stt, tts = make(client=client, stt=stt)
        await start_call(sess)
        await say(sess, 1.0)              # a short turn: it ends after 1.8 s of silence
        assert sess.state == State.THINKING and sess.resume_ok
        await until(lambda: len(stt.calls) == 1)              # the first part is being transcribed
        await go_on_talking(sess)
        await until(lambda: sess.counters["turns"] == 1)
        assert sess.counters["resumed_turns"] == 1
        assert len(stt.calls) == 2
        assert stt.calls[1][0] > stt.calls[0][0]              # the second transcription heard both parts
        assert len(client.santa_calls) == 1                   # the dropped turn never reached the model
        assert len(user_turns(brain)) == 1 and "red bike" in user_turns(brain)[0]
        assert "A red bike sounds wonderful!" in tts.lines
        assert sess.metrics[-1]["resumed"] == 1
        assert State.LISTENING.value in b.states()[b.states().index("THINKING"):]   # the page saw it listen again
    asyncio.run(go())


def test_child_goes_on_talking_while_the_model_streams_and_the_dropped_reply_leaves_no_trace():
    async def go():
        text = "Oh my goodness what a wonderful and very long first sentence about snow and reindeer and elves!"
        client = SlowStreamClient(text, gap=0.05)
        stt = FakeSTT(texts=("I like", "I like snow"))
        sess, b, brain, stt, tts = make(client=client, stt=stt)
        await start_call(sess)
        await say(sess, 1.0)
        await until(lambda: client.chunks_sent >= 2)          # the model is answering the first part
        assert sess.state == State.THINKING and len(tts.lines) == 1   # ...and Santa has said nothing since the greeting
        await go_on_talking(sess)
        assert client.closed.wait(1.0), "the dropped reply's model stream was not closed"
        await until(lambda: sess.counters["turns"] == 1, timeout=5.0)
        assert sess.counters["resumed_turns"] == 1
        assert len(client.santa_calls) == 2
        assert user_turns(brain) == [u for u in user_turns(brain) if "I like snow" in u] and len(user_turns(brain)) == 1
        assert len(santa_turns(brain)) == 1                   # the dropped reply is not in the history
    asyncio.run(go())


def test_a_short_noise_while_santa_thinks_does_not_drop_the_reply():
    async def go():
        stt = FakeSTT(texts=("hi santa",), delay=0.3)
        sess, b, brain, stt, tts = make(stt=stt)
        await start_call(sess)
        await say(sess, 1.0)
        await go_on_talking(sess, seconds=0.15, silence=0.5)  # a cough: under min_speech_ms (250 ms)
        await until(lambda: sess.counters["turns"] == 1)
        assert sess.counters["resumed_turns"] == 0 and len(stt.calls) == 1
    asyncio.run(go())


def test_once_santa_makes_a_sound_the_mic_is_closed_as_before():
    async def go():
        sess, b, brain, stt, tts = make(client=FakeClient(replies=["Ho ho ho! I love snow!"]), play_s=1.0)
        await start_call(sess)
        await say(sess, 1.0)
        await wait_state(sess, State.SPEAKING)
        assert not sess.resume_ok
        gated = sess.counters["frames_dropped_gated"]
        await go_on_talking(sess)
        assert sess.counters["frames_dropped_gated"] > gated
        assert sess.counters["resumed_turns"] == 0
        await until(lambda: sess.counters["turns"] == 1)
    asyncio.run(go())


def test_listen_while_thinking_can_be_switched_off():
    async def go():
        stt = FakeSTT(texts=("I want a", "I want a red bike"), delay=0.3)
        sess, b, brain, stt, tts = make(settings=fast_settings(listen_while_thinking=False), stt=stt)
        await start_call(sess)
        await say(sess, 1.0)
        assert not sess.resume_ok
        await go_on_talking(sess)
        await until(lambda: sess.counters["turns"] == 1)
        assert sess.counters["resumed_turns"] == 0 and len(stt.calls) == 1
    asyncio.run(go())


def test_at_most_resume_max_parts_are_joined_in_one_turn():
    async def go():
        stt = FakeSTT(texts=("one", "one two", "one two three"), delay=0.3)
        sess, b, brain, stt, tts = make(settings=fast_settings(resume_max=1), stt=stt)
        await start_call(sess)
        await say(sess, 1.0)
        await until(lambda: len(stt.calls) == 1)
        await go_on_talking(sess)                             # joined: resumed == 1, the limit
        await until(lambda: len(stt.calls) == 2)
        assert sess.state == State.THINKING and not sess.resume_ok
        await go_on_talking(sess)                             # not heard: the window did not open again
        await until(lambda: sess.counters["turns"] == 1)
        assert sess.counters["resumed_turns"] == 1 and len(stt.calls) == 2
    asyncio.run(go())


# ================================================================================================ the brain
def test_fate_is_decided_once_by_whoever_asks_first():
    f = Fate()
    assert f.keep() and not f.drop() and f.keep() and not f.dropped
    f = Fate()
    assert f.drop() and not f.keep() and f.drop() and f.dropped


def _brain():
    from santa.web.brain_adapter import SantaBrain
    import copy
    b = SantaBrain(client=FakeClient(replies=["Snow is fun! Do you like sledding?"]), profiles=copy.deepcopy(PROFILES))
    b.new_call()
    return b


def test_a_reply_dropped_mid_stream_leaves_history_and_trackers_untouched():
    b = _brain()
    before = list(b.santa.history), list(b.santa.log)
    fate = Fate()
    info = b.reply(None, "I like snow", lambda s: fate.drop(), threading.Event(), fate)
    assert info.discarded
    assert (b.santa.history, b.santa.log) == before
    info = b.reply(None, "I like snow and sledding", lambda s: None, threading.Event(), Fate())
    assert not info.discarded and len(user_turns(b)) == 1 and "sledding" in user_turns(b)[0]


def test_a_reply_the_brain_already_kept_cannot_be_dropped():
    b = _brain()
    fate = Fate()
    info = b.reply(None, "I like snow", lambda s: None, threading.Event(), fate)
    assert not info.discarded and not fate.drop()
    assert len(user_turns(b)) == 1


def test_a_dropped_song_turn_does_not_use_up_the_song():
    b = _brain()
    if not b.santa.songs_on:
        return
    fate = Fate()
    b.reply(None, "Santa can you sing jingle bells", lambda s: fate.drop(), threading.Event(), fate)
    assert b.santa._sung == [] and not user_turns(b)
