"""From a recording to a mouth. The recordings are made here from tones, so that every time is known."""
import json
import os
import shutil

import pytest
from conftest import RUNTIME, SKILL, inside, needs_blender, needs_ffmpeg, run

pytestmark = needs_blender
START = f"import sys; sys.path.insert(0, {RUNTIME!r}); import json, numpy as np, mouth, hear\n"
SPEAK = START + '''
def speak(parts, noise=.0006, loud=.3):
    """a hum for every (start, end), silence between them"""
    n = int((parts[-1][1] + .6) * hear.RATE)
    x = np.random.default_rng(1).standard_normal(n) * noise
    for a, b in parts:
        i, j = int(a * hear.RATE), int(b * hear.RATE)
        t = np.arange(j - i) / hear.RATE
        w = np.minimum(1, np.minimum(t, t[-1] - t) / .02)
        x[i:j] += loud * w * (np.sin(2 * np.pi * 180 * t) + .5 * np.sin(2 * np.pi * 620 * t)) * (.75 + .25 * np.cos(2 * np.pi * 5 * t))
    return x
'''


@pytest.mark.parametrize("word,units", [("반가워요!", ["반", "가", "워", "요"]), ("wonderful", ["won", "der", "ful"]), ("wave", ["wave"]), ("Thank", ["Thank"]), ("again", ["a", "gain"]), ("soon!", ["soon"]), ("AI", ["AI"]), ("...", [])])
def test_units(word, units):
    assert json.loads(inside(START + f"print(json.dumps(mouth.units({word!r}), ensure_ascii=False))").strip().splitlines()[-1]) == units


def test_lips_close_for_m_b_p():
    out = json.loads(inside(START + 'print(json.dumps([mouth.shape(u)[::2] for u in ("마", "봄", "가", "my", "top", "see")]))').strip().splitlines()[-1])
    assert out == [[True, False], [True, True], [False, False], [True, False], [False, True], [False, False]]


def test_mouth_is_shut_in_a_pause_and_open_on_a():
    code = START + '''
loud = np.zeros(200); loud[10:60] = 1; loud[120:180] = 1
W, _ = mouth.track(dict(units=[["가", .1, .6, 0], ["마", 1.2, 1.8, 1]], loud=loud))
print(json.dumps([float(W[35, 0]), float(W[90].sum()), float(W[121, 4]), float(W[150, 0])]))'''
    a, pause, closed, later = json.loads(inside(code).strip().splitlines()[-1])
    assert a > .7 and pause < .02 and closed > .6 and later > .7


def test_a_syllable_that_was_measured_without_length_gets_its_part():
    """the aligner gives short syllables no length: they share with the one before, inside of the word, and the last one lasts as long as it is heard"""
    import align
    loud = [0.] * 10 + [1.] * 50 + [0.] * 40 + [1.] * 30 + [0.] * 20
    U = [["새", .10, .26, 0], ["해", .26, .26, 0], ["는", .26, .34, 0], ["온", 1.00, 1.08, 1]]
    align.share(U, loud)
    assert [u[1] for u in U] == [.10, .18, .26, 1.00] and [u[2] for u in U[:2]] == [.18, .26]
    assert abs(U[2][2] - .60) < .03 and abs(U[3][2] - 1.30) < .03             # heard until .60 and 1.30


def test_pauses_go_to_the_signs():
    """two phrases with a pause: the second begins with the second phrase of the text"""
    code = SPEAK + '''
x = speak([(.5, 1.5), (2.1, 3.3)])
y, say = hear.prepare(x)
d, more = hear.listen(y, "안녕하세요 여러분, 정말 고맙습니다 모두")
first = [u for u in d["units"] if u[3] == 2][0]
print(json.dumps([first[1] + .5 - .06, d["units"][0][1], len(d["units"]), say + more]))'''
    at, start, n, say = json.loads(inside(code).strip().splitlines()[-1])
    assert abs(at - 2.1) < .06 and start < .1 and n == 17 and say == []


def test_a_click_before_the_speech_is_left_out():
    code = SPEAK + '''
d, _ = hear.listen(speak([(.05, .13), (1.2, 2.6)]), "새해 복 많이 받으세요")
print(d["units"][0][1])'''
    assert abs(float(inside(code).strip().splitlines()[-1]) - 1.2) < .06


@pytest.mark.parametrize("change,word", [("speak([(.3, 2.)], noise=.05)", "noise"), ("np.clip(speak([(.3, 2.)]) * 9, -.98, .98)", "overdriven")])
def test_bad_recordings_are_named(change, word):
    assert word in inside(SPEAK + f"print(hear.prepare({change})[1])")


def test_a_text_that_does_not_fit_is_named():
    assert "word for word" in inside(SPEAK + 'print(hear.listen(speak([(.3, 1.)]), "이 글은 녹음보다 훨씬 더 길어서 아무도 이렇게 빨리 말할 수 없습니다")[1])')


def test_sound_files_are_read_by_hand(tmp_path):
    """as Python writes them, and as ffmpeg writes 24 bit: another number for the format, a longer head, things before the sound"""
    import struct
    import wave
    values = [(0, 100), (-32768, 32767), (5, -5)]
    with wave.open(str(tmp_path / "16.wav"), "wb") as w:
        w.setparams((2, 2, 48000, 0, "NONE", ""))
        w.writeframes(b"".join(struct.pack("<hh", *v) for v in values))
    raw = b"".join(struct.pack("<i", v << 8)[:3] for pair in values for v in pair)
    head = struct.pack("<HHIIHH", 65534, 2, 48000, 48000 * 6, 6, 24) + struct.pack("<HHI", 22, 24, 3) + struct.pack("<H", 1) + bytes.fromhex("000000001000800000aa00389b71")
    part = lambda name, b: name + struct.pack("<I", len(b)) + b + b"\0" * (len(b) % 2)
    all_ = b"WAVE" + part(b"fmt ", head) + part(b"LIST", b"odd") + part(b"data", raw)
    (tmp_path / "24.wav").write_bytes(b"RIFF" + struct.pack("<I", len(all_)) + all_)
    (tmp_path / "no.wav").write_bytes(b"RIFF1234WAVEdata")
    out = inside(START + f"""for n in ("16", "24"):
    x, rate = hear.read({str(tmp_path)!r} + "/" + n + ".wav"); print(rate, x.shape, (x * 32768).tolist())
try: hear.read({str(tmp_path)!r} + "/no.wav")
except SystemExit as e: print("told" if "no WAV file" in str(e) else e)""").strip().splitlines()
    assert out[-3] == "48000 (2, 3) [[0.0, -32768.0, 5.0], [100.0, 32767.0, -5.0]]" == out[-2], out
    assert out[-1] == "told"


def test_loudness_is_as_told():
    """a sine of 997 Hz at -20 dB has -23 LUFS on one channel (ITU-R BS.1770)"""
    out = inside(START + "t = np.arange(4 * hear.RATE) / hear.RATE\nprint(hear.loudness(10 ** (-20 / 20) * np.sin(2 * np.pi * 997 * t)))")
    assert abs(float(out.strip().splitlines()[-1]) + 23.0) < .15


@needs_ffmpeg
def test_voice_command(tmp_path):
    raw = tmp_path / "phone.wav"
    inside(SPEAK + f"hear.write({str(raw)!r}, speak([(.4, 1.3), (1.8, 2.9)]))")
    said = run("voice", raw, "--text", "고맙습니다 여러분, 또 만나요 2027년에", folder=tmp_path)
    assert "digits" in said and "고맙습니다" in said
    data = json.load(open(tmp_path / "voice.json", encoding="utf-8"))
    assert data["sound"] == "voice.wav" and (tmp_path / "voice.wav").exists() and data["times"] == "estimated"
    assert all(a <= b for _, a, b, _ in data["units"])


@needs_ffmpeg
def test_a_recording_is_never_overwritten(tmp_path):
    raw = tmp_path / "mina.wav"
    inside(SPEAK + f"hear.write({str(raw)!r}, speak([(.4, 1.3), (1.8, 2.9)]))")
    before = raw.read_bytes()
    say = ("--text", "고맙습니다 여러분, 또 만나요")
    assert "--name mina-voice" in run("voice", raw, "--name", "mina", *say, folder=tmp_path, code=1)
    run("voice", raw, "--name", "mina-voice", *say, folder=tmp_path)
    run("voice", raw, "--name", "mina-voice", *say, folder=tmp_path)                        # its own file it may write again
    assert "would be overwritten" in run("voice", tmp_path / "mina-voice.wav", "--name", "mina", *say, folder=tmp_path, code=1)
    assert raw.read_bytes() == before and not (tmp_path / "mina.json").exists()


@needs_ffmpeg
def test_a_new_recording_does_not_get_the_times_of_the_old_one(tmp_path):
    raw = tmp_path / "mina.m4a"
    inside(SPEAK + f"hear.write({str(tmp_path / 'raw.wav')!r}, speak([(.4, 1.3), (1.8, 2.9)]))")
    os.rename(tmp_path / "raw.wav", raw)                                                    # what is in it counts, not its name
    run("voice", raw, "--name", "mina", "--text", "고맙습니다 여러분, 또 만나요", folder=tmp_path)
    before = (tmp_path / "mina.json").read_bytes()
    assert "--text" in run("voice", raw, "--name", "mina", folder=tmp_path, code=1)
    assert (tmp_path / "mina.json").read_bytes() == before


def test_the_examples_are_not_overwritten(tmp_path):
    for end in (".m4a", ".json"):
        shutil.copy(os.path.join(SKILL, "examples", "voices", "robot-ko" + end), tmp_path)
    before = (tmp_path / "robot-ko.json").read_bytes()
    for text in ((), ("--text", "팀원 여러분, 올 한 해 정말 고마웠습니다.")):
        assert "the example itself" in run("voice", tmp_path / "robot-ko.m4a", "--name", "robot-ko", *text, folder=tmp_path, code=1)
    assert (tmp_path / "robot-ko.json").read_bytes() == before


@needs_ffmpeg
def test_an_example_voice_needs_no_text(tmp_path):
    said = run("voice", os.path.join(SKILL, "examples", "voices", "robot-ko.m4a"), folder=tmp_path)
    data = json.load(open(tmp_path / "voice.json", encoding="utf-8"))
    assert "고마웠습니다" in said and data["sound"] == "voice.wav" and (tmp_path / "voice.wav").exists()
