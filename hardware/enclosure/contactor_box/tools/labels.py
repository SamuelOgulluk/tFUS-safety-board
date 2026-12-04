"""Warning labels for the contactor box and both ends of the J25 cable: A4 sheet, print at 100 %, cut out and stick.
Usage (from this folder): python labels.py [output.pdf]"""
import sys
import pymupdf

MM = 72 / 25.4
RED, BLACK, WHITE = (0.75, 0, 0), (0, 0, 0), (1, 1, 1)
out = sys.argv[1] if len(sys.argv) > 1 else '../drawings/warning_labels.pdf'
doc = pymupdf.open()
page = doc.new_page(width=210 * MM, height=297 * MM)


def label(x, y, w, h, title, lines):
    r = pymupdf.Rect(x * MM, y * MM, (x + w) * MM, (y + h) * MM)
    head = pymupdf.Rect(r.x0, r.y0, r.x1, r.y0 + 0.42 * h * MM)
    page.draw_rect(head, color=RED, fill=RED, width=0)
    page.draw_rect(r, color=RED, width=1.5)

    def center(text, cy, height, color):
        size = height * MM / 0.72
        width = pymupdf.get_text_length(text, fontname='hebo', fontsize=size)
        size *= min(1.0, (w - 3) * MM / width)
        width = pymupdf.get_text_length(text, fontname='hebo', fontsize=size)
        page.insert_text(((r.x0 + r.x1 - width) / 2, cy * MM + 0.36 * size), text, fontname='hebo', fontsize=size, color=color)

    center(title, y + 0.21 * h, 0.22 * h, WHITE)
    step = 0.58 * h / len(lines)
    for i, text in enumerate(lines):
        center(text, y + 0.42 * h + (i + 0.5) * step, min(0.6 * step, 0.18 * h), BLACK)


page.insert_text((15 * MM, 15 * MM), 'Print at 100 % (A4). Check: the box label is 80 mm wide.', fontname='helv', fontsize=10)
# front wall of the contactor box, next to the BNC jack
label(15, 25, 80, 30, '12 V COIL INPUT', ['FROM J25 OF THE SAFETY BOARD ONLY', 'NOT AN RF OR GATE CONNECTOR'])
# flags for the two ends of the cable: fold around the cable along the middle line
for k, end in enumerate(('BOARD END: J25', 'BOX END: COIL INPUT')):
    y = 70 + k * 35
    for j in range(2):
        label(15 + j * 40, y, 40, 22, '12 V - J25 CABLE', [end, 'NO OTHER SOCKET'])
    page.draw_line((55 * MM, (y - 3) * MM), (55 * MM, (y + 25) * MM), color=BLACK, dashes='[2 2] 0', width=0.5)
doc.save(out)
print('saved', out)
