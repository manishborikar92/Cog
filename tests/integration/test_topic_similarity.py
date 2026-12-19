"""Anti-repetition test: pure-Python `similar_topics` flags near-duplicates and clears distinct topics."""
from __future__ import annotations

from cogandcode.cli import cog

HISTORY = [
    (
        "How a mechanical watch keeps time without batteries",
        "A wound mainspring stores energy; the escapement and balance wheel release it in tiny equal ticks so "
        "the gear train advances at a steady rate.",
    ),
    (
        "Why gas pump nozzles shut off by themselves",
        "A venturi in the nozzle pulls air through a small sensing tube; when fuel covers the tube tip the "
        "vacuum trips a diaphragm that snaps the valve shut.",
    ),
    (
        "Why progress bars lie to you",
        "Progress bars estimate from completed steps, not time, and designers add easing and fake pauses so "
        "waiting feels shorter.",
    ),
]
NEAR_DUPLICATE = (
    "The trick that stops a fuel nozzle from overflowing your tank",
    "When gasoline covers a tiny sensing tube in the nozzle, suction from a venturi pulls a "
    "diaphragm that closes the valve automatically.",
)
PARAPHRASE = (
    "Why the pump clicks off when your tank is full",
    "Fuel rising in the tank blocks a little air hole near the spout tip; the resulting suction flips "
    "a valve closed.",
)
DISTINCT = (
    "How noise-cancelling headphones erase sound",
    "Microphones sample incoming sound and the speaker plays an inverted wave so pressure peaks and "
    "troughs cancel out.",
)


def test_topic_similarity_thresholds_and_dry_run_isolation() -> None:
    episodes = [
        {
            "id": f"1999-01-0{i + 1}-ep90{i}-similarity-fixture",
            "created_at": f"1999-01-0{i + 1}",
            "kind": "short",
            "status": "published",
            "topic": title,
            "title": title,
            "summary": summary,
            "keywords": [],
            "concepts": [],
        }
        for i, (title, summary) in enumerate(HISTORY)
    ]
    episodes.append(
        {
            "id": "1999-01-09-dry900-fixture",
            "created_at": "1999-01-09",
            "kind": "dry_run",
            "status": "active",
            "topic": DISTINCT[0],
            "title": DISTINCT[0],
            "summary": DISTINCT[1],
            "keywords": [],
            "concepts": [],
        }
    )

    near = cog.similar_topics(NEAR_DUPLICATE[0] + ". " + NEAR_DUPLICATE[1], episodes=episodes)
    para = cog.similar_topics(PARAPHRASE[0] + ". " + PARAPHRASE[1], episodes=episodes)
    dist = cog.similar_topics(DISTINCT[0] + ". " + DISTINCT[1], episodes=episodes)

    top = near[0] if near else None
    assert top and top["title"] == HISTORY[1][0] and top["flag"] == "too_close"
    assert para and para[0]["title"] == HISTORY[1][0] and para[0]["flag"] != "ok"
    assert not any(r["flag"] != "ok" for r in dist)
    assert not any("noise" in r["title"].lower() for r in dist)
