---

name: raea
description: Edit footage and make videos, motion graphics and games in code, with the raea command.
---

Footage is cut by its words, on the command line. What's drawn over it is a scene: a `.tsx` file in Solid and Three.js. Start with `raea brief`: the job, the notes to answer, and what people said of work like it. Look at the pictures it names.

`raea add clips/*.mp4` starts a space, whose footage all its projects share, and hears what's said and who says it. If you have a transcript, put it beside its clip first, as `clip.words.json`: `[{ text, from, to }]` in seconds (or `start_ms`, `end_ms`).
`raea find` gives every word a number, and they are what you cut by: `raea keep 212-240`, `raea remove 218`. `raea cut` shows the result. A stretch is also `s2:1.5-4`, a pick `p7`, or a thing `raea find --seen` shows, `dog`. To find footage by what's meant, not the words: `raea alike "someone laughing" --on footage` gives moments, `s2@50` is 50 seconds into s2; `--on made` gives videos made here before. `raea help` has the rest.
Several videos from one cut: `raea keep 12-40 --in opening=price` is only in those, and what has no `--in` is in all of them. A factor is any name with any value (`size=1080x1080`, `version=2`), there as soon as you use it; a scene reads it with `useFactors()`. `brief.md` can list some: `opening: [price, vet]`. When the values differ in words, colours or files, put them in a table, `factors/offer.csv`: the first column is the values of `offer`, and in the scene `useFactor("offer").code` is what this one has under `code`. A new line there is a new video. So write one scene that reads what differs, never a scene for each. Most commands take `--in`, automations too: `raea use pauses --set leave=0.1 --in size=1080x1080`. `identity=acme` is who it's for: `useIdentity()` gives a scene what `identities/acme/identity.md` says, its colours, logo and voice. `raea render scene.tsx out.mp4 --all` makes every one.

```tsx
import { Captions, Cut, During, film } from "raea";
export default film({
  width: 1080,
  height: 1920,
  fps: 30,
  sizes: ["1080x1920", "1080x1080"],
  view: () => (
    <>
      <Cut />
      <Captions>
        {(line) => (
          <div
            style={{
              position: "absolute",
              bottom: 680,
              width: "100%",
              textAlign: "center",
              fontSize: 64,
              color: "#fff",
            }}
          >
            {line.text}
          </div>
        )}
      </Captions>
      <During of="230-240">
        <Offer />
      </During>
    </>
  ),
});
```

- `raea help scene` shows everything a scene can do. `<Cut>` frames the footage on whoever is talking, unless `frame` says otherwise.
- A film with no `<Cut>` says how long it is: `frames: 120` beside `fps: 30` is four seconds. Its words are in raea's own font until you import one: `import face from "./its-file.woff2"`, and `fonts: [face]`.
- Tie things to words, never to a time: `<During of="230-240">`. They move with the edit, and `raea check` says when their words have been cut.
- Inside `<During>`, `useFrame()()` counts from 0. Draw from that alone, so a frame is the same every time.
- Before you change a cut, see why it is so: `raea why 0:14`. What a person decided stays, unless their note asks for it.
- For each note: make the edit with `--note N`, or change the scene and `raea answer N "what you did"`. If someone has said it before, add `--like` with the name `raea brief` gives that one.
- Before you send it: `raea check scene.tsx`, look at frames (`raea render scene.tsx a.png --at 0:14`), then render. Each video gets a number, `r12`, and `raea back r12` brings back its cut and scene.
- What isn't a video is handed in: `raea made report.md`, `raea made still.png` (`raea render scene.tsx still.png --at 0:00` draws one), or `raea made game.html`. Something to play is one page with everything in it, and it fetches nothing: write `index.html` with its scripts beside it, and `bun build index.html --compile --target=browser --outdir out` makes them one file. Where there are several to pick from, each is handed in as its own, or only the last is seen: `raea made jo.png --in person=jo`.
- Once you've picked what's said, tidy it: `raea use fillers`, `repeats`, `retakes`, then `pauses`. An ad is cut tighter than a talk: `raea use pauses --set longest=0.2 --set leave=0.08`. A laugh or a bark in a pause stays.
- To cut to music: `raea use beats --set song=song.mp3`, and in the scene `beats(song)` has the same beats to move things by.
- For footage that's dull, or doesn't match: `<Cut shader>` with `grade()`, shot by shot. It leaves captions and graphics alone.
- For something you'd check or cut twice, write a small automation: `raea help use` shows how.
