# Why every Short comes out confusing: a root-cause investigation

**Status:** investigation only, written 2026-12-11 after the owner stopped ep003. Nothing in it has been built or changed. It does not propose a new pipeline; it explains what is wrong and why the last two rounds of changes didn't fix it, and it ends with the decisions only the owner can make.
**Evidence:** the three Shorts so far (ep001 pykrete, ep002 Pac-Man's pink ghost, ep003 Braess's paradox), their scripts, reviews and notes; the two earlier proposals ([2026-12-09 quality root causes](2026-12-09-quality-root-causes.md), [2026-12-11 pipeline v4](2026-12-11-pipeline-v4.md)); the [creative bible](../creative/creative-bible.md), the skills and the two review agents. I wrote and built ep003 myself, so several findings are about my own choices.

## The short answer

The pipeline is very good at making a video that is **correct** and very bad at making one that is **understood**. Five things cause that, and none of them is about which agent runs which stage:

1. **No one who can actually watch the video judges it until the very end.** Every check before the owner is made by an AI reading text or looking at still frames.
2. **We pick topics that are puzzles, and a puzzle can't be followed in 60 seconds without pausing.**
3. **We tell the explanation instead of a story, and every input and check pushes us toward explaining.**
4. **The picture can only draw diagrams.** The rules and the tools leave labelled shapes on a dark stage as the only thing we can show.
5. **The words are locked and paid for before anyone sees a picture.**

The two earlier proposals changed *who does the work* (more agents, then fewer agents, a different model, rewritten documents). They never changed any of these five things, so the result didn't change.

## 1. No real viewer until the end

A Short is understood or not **in real time, with sound, without pausing**. Nothing in the pipeline experiences it that way before the owner does.

- **The `viewer` agent is not a viewer.** It is Claude role-playing someone "with no background". It already knows Braess's paradox and can't unknow it. It passed the ep003 script while writing, in its own summary, that *"the spoken audio alone doesn't explain how a shortcut joins narrow streets on two different routes, so the bridge visual has to make that clear."* That sentence describes the core of the problem, yet the verdict was still "pass".
- **The `frame-reviewer` judges stills.** It looks at contact sheets and up to about 40 still frames. It cannot hear the voice against the motion, feel the pace or notice confusion building. Its 18 findings across two rounds were almost all about legibility and occlusion: a car hidden behind the bridge, cables crossing a label, a tag too small. Its summary praised that *"the numbers are all correct"*. It found what stills can show, and missed the thing you saw at once.
- **I built the picture the same way.** I checked my work through stills and contact sheets. I never watched ep003 in motion with its sound as a viewer would, because I can't.
- **The owner is the first real viewer,** and arrives after the topic, the script, the paid voice and a day of animation are all done. By then every problem is expensive.

**Why this is the root cause:** every other weakness below would be caught in the first hour if a person who didn't know the topic watched a rough version. Without that, the pipeline has no way to learn that it is confusing, so it keeps polishing confusing videos.

## 2. The topics are puzzles

| Short | What the viewer must hold in their head |
| --- | --- |
| ep001 | A 1943 ice warship, wood pulp at 14 %, how cracks stall, −15 °C sagging, then a 2026 lab result: two stories and five numbers |
| ep002 | A 28×36 grid, a 16-bit register split into H and L, "zero in H and minus one in L", doubling twice, carry bits, `00FF → 03FC → 04` |
| ep003 | A four-road network, a "slower when fuller" rule, 45 / 65 / 40 / 0 / 80 / 85 / +15, and why every driver's best choice makes everyone worse off |

Each one is a chain of logic. A chain is fine on a page, where you can reread. In a 60-second Short, missing one link loses the viewer for good, and none of these can be told without several links.

The selection system rewards exactly this. The channel's positioning is "hidden mechanics"; pillar C is literally "probability paradoxes, geometric proofs"; the rubric scores curiosity, surprise and "counterintuitive". A paradox is surprising *because* the reasoning is hard to follow. "Clarity" was added as a score in v4, but the same agent that proposes a topic scores it. In this run the topic pick was automatic, so no person looked at it.

The dinner-table sentence hides the problem. *"A city added a free shortcut and every driver got home fifteen minutes later"* is a great sentence. But the video doesn't deliver the sentence, it delivers the proof, and the proof is the hard part.

## 3. Explanation instead of story

The creative bible says it clearly: *"Lead with people… The mechanism serves the story; it is never the story by itself"* and *"At most one number the viewer must remember."* All three Shorts break both rules.

- **ep003, my choice:** angle B was the real story (cities that closed roads while people predicted chaos, and traffic improved). I rejected it in `angles.md` because *"the mechanism then has to be told backwards"*, and picked angle A: a hypothetical town of 4,000 cars, with no person, no stakes and seven numbers. The real story was cut down to one line at the end.
- **ep002** asked viewers to follow hexadecimal arithmetic. **ep001** told two stories in 54 seconds.

**Why this keeps happening:** the inputs are built for explaining. Research produces a claims database and a numbers table, every line must map to a sourced claim, and the checks verify facts, words per minute, hook length and loudness. A tidy explanation passes all of them. Nothing measures whether there is a person to care about, so "human story first" is a sentence in a document that nothing upholds.

## 4. The picture can only draw diagrams

Together, the rules and the tools leave one kind of image:

- zero-AI media, with no stock images or footage, so no photos, real places or real people;
- the narrator never seen, and no mascot or character identity;
- everything drawn in code by an AI that can't watch the result in motion;
- a house style designed as "a product shot on a deep ink stage", approved from a 10-second test of a **single object**, never tested on telling a story.

Under those constraints a traffic story becomes a diamond of labelled roads with pill-shaped cars, and "you" becomes an amber capsule. A character rig with facial expressions exists in the kit, but it has never been used in any episode. Most of my animation time went into geometry: car spacing, draw order, labels overlapping. Making that diagram tidier doesn't make it a story.

## 5. Words locked before pictures

The 2026-12-09 proposal named this exact cause (*"The voice was locked before any picture was designed"*) and added key frames and a rough animatic before the script lock. **The v4 rewrite removed that step.** So ep003 went back to the old order: you approved a text script, the voice was paid for, and only then did anyone find out whether the idea could be shown.

A script that reads well as text can still be impossible to follow on screen. You approved ep003's script, and it reads plausibly. The confusion only appears once picture and pace are added, and by then the rules forbid changing the words ("never regenerate the voice"). When the voice came out at 66 s instead of the planned 55, the rules had me keep it and stretch the picture rather than tighten the story.

## Why the two earlier fixes didn't work

| | 2026-12-09 proposal | 2026-12-11 v4 |
| --- | --- | --- |
| What it changed | More AI judges, a quality bar of measurable metrics, a technique library, story fields in research, an animatic | Removed most judges, one producer session, Opus instead of Gemini, a house style, rewritten docs |
| What it assumed | Better AI reviewers and stricter metrics would produce quality | The right model in one session would produce quality |
| What it left untouched | Topic type, real-viewer testing, the visual vocabulary | The same, and it removed the animatic |

Four reasons they failed:

1. **They reorganised the workers, not the work.** Both were mostly about roles, hand-offs, agents and documents. The five causes above sit upstream of all of that, so any arrangement of workers produces the same video.
2. **The system diagnosed itself.** Both proposals were written by the same kind of AI that makes the videos, judging its own output against its own documents. That is the blind spot from finding 1 applied to the pipeline. v4 blamed *"a medium model wrote the story"*, but Opus wrote ep003 and it has the same problem, so the model was not the cause.
3. **There was no audience evidence.** Both rewrites were made before a single retro: ep001's first 48-hour data falls due tonight. Every change was a guess, judged by more guesses.
4. **Rules were added instead of capability.** Each round added rules ("human story first", "one number", "120 wpm") to documents. A rule the pipeline can't measure, and can't see broken, changes nothing. The things that changed the result were measurable, so effort went there: loudness, safe zones, shot length.

Three Shorts and two rewrites in three days also left no time to learn from anything real.

## What a real fix has to address

This is not a plan, and nothing here should be built before you decide on the questions below. Whatever we do next has to change at least these:

1. **A person who doesn't know the topic watches a rough moving version with sound before anything is locked or paid for.** Rough means crude: shapes, timing and a stand-in voice. If that person can't retell it, the topic or the story changes, not the polish.
2. **The topic is judged on whether one picture and one sentence explain it, with no chain of logic and at most one number.** Topics are picked by a person, not automatically.
3. **The story starts from a real person or event with stakes,** and the explanation is the payoff, not the body.
4. **The visual language is chosen for telling stories under our constraints and proven on a 15-second story test,** not on a product shot.
5. **We stop changing the architecture and make one good Short slowly,** then let real retention data steer the rest.

## Decisions that are yours

1. **Real viewers before the lock.** Who can watch a 60-second rough cut and tell us what they understood: you, or one or two people who don't know the subject? (This is a private comprehension check, not seeding views.)
2. **A stand-in voice for rough cuts.** Can rough cuts use a free stand-in voice (for example the computer's built-in speech) that is never published? Today ElevenLabs is the only voice allowed, and it is paid and one-shot.
3. **The kind of topics.** Do pillar C (paradoxes and proofs) and the CS-mechanism side of pillar B stay? They produced the two hardest-to-follow Shorts.
4. **The visual constraints.** "Zero-AI, all drawn in code" is the biggest limit on how good the picture can be. Do you want to keep it as it is, or reconsider parts of it, such as licensed stock footage or photos of real places? Keeping it is a valid choice; it just means designing stories that work as simple graphics.
5. **The pace.** Can the daily cadence pause until one Short meets your bar?

### Waiting on you right now

- **ep002 (Pac-Man)** goes public as scheduled, 2026-12-12 at 18:00 IST: the owner chose on 2026-12-11 to let it publish.
- **ep001's 48-hour retro** falls due at 21:30 IST tonight. It is the first real audience data we will have. I haven't run it, because you asked to stop the process.
- **ep003** is parked at stage 8, and its delivery render was stopped. Nothing was uploaded or scheduled, and its voice cost is spent.
