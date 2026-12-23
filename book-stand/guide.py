"""Full-size case gauge and assembly drawings for the printed stand."""

from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

import pymupdf
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import landscape, letter
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas

HERE = Path(__file__).resolve().parent
ink, teal, pale, orange, grey = ("#173039", "#106961", "#daf0e9", "#b55214", "#50666a")
w, h = landscape(letter)
c = canvas.Canvas(str(HERE / "Fit and assembly.pdf"), pagesize=(w, h), invariant=True)
c.setTitle("P1S book scanning stand | Phone fit and assembly")
c.setAuthor("Book scanning stand")


def text(x, y, msg, size=11, color=ink, bold=False):
    c.setFillColor(HexColor(color))
    c.setFont("Helvetica-Bold" if bold else "Helvetica", size)
    assert x * mm + c.stringWidth(msg) < w - 9 * mm, msg
    c.drawString(x * mm, h - y * mm, msg)


def line(x1, y1, x2, y2, color=ink, thick=0.7):
    c.setLineWidth(thick)
    c.setStrokeColor(HexColor(color))
    c.line(x1 * mm, h - y1 * mm, x2 * mm, h - y2 * mm)


def rect(x, y, width, height, fill=None, stroke=ink, r=0):
    c.setLineWidth(0.8)
    c.setStrokeColor(HexColor(stroke))
    c.setFillColor(HexColor(fill or "#ffffff"))
    c.roundRect(
        x * mm,
        h - (y + height) * mm,
        width * mm,
        height * mm,
        r * mm,
        stroke=1,
        fill=int(bool(fill)),
    )


def heading(n, title, sub):
    text(14, 18, title, 22, ink, True)
    text(14, 27, sub, 11, grey)
    line(14, 33, 265, 33, teal, 1.5)
    line(14, 198, 265, 198, "#adc2bf")
    text(
        14, 204, "BOOK SCANNING STAND     /     P1S     /     PROTOTYPE", 9, teal, True
    )
    text(250, 204, f"{n}   /   7", 9, grey, True)


def steps(x, y, items):
    for i, msg in enumerate(items, 1):
        text(x, y + 8 * i, str(i), 10, teal, True)
        text(x + 7, y + 8 * i, msg, 10.5)


def dot(x, y, r=1.4, color=ink):
    c.setFillColor(HexColor(color))
    c.circle(x * mm, h - y * mm, r * mm, fill=1, stroke=0)


def gauge():
    heading(
        2,
        "Will the phone fit?",
        "Print this page at actual size on landscape US Letter paper. Disable scaling. Check the 100 mm line below.",
    )
    x, y = 20, 50
    rect(x, y, 185, 95, None, teal)
    rect(x + 4, y + 3, 57, 93, pale, teal, 1.5)
    c.setDash(4, 3)
    line(x + 115, y, x + 115, y + 55, grey)
    line(x, y + 55, x + 115, y + 55, grey)
    c.setDash()
    text(x, 45, "Align the top and left edges here.", 10, teal, True)
    text(33, 76, "Camera opening", 11, teal, True)
    text(36, 83, "57 × 93 mm", 10, teal)
    text(88, 101, "Smallest phone", 10, grey)
    text(150, 140, "Largest phone", 10, teal, True)
    for k in range(0, 186, 5):
        line(x + k, 145, x + k, 145 + (3 if k % 10 == 0 else 1.5), grey)
        if k % 20 == 0:
            text(x + k - 2, 153, str(k), 8, grey)
    for k in range(0, 96, 5):
        line(205, y + k, 205 + (3 if k % 10 == 0 else 1.5), y + k, grey)
        if k % 20 == 0:
            text(210, y + k + 1, str(k), 8, grey)
    text(221, 53, "Outside size", 11, teal, True)
    for i, t in enumerate(
        ["Length 115–185 mm", "Width 55–95 mm", "Body up to 18 mm", "Bump up to 8 mm"]
    ):
        text(221, 62 + i * 7, t, 10)
    text(221, 104, "Include the case.", 10, ink, True)
    for i, t in enumerate(
        [
            "Measure the bump",
            "from the flat back.",
            "Check for buttons",
            "at both stops.",
        ]
    ):
        text(221, 112 + i * 6, t, 10, grey)
    steps(
        14,
        156,
        [
            "Place the phone screen up with the camera end on the left.",
            "Align the case with the upper left corner of the large outline.",
            "Check that the entire camera bump fits inside the green area.",
            "Check the actual fit on the tray before mounting the arm.",
        ],
    )
    line(160, 177, 260, 177, ink, 1.3)
    for k in [160, 260]:
        line(k, 174, k, 180, ink, 1.3)
    text(188, 187, "100 mm at actual size", 10, ink, True)
    c.showPage()


def compare():
    text(13, 16, "Three ways to store a book scanner", 22, ink, True)
    text(
        13,
        24,
        "P1S   /   PLA   /   0.4 mm     •     Each stand gives about 15 inches above a 2-inch book at setting 17.",
        11,
        grey,
    )
    options = [
        (
            "Shelf",
            "Five sections",
            "26 × 15 × 5.4 in",
            "1,042 g    /    23 h 34 min",
            "Lift off the arm, post and feet.",
            "Best for frequent use.",
        ),
        (
            "Pack",
            "Eight sections",
            "17 × 12.1 × 6.7 in",
            "1,103 g    /    24 h 12 min",
            "The rail and post split further.",
            "Check the bag opening.",
        ),
        (
            "Fold",
            "One connected frame",
            "26.1 × 31 × 4.8 in",
            "1,035 g    /    23 h 47 min",
            "Swing up the arm and feet.",
            "Use hex keys. Support it upright.",
        ),
    ]
    for i, (name, n, size, usage, action, tip) in enumerate(options):
        x = 13 + 86 * i
        rect(x, 30, 81, 163, "#f1f3f1", "#f1f3f1", 3)
        text(x + 4, 39, name, 15, teal, True)
        text(x + 4, 46, n, 10, ink, True)
        for v, top, bottom in [("stand", 48, 101), ("stored", 103, 148)]:
            c.saveState()
            clip = c.beginPath()
            clip.rect((x + 1) * mm, h - bottom * mm, 79 * mm, (bottom - top) * mm)
            c.clipPath(clip, stroke=0)
            d = 65 if v == "stand" else (50 if name == "Fold" else 65)
            c.drawImage(
                str(HERE / "views" / f"{name}-{v}.png"),
                (x + (81 - d) / 2) * mm,
                h - ((top + bottom) / 2 + d * 450 / 946) * mm,
                d * mm,
                d * 900 / 946 * mm,
            )
            c.restoreState()
        line(x + 4, 102, x + 77, 102, "#c4d4d3")
        text(x + 4, 110, "STORED", 8, teal, True)
        text(x + 4, 156, size, 12, teal, True)
        text(x + 4, 165, usage, 10, ink, True)
        text(x + 4, 176, action, 10)
        text(x + 4, 184, tip, 10)
    text(
        13,
        204,
        "Print one design. Add 53 g and 87 min for the shared fit test. These are slicer estimates. No physical load test yet.",
        10,
        grey,
    )
    text(250, 204, "1   /   7", 9, grey, True)
    c.showPage()


def hardware():
    heading(
        3,
        "Check the hardware first",
        "Use flat-head hex socket screws. Measure from the flat top of each head to its tip. Use one matching hex nut per screw.",
    )
    text(14, 45, "Shared fit plate 00", 15, teal, True)
    with ZipFile(HERE / "Print/Shelf/P1S-00-Fit.3mf") as archive:
        img = ImageReader(BytesIO(archive.read("Metadata/plate_1.png")))
    c.drawImage(img, 18 * mm, h - 136 * mm, 104 * mm, 104 * mm, mask="auto")
    for x, t in [(15, "M5 × 20"), (60, "M4 × 16"), (100, "M4 × 20")]:
        text(x, 135, t, 10, teal, True)
    text(14, 144, "Middle two rows, from left to right", 10, grey)
    steps(
        14,
        149,
        [
            "Fit each screw through the matching pair.",
            "Feed the center nut through its side slot.",
            "Check that the heads seat without force.",
            "Remove the hardware for the full build.",
        ],
    )
    text(145, 45, "Select one column", 15, teal, True)
    for i, row in enumerate(
        [
            ("Part", "Shelf", "Pack", "Fold"),
            ("M5 × 20 mm", 10, 6, 12),
            ("M4 × 20 mm", 8, 0, 12),
            ("M4 × 16 mm", 16, 16, 16),
            ("M5 nuts", 10, 6, 12),
            ("M4 nuts", 24, 16, 28),
        ]
    ):
        y = 58 + i * 9
        for x, item in zip([145, 195, 220, 245], row):
            text(x, y, str(item), 10, teal if i == 0 else ink, i == 0)
        line(145, y + 3, 263, y + 3, "#ccd8d8")
    text(145, 118, "Check the sliding joints", 13, teal, True)
    steps(
        145,
        122,
        [
            "Fit the front bar into the rectangular socket.",
            "For Shelf or Pack, fit the rear foot key into its slot.",
            "Slide the rear groove over the M5 sample.",
        ],
    )
    text(145, 157, "Fold only needs the screw and post fit checks.", 10, grey)
    text(145, 168, "Stop if a joint binds or has excessive play.", 10, ink, True)
    text(145, 177, "Use plates 01 to 05 from one folder only.", 10)
    text(145, 185, "Keep the scale at 100% and the saved orientation.", 10)
    c.showPage()


def base():
    heading(
        4,
        "Assemble the long sections once",
        "Face the open front. Start all screws in a joint before you tighten them by hand. Stop if a nut spins or the PLA cracks.",
    )
    text(14, 46, "Rail and feet from above", 14, teal, True)
    for x in [16, 55, 94]:
        rect(x, 54, 39, 13, "#e2e8ea", grey)
    for x in [16, 126]:
        for y in [67, 94]:
            rect(x, y, 7, 27, "#e2e8ea", grey)
        rect(x, 86, 7, 16, orange, orange, 0.6)
        for sign in (-1, 1):
            dot(x + 1.8, 94 + sign * 2.5, 0.7, "#ffffff")
            dot(x + 5.2, 94 + sign * 6, 0.7, "#ffffff")
    for x in [55, 94]:
        rect(x - 6, 54.5, 12, 12, teal, teal, 1)
        for dx in [-3, 3]:
            for dy in [-4, 4]:
                dot(x + dx, 60.5 + dy, 0.8, "#ffffff")
    rect(80, 54, 6, 13, ink)
    text(57, 75, "Hub socket", 9, ink, True)
    line(76, 73, 83, 64)
    text(31, 85, "Square links for Shelf and Fold", 10, teal, True)
    text(31, 95, "Long plates for all three designs", 10, orange, True)
    text(57, 114, "Open front", 10, grey)
    steps(
        14,
        123,
        [
            "Place each toe in front of a heel.",
            "Set a long plate over each foot seam.",
            "Align the wider hole spacing on the right.",
            "Insert four M4 × 16 screws per foot from below.",
            "Seat the nuts in the top pockets.",
            "For Shelf and Fold, set a link over each rail seam.",
            "Fit four M4 × 20 screws per link from below.",
        ],
    )
    text(14, 189, "Pack uses slide joints at both rail seams.", 10, grey)
    text(149, 46, "Post viewed from the right", 14, teal, True)
    for y, dy in [(53, 24), (77, 37), (114, 34)]:
        rect(153, y, 17, dy, "#e2e8ea", grey)
    for i in range(12):
        dot(161.5, 56 + i * 4.6, 0.7)
    for y in [77, 114]:
        for dx in (-5, 5):
            for dy in (-5, 5):
                dot(161.5 + dx, y + dy, 1.3, teal)
    for y, t in [(65, "Upper"), (96, "Middle"), (135, "Lower")]:
        text(176, y, t, 10, ink, True)
    for y, t in [(77, "All versions"), (114, "Shelf and Fold only")]:
        line(171, y, 177, y, teal)
        text(179, y + 1, t, 9, teal)
    text(176, 143, "Plain end down", 10, grey)
    text(149, 158, "Put the slotted splice plates on the left.", 10)
    text(149, 165, "Use four M5 × 20 screws per splice from the right.", 10)
    text(149, 172, "Seat each nut in the splice on the left.", 10)
    text(149, 181, "Shelf and Fold have 5 upper and 7 middle holes.", 10, grey)
    text(149, 188, "Pack has 6 each. Its lower section is a socket.", 10, grey)
    c.showPage()


def slide():
    heading(
        5,
        "Shelf and Pack    /    Slide the parts together",
        "The two M5 screws stay in the height shoe when you store the stand. For Fold, use page 6 instead.",
    )
    text(14, 46, "Set the shoe on the right face", 14, teal, True)
    rect(95, 54, 18, 78, "#e2e8ea", grey)
    rect(97, 78, 14, 19, orange, orange, 1)
    for i in range(12):
        y = 58 + 6.3 * i
        dot(104, y, 1.75 if i in (4, 6) else 0.85, ink)
        text(116, y + 1, str(21 - i), 8, grey)
    text(16, 61, "Right side of post", 10, grey)
    text(16, 76, "Upper screw at 17", 11, teal, True)
    text(16, 87, "One unused hole", 10, grey)
    text(16, 99, "Lower screw at 15", 11, teal, True)
    for y, y2 in [(76, 83.2), (87, 89.5), (99, 95.8)]:
        line(55, y - 1, 102, y2, teal)
    text(16, 118, "The numbers appear in the viewer.", 10, grey)
    text(16, 125, "Count down from 21 on the print.", 10, grey)
    steps(
        14,
        136,
        [
            "Use the narrow face against the post.",
            "Put two M5 nuts in the left pockets.",
            "Align the shoe with the top hole at 17.",
            "Fit two M5 × 20 screws from the right.",
            "Check that both heads sit below the surface.",
        ],
    )
    text(14, 189, "To change height, remove the empty arm first.", 10, ink, True)
    text(146, 46, "Daily setup", 14, teal, True)
    steps(
        146,
        51,
        [
            "For Pack, lower the wings into the center hub.",
            "Slide each foot down into the end of its wing.",
            "Seat all the base parts flat on the table.",
            "Insert the post with the shoe facing right.",
            "For Pack, insert the upper post into the lower socket.",
            "On first use, fit the tray as shown on page 7.",
            "Lower the arm groove over the shoe until it stops.",
        ],
    )
    text(146, 121, "Take it apart", 14, teal, True)
    steps(
        146,
        126,
        [
            "Remove the phone.",
            "Hold the post down with one hand.",
            "Lift the arm straight up about 90 mm.",
            "Move the arm to the right.",
            "Lift out the post sections and the feet.",
            "For Pack, lift the wings out of the hub.",
        ],
    )
    text(146, 187, "Keep the tray attached. Leave all screws in place.", 10, ink, True)
    c.showPage()


def fold():
    heading(
        6,
        "Fold    /    Keep the hinges attached",
        "For storage, set the upper arm screw to 17. Remove the phone. Support the frame and arm each time you loosen a hinge.",
    )
    text(14, 45, "Hinges from the right", 14, teal, True)
    from math import cos, pi, sin

    for x, y, sign, title in [(47, 81, 1, "Foot"), (110, 81, -1, "Arm")]:
        rect(x - 22, y - 23, 44, 46, "#e2e8ea", grey, 4)
        for i in range(30):
            t = i * pi / 60
            u = (i + 1) * pi / 60
            line(
                x - sign * 16 * sin(t),
                y - sign * 16 * cos(t),
                x - sign * 16 * sin(u),
                y - sign * 16 * cos(u),
                teal,
                6,
            )
        dot(x, y, 2.5, ink)
        dot(x, y - sign * 16, 2.5, orange)
        text(x - 6, 112, title, 11, ink, True)
    text(14, 123, "Black dots are pivots. Orange dots move in the slots.", 10, grey)
    text(14, 130, "The diagrams show the open position for scanning.", 10, grey)
    steps(
        14,
        135,
        [
            "Fit the post into the hub with the splices on the left.",
            "Install two M5 × 20 screws through the hub from the right.",
            "Insert the nuts through the holes on the left.",
            "Fit both foot hinges to the right of the wing tabs.",
            "Fit two M4 × 20 screws per hinge from the right.",
            "Put the nuts in the wing tabs on the left.",
        ],
    )
    text(148, 45, "Mount the arm", 14, teal, True)
    steps(
        148,
        49,
        [
            "Count the highest center hole as 21.",
            "Put M5 nuts in adjacent left pockets at 17 and 16.",
            "Hold the arm on the right with its straight edge up.",
            "Fit two M5 × 20 screws through the arm.",
            "Tighten both screws with the arm horizontal.",
            "Install the tray as shown on page 7.",
        ],
    )
    text(148, 111, "Fold for storage", 14, teal, True)
    steps(
        148,
        115,
        [
            "Remove the phone. Check that the top screw is at 17.",
            "Support the arm as you loosen its screws slightly.",
            "Swing the tray up until the slot reaches its stop.",
            "Tighten both screws again.",
            "Repeat this motion at each foot hinge.",
            "Support the folded frame in a slot or lay it flat.",
        ],
    )
    text(148, 175, "To open, lower the feet first. Tighten each hinge.", 10)
    text(148, 182, "Lower the arm. Tighten both screws before loading.", 10)
    text(148, 190, "Friction holds the joints. There is no latch.", 10, orange, True)
    c.showPage()


def tray():
    heading(
        7,
        "Fit the tray and check the load",
        "Use eight M4 × 16 screws and eight M4 nuts for the tray, stops and keeper. Fit the phone at table height first.",
    )
    text(14, 46, "Tray viewed from above", 14, teal, True)
    rect(58, 54, 32, 30, pale, teal)
    rect(27, 78, 91, 66, pale, teal, 3)
    rect(32, 89, 24, 40, "#ffffff", teal, 1)
    rect(31, 87, 68, 35, None, ink, 4)
    rect(64, 79, 6, 64, orange, orange, 1)
    rect(55, 123, 25, 8, orange, orange, 1)
    rect(100, 89, 8, 17, orange, orange, 1)
    for x, y in [
        (74, 60),
        (74, 71),
        (67, 83),
        (67, 140),
        (59, 128),
        (76, 128),
        (105, 93),
        (105, 102),
    ]:
        dot(x, y, 1.2, ink)
    text(36, 109, "Camera", 9, teal, True)
    text(85, 138, "Front", 9, grey)
    text(93, 63, "To the arm", 10, grey)
    text(76, 84, "Pivot", 9, grey)
    text(14, 155, "Fit the two stops first", 12, teal, True)
    steps(
        14,
        157,
        [
            "Use two screws per stop with nuts under the tray.",
            "Fit the phone screen up with the camera end left.",
            "Leave a small gap at the buttons and the case.",
            "Remove the phone before tightening the stops.",
        ],
    )
    text(145, 46, "Fit the keeper and arm", 14, teal, True)
    steps(
        145,
        50,
        [
            "Insert two nuts under the raised tray posts.",
            "Set the keeper over the posts with its slot in front.",
            "Install two screws from above.",
            "Adjust the heads so the bar swings with light friction.",
            "Swing the bar right to open it.",
            "Check that the front slot catches under the head.",
            "Slide two nuts into the right side of the arm tip.",
            "Place the tray tongue on the arm.",
            "Fit the last two screws from above.",
        ],
    )
    text(145, 135, "Before the first scan", 14, teal, True)
    steps(
        145,
        138,
        [
            "Test with a dummy of the same size and weight.",
            "Check for rocking, movement or increasing sag.",
            "Stop if any joint shifts or the arm drops.",
            "Load the phone only after this check.",
            "Close the bar. Check that the camera view is clear.",
            "Measure from the lens to the highest page.",
        ],
    )
    c.showPage()


if __name__ == "__main__":
    compare()
    gauge()
    hardware()
    base()
    slide()
    fold()
    tray()
    c.save()
    with pymupdf.open(HERE / "Fit and assembly.pdf") as doc:
        doc[0].get_pixmap(matrix=pymupdf.Matrix(2, 2)).save(HERE / "stand.png")
