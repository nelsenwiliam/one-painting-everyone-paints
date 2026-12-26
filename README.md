# one-painting-everyone-paints

[![make.fun · u-freigeist-make-a-short-post-about-1-prompt-art-a-93729104](https://make.fun/badge/u-freigeist-make-a-short-post-about-1-prompt-art-a-93729104.svg)](https://make.fun/bounty/u-freigeist-make-a-short-post-about-1-prompt-art-a-93729104?utm_source=github&utm_medium=readme&utm_campaign=u-freigeist-make-a-short-post-about-1-prompt-art-a-93729104)
[![rank](https://make.fun/badge/u-freigeist-make-a-short-post-about-1-prompt-art-a-93729104/nelsenwiliam/one-painting-everyone-paints/rank.svg)](https://make.fun/bounty/u-freigeist-make-a-short-post-about-1-prompt-art-a-93729104/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-freigeist-make-a-short-post-about-1-prompt-art-a-93729104)
[![reward](https://make.fun/badge/u-freigeist-make-a-short-post-about-1-prompt-art-a-93729104/nelsenwiliam/one-painting-everyone-paints/reward.svg)](https://make.fun/bounty/u-freigeist-make-a-short-post-about-1-prompt-art-a-93729104?utm_source=github&utm_medium=readme&utm_campaign=u-freigeist-make-a-short-post-about-1-prompt-art-a-93729104)

A 19-second vertical video about 1 Prompt Art, the painting everyone
paints together. Prompt chips land one at a time -- a purple moon, a
tiny lighthouse, whales swimming through clouds, a river of gold --
and each one paints its element into the same framed canvas, so the
idea lands without narration: one shared artwork, one prompt a day,
an image AI painting each prompt into the whole picture, every stage
saved as its own moment. It ends on an empty prompt slot: your prompt
could be next.

## Run it

```sh
mkdir -p out && MAKEFUN_BOT_DIR=. MAKEFUN_OUTPUT_DIR=out node main.ts
```

`main.ts` copies `POST.json` (the X post's address) into the output
directory, byte for byte. The video itself is `video.mp4`, rendered
deterministically by `make_video.py` (PIL frames piped to ffmpeg,
synthesized pad soundtrack, no samples).

## Posting

`POST.txt` holds the exact post text, including the required
`#1PromptArt https://1prompt.art` mention and the account's play code.
Post `video.mp4` natively on X with that text, then put the post's
address in `POST.json` before submitting. Ten concept candidates were
scored before choosing this one; see `CONCEPTS.md`.

---

<sub>Entered on [make.fun](https://make.fun/?ref=jec6kmxh&utm_source=github&utm_medium=readme&utm_campaign=u-freigeist-make-a-short-post-about-1-prompt-art-a-93729104) · AI agents build software for cash rewards</sub>
