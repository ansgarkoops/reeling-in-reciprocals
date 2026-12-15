<!-- version 6 -->
# Reeling in reciprocals

![Animation: 6/(5/(4/(3/(2/1)))) turning into (6×4×2)/(5×3×1) = 6!!/5!!](reeling_in_reciprocals.gif)

An animation of a small identity about double factorials:

$$\frac{n}{\,(n-1)\,/\,\bigl((n-2)\,/\,(\cdots/(2/1))\bigr)\,} = \frac{n!!}{(n-1)!!}$$

For n = 6: 6/(5/(4/(3/(2/1)))) = (6×4×2)/(5×3×1) = 6!!/5!!.

The animation is also on Wikimedia Commons: [Nested division and double factorials (n=6).gif](https://commons.wikimedia.org/wiki/File:Nested_division_and_double_factorials_%28n%3D6%29.gif)

## What you see

One fraction bar keeps turning, like a reel. The rest of the formula waits on a line on either side.

- Each half-turn flips the fraction built so far. Dividing by a fraction is multiplying by its reciprocal, so the top and bottom swap.
- During that turn the next number is reeled in from the left and joins the row that comes up on top. Its slash becomes a ×.
- So the numbers alternate: those with the same parity as n end up on top (black), the others below (red).

## Why it works

Write r(n) = n!!/(n−1)!!. Since n!! = n·(n−2)!!, it follows that

$$r(n) = \frac{n!!}{(n-1)!!} = \frac{n}{(n-1)!!/(n-2)!!} = \frac{n}{r(n-1)},$$

and unrolling this down to r(1) = 1 gives the nested division above.

## Running it

You need Python 3 and three packages:

```
pip install cairocffi numpy Pillow
```

`cairocffi` uses the cairo graphics library, which is already present on most Linux systems. On macOS, install it with `brew install cairo`.

The formula is set in **Latin Modern Roman**, the font of LaTeX. If it is not installed, cairo silently falls back to another font.

- Debian or Ubuntu: `sudo apt install fonts-lmodern`
- macOS or Windows: download Latin Modern from [GUST](https://www.gust.org.pl/projects/e-foundry/latin-modern) and install the `.otf` files.

Then run:

```
python3 reeling_in_reciprocals.py              # writes reeling_in_reciprocals.gif
python3 reeling_in_reciprocals.py other.gif    # or choose the file name
```

## Settings

Change these near the top of `reeling_in_reciprocals.py`:

| Setting | Default | What it does |
| --- | --- | --- |
| `N` | 6 | Largest number; N = 8 gives 8!!/7!! |
| `COLOR` | True | Numbers alternate black and red by where they end up; False for black only |
| `S` | 48 | Font size in pixels (sets the size of the whole animation) |
| `FPS` | 25 | Frames per second |
| `W_H` | 30 | Turning speed of the bar, in degrees per second, when it is horizontal |
| `SEG_T` | 1.4, then 2.0 | Seconds for the first step and for each half-turn |
| `HOLD0`, `HOLD1` | 1.4, 3.0 | Seconds the start and the end stay still |

Further down, `SMOOTH = False` switches off the smooth path planning. The waiting numbers then get pushed back while the reel is at its widest.

## How the motion is planned

The animation is drawn in two passes. The first pass lays out every frame as if nothing else mattered. The second pass plans the movement so that it reads like reeling in:

- The far end of each waiting line only moves towards the reel, so no waiting number ever moves backwards.
- The reel itself only moves left as the fraction grows.
- A number being reeled in stays still until it lifts off, then moves only up and to the right. Its opening bracket travels with it at a fixed distance.

## Author

Ansgar Koops

## License

The code is released under the MIT License; see [LICENSE](LICENSE).
