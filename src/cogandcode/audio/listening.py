r"""cogandcode.audio.listening: list the SFX registry, or render the listening pack for auditioning.

    .venv\Scripts\python.exe -m cogandcode.audio.listening list
    .venv\Scripts\python.exe -m cogandcode.audio.listening render [--out .build/audio/listening]

The pack holds every registered SFX (3 seeds each), the 5 worked BGM score examples (bgm.EXAMPLES, 20 s
each, with an energy lift at 8 s and the channel motif at the end), the motif alone and the reveal hit, plus
index.html to play them in a browser. The examples show what the engine can do; each episode designs its
own score. Output defaults to gitignored .build/audio/listening/; everything is generated in code, 0 credits.
"""
from __future__ import annotations

import argparse
import html
import sys
from pathlib import Path

from cogandcode.audio import bgm, identity, sfx
from cogandcode.audio.dsp import write_wav
from cogandcode.core.paths import build_dir


def cmd_list() -> None:
    fam = None
    for s in sorted(sfx.REGISTRY.values(), key=lambda s: (s.family, s.name)):
        if s.family != fam:
            fam = s.family
            print(f"\n{fam}")
        print(f"  {s.name:<14} {s.note}")
    print(
        "\nidentity\n  reveal_hit     gear-iris swell + impact (cue t = impact time)\n"
        "  cog_motif      the four-note channel signature (normally placed by the BGM)"
    )
    print("\nparams for every SFX: seed, pitch (x1.0), intensity (0..1), dur (s, where it applies)")


def cmd_render(out: Path) -> Path:
    out.mkdir(parents=True, exist_ok=True)
    rows: list[tuple[str, str, str]] = []
    for s in sorted(sfx.REGISTRY.values(), key=lambda s: (s.family, s.name)):
        for seed in (1, 2, 3):
            rel = f"sfx/{s.family}/{s.name}_s{seed}.wav"
            write_wav(out / rel, sfx.render(s.name, seed=seed), peak_dbfs=-3)
            rows.append((f"SFX: {s.family}", f"{s.name} (seed {seed}): {s.note}", rel))
    for name, label in (("cog_motif", "channel motif"), ("reveal_hit", "reveal hit (impact at 0.35 s)")):
        rel = f"identity/{name}.wav"
        write_wav(out / rel, identity.render(name, seed=0), peak_dbfs=-3)
        rows.append(("Identity", label, rel))
    for name, spec in bgm.EXAMPLES.items():
        st = bgm.render(spec, 20.0, [{"start": 0, "energy": 0.45}, {"start": 8, "energy": 0.85}], seed=1)
        rel = f"bgm/{name}.wav"
        write_wav(out / rel, st["mix"], peak_dbfs=-3)
        m = st["meta"]
        label = f"{name}: {spec['brief']}; {m['key']}, {m['tempo']:g} BPM, {' '.join(m['chords'])}"
        rows.append(("BGM worked examples (study, never reuse as a house sound)", label, rel))
    body, sec = [], None
    for section, label, rel in rows:
        if section != sec:
            body.append(f"<h2>{html.escape(section)}</h2>")
            sec = section
        body.append(
            f'<div class="row"><span>{html.escape(label)}</span><audio controls preload="none" src="{rel}"></audio></div>'
        )
    page = (
        "<!doctype html><meta charset=utf-8><title>Cog &amp; Code listening pack</title><style>"
        "body{font:15px/1.4 system-ui;max-width:900px;margin:2rem auto;background:#0f1420;color:#e8e4d8}"
        "h2{color:#e0a64a;border-bottom:1px solid #2a3348;padding-top:1rem}"
        ".row{display:flex;justify-content:space-between;align-items:center;gap:1rem;padding:.2rem 0}"
        "audio{height:30px}</style><h1>Cog &amp; Code listening pack</h1>"
        f"<p>{len(rows)} clips, all generated in code (cogandcode.audio). Peaks normalised to -3 dBFS.</p>"
        + "".join(body)
    )
    (out / "index.html").write_text(page, encoding="utf-8", newline="\n")
    print(f"wrote {len(rows)} clips and {out / 'index.html'}")
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("list")
    r = sub.add_parser("render")
    r.add_argument("--out", default=str(build_dir() / "audio" / "listening"))
    a = ap.parse_args()
    if a.cmd == "list":
        cmd_list()
    else:
        cmd_render(Path(a.out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
