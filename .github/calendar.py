"""Render only the contribution squares visible to signed-out visitors."""
from datetime import date, timedelta
from html.parser import HTMLParser
from pathlib import Path
from urllib.request import urlopen
import re


class Calendar(HTMLParser):
    def __init__(self):
        super().__init__()
        self.days = {}

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "td" and "data-date" in a and "data-level" in a:
            self.days[date.fromisoformat(a["data-date"])] = int(a["data-level"])


with urlopen("https://github.com/users/dsampath/contributions", timeout=30) as response:
    html = response.read().decode()
parser = Calendar()
parser.feed(html)
days = sorted(parser.days.items())
total = re.search(r'([0-9,]+)\s+contributions?\s+in the last year', html)
if not (total and 365 <= len(days) <= 372 and all(0 <= v <= 4 for _, v in days)
        and (days[-1][0] - days[0][0]).days == len(days) - 1):
    raise ValueError("Unexpected GitHub calendar, retaining previous image")

start = days[0][0] - timedelta(days=(days[0][0].weekday() + 1) % 7)
width = ((days[-1][0] - start).days // 7 + 1) * 14 + 39
svg = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} 147" width="{width}" role="img">',
       f'<title>{total[1]} GitHub contributions in the last year</title>',
       '<style>text{font:12px sans-serif;fill:#59636e}']
for mode, palette in enumerate(["eff2f5 aceebb 4ac26b 2da44e 116329",
                                "151b23 033a16 196c2e 2ea043 56d364"]):
    if mode:
        svg.append('@media(prefers-color-scheme:dark){text{fill:#9198a1}')
    for i, color in enumerate(palette.split()):
        svg.append(f'.l{i}{{fill:#{color}}}')
svg.append('}</style>')


def label(x, y, text):
    svg.append(f'<text x="{x}" y="{y}">{text}</text>')


def square(x, y, level):
    svg.append(f'<rect x="{x}" y="{y}" width="11" height="11" rx="2" class="l{level}"/>')


for i, name in enumerate(["Mon", "Wed", "Fri"]):
    label(0, 44 + 28 * i, name)
for day, level in days:
    week, row = divmod((day - start).days, 7)
    x = 39 + week * 14
    if row == 0 and day.day <= 7 and x + 28 <= width:
        label(x, 13, day.strftime("%b"))
    square(x, 21 + row * 14, level)
label(0, 140, f"{total[1]} contributions in the last year")
label(width - 143, 140, "Less")
for i in range(5):
    square(width - 110 + 14 * i, 130, i)
label(width - 35, 140, "More")
svg.append('</svg>')
Path("contributions.svg").write_text("\n".join(svg) + "\n")

# Stack the same weeks in two rows for narrow screens.
split = 27
mobile_width = 39 + split * 14
mobile = svg[:svg.index('}</style>') + 1]
mobile[0] = mobile[0].replace(f'{width} 147', f'{mobile_width} 284').replace(
    f'width="{width}"', f'width="{mobile_width}"')
svg = mobile
for panel in range(2):
    offset = panel * 134
    for i, name in enumerate(["Mon", "Wed", "Fri"]):
        label(0, offset + 44 + 28 * i, name)
    for day, level in days:
        week, row = divmod((day - start).days, 7)
        if week // split != panel:
            continue
        x = 39 + week % split * 14
        if row == 0 and (week % split == 0 or (day.day <= 7 and week % split >= 3)) and x + 28 <= mobile_width:
            label(x, offset + 13, day.strftime("%b"))
        square(x, offset + 21 + row * 14, level)
label(0, 277, f"{total[1]} contributions in the last year")
label(mobile_width - 143, 277, "Less")
for i in range(5):
    square(mobile_width - 110 + 14 * i, 267, i)
label(mobile_width - 35, 277, "More")
svg.append('</svg>')
Path("contributions-mobile.svg").write_text("\n".join(svg) + "\n")
