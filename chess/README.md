# Marble chess cabinet for the Snapmaker U1

A 260 mm chess board in black and white marble with gold veins, set on a
shallow cabinet with a drawer on each player's side. Each drawer holds one
army in a fitted tray. The pieces are medieval: a tower rook, a war-horse
knight in a gold chanfron, a mitred bishop, crowned queen and king, and pawns
with kettle helmets and kite shields.

![The cabinet with both armies set up](docs/img/hero.png)

**Status: first draft, designed and checked on the computer, not yet
printed.** Every part is a watertight solid, the assembled cabinet has no
collisions with the drawers shut or open, every part fits the U1's
270 x 270 mm bed, and every turned piece profile is checked for overhangs
steeper than 45 degrees. The fits (pegs, drawer slide, tray pockets) are
starting values. Print the test tile and a pawn first (step 1 below).

| | |
|---|---|
| ![White's drawer open](docs/img/drawer_open.png) | ![The pieces](docs/img/pieces.png) |

## The design

**Board.** 30 mm squares, a 10 mm border with a gold line and a-h / 1-8
notation in Cinzel, a Roman inscription face. The dark squares and the
border are black marble with gold veins in the style of Nero Portoro: a few
bold veins crossing the board on a diagonal, sister veins that split off and
rejoin them, branches, and fine cracks. One continuous vein field runs under
the whole board, so a vein that crosses a white square reappears on the far
side. The light squares are plain white.

![The board face, flat](docs/img/board_face.png)

The veins are generated, not drawn. Change `VEIN_SEED` in `cad/params.py`
for a different slab; `python3 tools/face_preview.py out.png <seed>` shows a
seed in a second. `GREY_VEINS = True` adds faint grey veins to the white
squares, using the U1's fourth toolhead.

**Printable veins.** Every vein is at least 0.6 mm wide (1.5 line widths)
and every black gap between veins is at least 0.6 mm; anything thinner after
clipping is merged or dropped. Gold specks smaller than 1.2 mm² are removed.

**Cabinet.** 260 x 260 x 37 mm. A plain frame carries the board on its side
walls and a centre divider. The two long sides and both drawer fronts are
3 mm marble panels, printed face down like the board and glued on, so every
outside face matches the top. Each front has a half-oval finger pull with a
gold rim. The drawers slide on the frame floor and stop against the frame.

![The front](docs/img/cabinet_front.png)

**Trays.** Pieces lie on their sides in two rows: pawns in front, the back
rank behind in board order (R N B Q K B N R). Each pocket is cut from the
piece's own shape, so a piece sits in a cradle that follows its outline
with 0.6 mm clearance. A channel runs across the tray where the two rows'
heads meet: press a fingertip in there to lift a piece out. Both drawers
and both trays are the same part.

**Pieces.** Sized for 30 mm squares: king 62 mm tall on a 23 mm base, pawn
34 mm on 17 mm. Gold parts: king's crown, orb, cross and belt; queen's crown
and collar; bishop's cross; knight's chanfron. Under each base is a recess
for two steel washers (M8, pawns M6) and a felt pad, for weight.

## Files

| Path | What it is |
|---|---|
| `stl/` | Every part in print orientation. Multi-colour parts are one STL per colour, all in the same frame |
| `stl/parts.json` | Size and solid volume of every STL |
| `cad/params.py` | Every dimension |
| `cad/marble.py` | The vein generator |
| `cad/board.py` | Board and cladding panels, split by colour |
| `cad/cabinet.py` | Frame, drawer, tray and assembly positions |
| `cad/pieces.py` | The six pieces |
| `tools/build.py` | Rebuilds every STL and image |
| `tools/fitcheck.py` | Assembles everything and checks no two parts collide, drawers open or shut |
| `tools/face_preview.py` | Flat preview of the board face for any seed |
| `tools/render/` | three.js renderer the images come from |

## Print plan

### Filaments

| U1 tool | Filament | Used for |
|---|---|---|
| T1 | Black PLA | Board, panels, frame, drawers, black pieces |
| T2 | White PLA | White squares, white pieces |
| T3 | Silk gold PLA | Veins, notation, trims, crowns |
| T4 | Burgundy (or black) PLA, optional | Trays; or grey veins with `GREY_VEINS` |

Solid volumes, from `stl/parts.json`: board 338 cm³, four panels 95 cm³,
frame 289 cm³, drawers 2 x 110 cm³, trays 2 x 363 cm³, one army about
70 cm³. At 15 % infill a print uses roughly a third to a half of its solid
volume. Gold totals about 15 g, half of it in the board.

### Loading multi-colour parts

Select every STL of one part at once (for example `board_black`,
`board_white`, `board_gold`) and drag them into Snapmaker Orca together.
When it asks whether to load them as one object with several parts, answer
yes. The parts then stay registered; give each its filament.

### Face-down parts: board, panels, test tile

These print upside down: the visible face is the first 1.6 mm on the bed,
so tool changes happen only in those eight layers and the rest prints in
black. The face takes the finish of the plate: a smooth PEI plate gives a
polished-stone gloss; a textured plate gives a satin, honed look.

| Setting | Value |
|---|---|
| Layer height | 0.2 mm, first layer 0.2 mm (the colour depth assumes it) |
| Line width | 0.42 mm, first layer 0.42 mm (wider loses fine veins) |
| First layer speed | slow, 30 mm/s or less |
| Infill | 15 % |
| Supports | none (the pegs grow upward) |
| Ironing | off |
| Bed | clean and degreased; the face is only as good as the plate |

### Steps

1. **Test tile and a pawn.** `test_tile_*` is the a1 corner, 2 x 2 squares
   and border, 70 mm square. Check that the finest veins came through, that
   the white is opaque over the black backing (if it looks grey, raise
   `COLOR_T` to 2.0), and that nothing shifted between colours. Print one
   `pawn_body` to check the helmet brim and shield.
2. **Board.** `board_black`, `board_white`, `board_gold`, face down.
3. **Panels.** `side_right_*`, `side_left_*`, `front_white_*`,
   `front_black_*`: all four fit on one plate, face down.
4. **Frame.** `frame`, upright, one colour.
5. **Drawers.** `drawer` twice, upright. Both fit on one plate.
6. **Trays.** `tray` twice, upright. Both fit on one plate.
7. **Pieces.** Per army: `pawn_body` x 8, `rook_body` x 2, `knight_*` x 2,
   `bishop_*` x 2, `queen_*` x 1, `king_*` x 1, upright, no supports. Both
   armies fit on one plate: give the bodies black or white and the gold
   parts gold.

### Assembly

1. Glue the side panels to the frame's side walls. The three pegs on each
   panel find their holes; the long edges sit flush with the frame floor.
   The panels are not handed: `side_right` and `side_left` differ only in
   their veins.
2. Glue each drawer front to a drawer. Its two pegs go into the front wall;
   line up the finger notches.
3. Set the board on the frame: four pegs drop into the side walls. Glue it
   or leave it loose so it lifts off.
4. Drop a tray into each drawer and slide the drawers in.
5. Optional: two washers in each base recess, glued, then a self-adhesive
   felt dot (about 20 mm, 15 mm for pawns) over the base.

## Rebuilding

```
pip install manifold3d shapely trimesh matplotlib
python3 tools/build.py                 # STLs + images
python3 tools/build.py --no-render     # STLs only
python3 tools/fitcheck.py              # collision check of the assembly
(cd tools/render && npm install)       # needed once for the images
```

## Open questions for the next round

- The pieces are turned and extruded shapes, not sculpted figures. They read
  as medieval, but they have no faces, chain mail or cloth folds. For
  sculpted figures, sculpt them in Blender or Nomad, or use a downloaded
  set; the tray pockets regenerate from whatever shapes `cad/pieces.py`
  returns, provided the bases stay within the sizes in `params.PIECES`.
- 30 mm squares are the largest that keep the board in one print. Bigger
  squares (35 to 40 mm) mean printing the board and frame in four quarters.
- The cabinet is 37 mm tall because the pieces lie down. Standing pieces
  would need about 75 mm.
