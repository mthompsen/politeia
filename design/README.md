# Politeia design reference

Source: Claude Design canvas "Politeia site design" (https://claude.ai/artifact/1JBfvUK5zz6JQj1ykuPvLr).
The three `.dc.html` files here are the artboards: `Main` (landing), `Quiz` (question screen),
`Results`. They use a templating runtime you do not have; read them as layout and style specs and
rebuild them in the site's own TypeScript + HTML. Placeholder data in them is illustrative only.

If the human has edited the canvas, an updated export may be dropped here; the newest files win.

## Tokens

| token | value | use |
|---|---|---|
| ground | #F6F5F1 | page background |
| surface | #FFFFFF | cards |
| ink | #1A1D29 | text, primary button |
| ink-2 | #3F4354 | body copy |
| muted | #5A5E6E | captions (passes 4.5:1 on ground) |
| rule | #D9D6CC | borders |
| track | #ECEAE3 | bar tracks |
| porphyry | #8A2C3B | accent, labels, genus bars, selection |
| teal | #2D5F6E | philosopher-match bars |
| bronze | #D9A441 / #8C6A1F | comparison philosopher marker |
| note | #EEF3F4 | confidence callout |

Type: EB Garamond 500/600 for display (h1 56-64px, h2 28-40px, names 21-22px);
Inter 400/500/600 for UI and body (16-19px body, 13-15px captions; small caps labels at 13px,
600, letter-spacing 0.12-0.14em, uppercase). Max content width 1120px (quiz 800px). Radii 6px buttons,
8-10px cards. Touch targets at least 44px. Fully responsive; grids collapse with auto-fit.

## Behaviour notes

- Question screen: one item at a time, progress bar with aria attributes, options are real
  buttons with aria-pressed, "None of these fits" escape, Back always available.
- Results: nearest philosophers with distances and genus, genus probabilities, per-dimension dot
  plot (you vs. nearest match), "where you depart" prose, confidence and no-fit messaging,
  share link encodes answers in the URL fragment (no server).
- No emoji, no gradients, no tracking.
