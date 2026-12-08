# Topic candidates: 2026-12-08-ep001-hidden-mechanism (pillar A)

8 candidates were gathered. Each was run through `cog topic similar` against the topics table. All 8 came back **clear**, including against the dry-run topic "Why gas pump nozzles shut off by themselves". The top 4 were scored with `cog topic add`:

| id | topic | cur | vis | evi | fresh | orig | feas | pol | total |
| --- | --- | :-: | :-: | :-: | :-: | :-: | :-: | :-: | :-: |
| **40** | **Why your seatbelt locks when you yank it** | 9 | 9 | 8 | 6 | 7 | 9 | 9 | **82.5** |
| 41 | How a click pen remembers whether it is out or in | 8 | 9 | 6 | 5 | 7 | 9 | 10 | 76.5 |
| 42 | How a pin tumbler lock knows your key | 7 | 8 | 8 | 4 | 4 | 9 | 8 | 68.5 |
| 43 | Why a toaster pops up on its own | 6 | 7 | 6 | 5 | 6 | 8 | 10 | 65.0 |

Not scored: the zipper slider, the door closer, the kitchen timer and the toilet fill valve. They are weaker hooks, and the float valve is close to the brief's "pressure trips a valve" pattern.

## Pick: 40, the seatbelt retractor

- **Highest total.** Everyone has felt the belt lock, and almost nobody knows why.
- **Hook:** a hook the viewer can test in their own car right after watching (slow pull versus yank).
- **Mechanism:** two separate purely mechanical triggers sharing one ratchet. That gives a clean three-step mechanism and a natural reveal.
- **Evidence:** a primary source for the numbers (49 CFR 571.209, lock within 25 mm at 0.7 g), and two independent sources for each mechanism claim.
- **Policy:** car safety is explained without a crash scene, injuries or any real incident.

The click pen (76.5) is the runner-up. Its evidence leans on patents and forum posts, which is why it scores lower on evidence.

`topic_pick` is in auto mode, so `cog topic select 40` passed it.
