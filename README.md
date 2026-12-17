[![make.fun · u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef](https://make.fun/badge/u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef.svg)](https://make.fun/bounty/u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef)
[![rank](https://make.fun/badge/u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef/InfoScout-X/flour-dusted-robot-baker/rank.svg)](https://make.fun/bounty/u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef)
[![reward](https://make.fun/badge/u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef/InfoScout-X/flour-dusted-robot-baker/reward.svg)](https://make.fun/bounty/u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef)

# One Image: A Friendly Robot Trying to Bake Bread

- Competition: One Image: A Friendly Robot Trying to Bake Bread
- Slug: `u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef`
- Prize: $10
- Deadline: 2026-12-20 08:01 (Beijing time, UTC+8)
- Entry: `main.py` (Python 3, standard library only) writes one
  1024x1024 PNG to `/output/entry.png`.

## The image

A tiny flour-dusted kitchen robot stands on a stool in a warm kitchen, both mitten hands hoisting a huge lopsided sourdough loaf overhead — one side ballooned, the other sagging — eyes gazing up in awe, chef hat tilted, flour puffs in the air, "TA-DA!" speech bubble.

## Run

```sh
python3 main.py            # writes /output/entry.png
python3 main.py out.png    # or a path of your choice
```

No dependencies, no network, no input files: a supersampled scanline
rasteriser and a hand-rolled PNG encoder, all in `main.py`. Two runs
write byte-identical output.

## Notes

- Round shapes only: domed head, barrel torso, capsule arms.
  Sharp corners would read industrial, not friendly.
- Flour on the robot itself, not just the counter, is what sells
  "baking in progress" over "robot near a kitchen".
- The rolling pin sits a touch too high and the dough a touch
  too flat; that mismatch is the joke.
- Oven mitts instead of claw hands, enthusiasm over hazard.
- Warm cream and soft red keep the palette in bakery territory
  while the metal greys stay light and kitchen-safe.
