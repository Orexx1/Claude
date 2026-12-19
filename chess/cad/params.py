"""Every dimension of the chess cabinet, in millimetres.

Coordinates: x runs along the files (a to h), y along the ranks (1 to 8),
z up. White sits at -y, Black at +y. The box is centred on the origin.

Printer: Snapmaker U1, 270 x 270 x 270 mm, four toolheads.
"""

# ------------------------------------------------------------------ board
SQUARE = 30.0            # side of one square
BORDER = 10.0            # frame around the 8 x 8 field
BOARD = 8 * SQUARE + 2 * BORDER      # 260: fits the 270 mm bed with 5 mm to spare
BOARD_T = 5.0            # board plate thickness
COLOR_T = 1.6            # depth of the coloured face (8 layers at 0.2)
EDGE_CHAMFER = 0.8       # chamfer on the top edge of the board
RIM_W = 0.9              # gold line around the playing field
RIM_GAP = 1.4            # black gap between the field and the gold line
LABEL_H = 5.6            # cap height of the a-h / 1-8 notation

# ------------------------------------------------------------------ marble
MIN_FEATURE = 0.6        # narrowest gold vein or black gap kept (1.5 line widths)
MIN_ISLAND = 1.2         # gold specks smaller than this (mm^2) are dropped
VEIN_SEED = 7            # change for a different vein pattern
GREY_VEINS = False       # True: faint grey veins in the white squares (4th tool)

# ------------------------------------------------------------------ cabinet
PANEL_T = 3.0            # marble cladding: side panels and drawer fronts
FRAME = BOARD - 2 * PANEL_T          # 254: outer size of the printed frame
WALL = 5.0               # frame side walls
FLOOR = 3.0              # frame floor
DIVIDER = 3.0            # wall between the two drawer bays
BAY_H = 29.3             # height of a drawer bay, floor to board
FRAME_H = FLOOR + BAY_H  # 32.3: top of the frame, where the board sits
CLEAR = 0.5              # drawer clearance each side, in the bay
FACE_GAP = 0.4           # gap around each drawer front

# ------------------------------------------------------------------ drawer
DRAWER_WALL = 2.0
DRAWER_FRONT_WALL = 4.0  # thicker: takes the pegs of the marble front
DRAWER_FLOOR = 2.0
DRAWER_H = BAY_H - 0.8
PULL_W = 38.0            # finger notch in the drawer front
PULL_D = 11.0

# ------------------------------------------------------------------ pieces
# base diameter, overall height; sized for 30 mm squares (king base 77 %)
PIECES = {
    "pawn":   (17.0, 34.0),
    "rook":   (20.0, 40.0),
    "knight": (20.0, 46.0),
    "bishop": (20.0, 50.0),
    "queen":  (22.0, 56.0),
    "king":   (23.0, 62.0),
}
PLINTH_H = 5.0
TRAY_CLEAR = 0.6         # gap around each piece in its tray pocket
WEIGHT_POCKET = True     # recess under each base for steel washers + felt
# washer recess: (diameter, depth); M8 washers (16 x 1.6) x2, pawns M6 (12 x 1.6) x2
POCKET = {"pawn": (12.5, 3.4), "default": (16.5, 3.4)}

# ------------------------------------------------------------------ joints
PEG_D = 3.0
PEG_HOLE_D = 3.4
PEG_L = 3.0
