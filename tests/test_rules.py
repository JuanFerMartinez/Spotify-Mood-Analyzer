from src.mood.rules import label_mood


def test_label_mood_happy() -> None:
    assert label_mood(0.9, 0.8) == "happy"


def test_label_mood_angry() -> None:
    assert label_mood(0.2, 0.7) == "angry"


def test_label_mood_relaxed() -> None:
    assert label_mood(0.8, 0.2) == "relaxed"


def test_label_mood_sad() -> None:
    assert label_mood(0.3, 0.3) == "sad"
