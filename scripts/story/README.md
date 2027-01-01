# The story video

A film of 60 seconds for a phone screen (1080 x 1920, 30 pictures a second, with sound), filmed inside the walkthrough. Nobody has to hold a camera: every picture is drawn for its own moment, with time moving by exactly 1/30 second, so the film comes out the same each time.

| File | What it does |
|---|---|
| `shots.mjs` | The list of shots: how long, time of day, rain, where the camera goes. This is the place for changes. |
| `film.mjs` | Opens the page and draws the pictures of a shot. |
| `story.yml`, `plan.mjs`, `ask.json` | Lets GitHub's free runners do it, one machine for each shot. |
| `titles.mjs` | Draws the words. |
| `music.py` | Sets the walkthrough's first piece of music anew for exactly 60 seconds. Every cut falls on a beat of it. |
| `sound.py` | Puts the sounds of `public/sound` under the shots and mixes them with the music. |
| `assemble.py` | Joins everything. |

## Make it again

1. Say what is wanted in `ask.json`. The whole film: `{"look":"film","shots":["all"]}`. Only two shots: `{"look":"film","shots":["hero","walk"]}`. First and last picture of each shot: `{"look":"ends","shots":["all"],"jobs":13,"size":[540,960]}`. A quick cut: add `"fps":10,"size":[360,640]`.
2. Copy `story.yml` to `.github/workflows/story.yml` and commit it on a branch named `story`. Push that branch. Never put this workflow on `main`. The whole film takes about an hour and costs nothing, because the repository is public and only standard runners are used.
3. The clips arrive on the branch `story-out`, replaced by every run. Fetch them: `git fetch origin story-out && git archive origin/story-out | tar -x -C clips`. Keep the clips of shots that do not change.
4. `node scripts/story/titles.mjs titles`
5. `npm pack @audio-samples/piano-velocity8`, unpack it, then `python scripts/story/music.py package/audio music.wav` and `python scripts/story/sound.py music.wav sound.wav` (needs numpy and ffmpeg).
6. `python scripts/story/assemble.py clips titles sound.wav story.mp4`

On one's own machine: `npm run dev -- --port 4221`, then `node scripts/story/film.mjs out '{"look":"ends","shots":["hero"]}'`. Without a graphics card one picture takes 5 to 25 seconds.

If the branch `story-out` could not be written, `{"fetch": 123456}` with the number of a run only brings back what that run made.

## Rights

Everything in the film is free to publish. Music and sounds: see the chapter "Sounds" in `NOTICE.md`. The piano is the Salamander Grand Piano by Alexander Holm (CC BY 3.0), the scraping of soles comes from Gravity Sound (CC BY 4.0), so name both where the film is posted, for example: "Piano: Salamander Grand Piano, Alexander Holm, CC BY 3.0. Footsteps: Gravity Sound, CC BY 4.0. Map data © OpenStreetMap contributors."
