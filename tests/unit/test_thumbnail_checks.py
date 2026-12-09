"""Stage 7 (thumbnail): the automated checks pass a designed thumbnail and catch the common failures, and the
design-review approval criteria are enforced."""
from __future__ import annotations

import json

import numpy as np
from PIL import Image, ImageDraw

from cogandcode.cli import thumb

HEAD = (0.12, 0.10, 0.88, 0.30)   # where the headline mask says the text is (fractions)
SUBJ = (0.10, 0.35, 0.90, 0.78)   # where the subject mask says the hero is


def _mask(path, box) -> None:
    w, h = thumb.W // 4, thumb.H // 4
    m = Image.new("L", (w, h), 0)
    if box:
        ImageDraw.Draw(m).rectangle([box[0] * w, box[1] * h, box[2] * w, box[3] * h], fill=255)
    m.save(path)


def _designed(seed: int, hue) -> Image.Image:
    """A bold composition: bright subject on a simple ground, high-contrast headline band."""
    rng = np.random.default_rng(seed)
    a = (rng.random((2560, 1440, 3)) * 30 + np.array([12, 24, 60])).clip(0, 255).astype("uint8")
    img = Image.fromarray(a)
    d = ImageDraw.Draw(img)
    d.ellipse([200 + seed * 40, 950, 1240 - seed * 30, 1950], fill=hue)                       # the subject
    d.rectangle([170, 260, 1270, 760], fill=(5, 10, 23))                                       # headline plate
    for k in range(5):
        d.rectangle([230 + k * 210, 330, 360 + k * 210, 690], fill=(250, 250, 250))           # "letters"
    return img


def _episode(tmp_path, monkeypatch, pick_img: Image.Image, designs=None, head_box=HEAD, subj_box=SUBJ, frames=None):
    ep = tmp_path / "ep"
    td = ep / "07_thumbnail"
    (td / "masks").mkdir(parents=True)
    designs = designs or [{"name": "a", "headline": ["A WARSHIP", "MADE OF ICE"], "accent": ["ICE"]},
                          {"name": "b", "headline": ["ICE THAT", "WON'T BREAK"], "accent": ["BREAK"]},
                          {"name": "c", "headline": ["600 M OF ICE"], "accent": ["ICE"]}]
    gradient = np.tile(np.linspace(20, 235, 1440, dtype=np.uint8)[None, :, None], (2560, 1, 3))
    imgs = {"a": pick_img, "b": _designed(2, (240, 120, 40)).transpose(Image.Transpose.ROTATE_180),
            "c": Image.fromarray(gradient)}
    for v in designs:
        n = v["name"]
        (td / "designs" / n).mkdir(parents=True)
        (td / "designs" / n / "index.html").write_text(f"<!doctype html><!-- designed {n} -->", encoding="utf-8")
        imgs.get(n, pick_img).save(td / f"thumbnail_{n}.jpg", "JPEG", quality=90)
        _mask(td / "masks" / f"{n}_headline.png", head_box)
        _mask(td / "masks" / f"{n}_subject.png", subj_box)
    pick_img.save(td / "thumbnail.jpg", "JPEG", quality=90)
    (td / "thumbnail.json").write_text(json.dumps({"working_title": "Britain's Ice Warship", "pick": "a",
                                                   "designs": designs}), encoding="utf-8")
    monkeypatch.setattr(thumb, "episode_dir", lambda eid: ep)
    monkeypatch.setattr(thumb, "repo_root", lambda: tmp_path)
    monkeypatch.setattr(thumb, "other_thumbnails", lambda eid: [])
    monkeypatch.setattr(thumb, "video_frames", lambda d: frames)
    return td


def _unrelated_frames() -> np.ndarray:
    rng = np.random.default_rng(9)
    return (rng.random((20, 128, 72)) * 255).astype("uint8")


def test_designed_thumbnail_passes(tmp_path, monkeypatch) -> None:
    td = _episode(tmp_path, monkeypatch, _designed(0, (125, 211, 252)), frames=_unrelated_frames())
    rep = thumb.check("test-ep")
    failed = [c["id"] for c in rep["checks"] if not c["ok"]]
    assert rep["verdict"] == "pass", failed
    assert rep["thumbnail_sha256"] and (td / "thumbnail_report.json").exists() and (td / "preview.jpg").exists()


def test_frame_grab_is_a_blocker(tmp_path, monkeypatch) -> None:
    img = _designed(0, (125, 211, 252))
    frame = np.asarray(img.convert("L").resize((72, 128)), dtype=np.uint8)
    frames = np.concatenate([_unrelated_frames(), frame[None]], axis=0)
    _episode(tmp_path, monkeypatch, img, frames=frames)
    rep = thumb.check("test-ep")
    c = next(c for c in rep["checks"] if c["id"] == "not_a_frame")
    assert not c["ok"] and c["severity"] == "blocker" and rep["verdict"] == "fail"


def test_common_failures_are_caught(tmp_path, monkeypatch) -> None:
    dark_wide = Image.new("RGB", (1920, 1080), (3, 3, 4))
    designs = [{"name": "a", "headline": ["THIS HEADLINE IS FAR TOO LONG", "AND", "THREE"], "accent": []},
               {"name": "b", "headline": ["B"], "accent": []}]
    td = _episode(tmp_path, monkeypatch, dark_wide, designs=designs, head_box=(0.1, 0.82, 0.9, 0.95),
                  subj_box=(0.4, 0.4, 0.5, 0.5), frames=_unrelated_frames())
    # one design is still the untouched scaffold
    (td / "designs" / "b" / "index.html").write_bytes(thumb.DESIGN_HTML.format(name="b", eid="test-ep").encode("utf-8"))
    rep = thumb.check("test-ep")
    failed = {c["id"] for c in rep["checks"] if not c["ok"]}
    assert rep["verdict"] == "fail"
    assert {"aspect_9x16", "concepts", "designed_not_scaffold", "headline_words", "headline_lines", "text_safe_zone",
            "subject_dominant", "brightness", "contrast", "squint_read"} <= failed


def _review(**over) -> dict:
    r = {"reviewer": "fresh-context thumbnail-critic", "designer": "stage-7 session", "thumbnail_sha256": "abc",
         "ranking": ["a", "b", "c"], "design": "a",
         "scores": {c: 4 for c in thumb.CRITERIA}}
    r["scores"]["honesty"] = 5
    r.update(over)
    return r


SPEC = {"pick": "a", "designs": [{"name": "a"}, {"name": "b"}, {"name": "c"}]}


def test_review_approval_criteria() -> None:
    assert thumb.review_verdict(_review(), SPEC, "abc") == (True, [])
    weak = _review(scores={**_review()["scores"], "curiosity_gap": 3})
    assert not thumb.review_verdict(weak, SPEC, "abc")[0]
    dishonest = _review(scores={**_review()["scores"], "honesty": 4})
    assert not thumb.review_verdict(dishonest, SPEC, "abc")[0]
    assert not thumb.review_verdict(_review(ranking=["b", "a", "c"]), SPEC, "abc")[0]          # pick not ranked first
    assert not thumb.review_verdict(_review(reviewer="stage-7 session"), SPEC, "abc")[0]       # self-review
    assert not thumb.review_verdict(_review(), SPEC, "changed")[0]                             # stale review
    low_mean = _review(scores={**{c: 3 for c in thumb.CRITERIA}, "stops_scroll": 4, "curiosity_gap": 4,
                               "story_specific": 4, "shelf_readability": 4, "honesty": 5})
    assert not thumb.review_verdict(low_mean, SPEC, "abc")[0]
