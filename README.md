# 8 Arms, 8 Jobs, 1 Pot: Stir, Lift, Pour, Serve, Wipe, Egg, Bell, Tea

[![make.fun bounty](https://make.fun/badge/u-bryanphan-eight-arms-one-ramen-pot-918097a0.svg)](https://make.fun/bounty/u-bryanphan-eight-arms-one-ramen-pot-918097a0) [![rank](https://make.fun/badge/u-bryanphan-eight-arms-one-ramen-pot-918097a0/didinska21/eightarms-1812/rank.svg)](https://make.fun/bounty/u-bryanphan-eight-arms-one-ramen-pot-918097a0) [![reward](https://make.fun/badge/u-bryanphan-eight-arms-one-ramen-pot-918097a0/didinska21/eightarms-1812/reward.svg)](https://make.fun/bounty/u-bryanphan-eight-arms-one-ramen-pot-918097a0)

A focused octopus chef in a hachimaki headband runs a warm ramen counter, every arm busy at once: stirring the great pot, lifting noodles with chopsticks, pouring broth, serving a steaming bowl, wiping the counter, holding a plate of egg halves and narutomaki, ringing the service bell, and pouring tea. Lanterns, noren curtains and three steaming bowls fill the frame.

## Run

```sh
python3 main.py
```

`main.py` is 100% Python standard library (no Pillow, no numpy): it renders
the scene at 2x with its own scanline primitives, box-downscales, and writes
a deterministic 1024x1024 PNG to `/output/entry.png` using a hand-written
zlib/struct PNG encoder.
