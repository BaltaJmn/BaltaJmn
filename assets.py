#!/usr/bin/env python3
"""Draws the pictures of baltajmn.dev from the app repos that sit next to this one. Runs on the Mac only (needs Pillow and
those repos); build.py, which also runs every day on the server, only links to the files.

New app: add it to PENDING and SAYS in build.py, run `python3 assets.py` and commit the new file in i/.
New entry in FEATURED: add its three captures to SHOTS here too.
Usage: python3 assets.py
"""
import os
from PIL import Image, ImageDraw, ImageFont
import build

HERE = os.path.dirname(os.path.abspath(__file__))
REPOS = os.path.dirname(HERE)
ICONS = '/Assets.xcassets/AppIcon.appiconset'
# Where the Xcode project is, for the apps whose folder is not <Name>/<Name>
FOLDER = {'Noventa': 'Noventa/App', 'FlowTime': 'FlowTime-Pomodoro/iosApp/iosApp', 'Chroma': 'color/iosApp/iosApp', 'Quilt': 'HabitTracker/iosApp/iosApp',
          'MoodTraker': 'MoodTraker/iosApp/iosApp', 'Sleeper': 'Sleeper/iosApp/iosApp', 'Bobbin': 'bullet/iosApp/iosApp',
          'Lane Judge': 'LaneJudge/LaneJudge', 'Crooked Line': 'CrookedLine/CrookedLine', 'Hawkspan': 'Yardwell/Yardwell',
          'Humlark': 'Humwell/Humwell', 'Ledgerleaf': 'Bondwell/Bondwell'}
OTHER = {'Test4Test': 'Test4Test/branding/out/icon-512.png'}
# Raw captures of the FEATURED apps, in the order of their `shots` texts in build.py. Never one with a price.
SHOTS = {'Drumwell': ('Drumwell', '01-head', '04-kit', '03-pitch'), 'Kinnor': ('Kinnor', '01-lyre-harp', '06-welcome', '03-sweep'),
         'Clearwell': ('Clearwell', '08-home-empty', '10-home-icons', '01-page'), 'Tilewell': ('Tilewell', '01-drag', '02-tiles', '07-spelling'),
         'Globelet': ('Globelet', '01-video', '02-panorama', '03-tunnel'), 'FlowTime': ('FlowTime-Pomodoro', '01_focus', '02_dark', '03_stats'),
         'MoodTraker': ('MoodTraker', '01-hoy', '02-ano', '07-widget')}


def icon(name):
    if name in OTHER:
        return Image.open(f'{REPOS}/{OTHER[name]}').convert('RGB')
    folder = f"{REPOS}/{FOLDER.get(name, name + '/' + name)}{ICONS}"
    return max((Image.open(f'{folder}/{f}') for f in os.listdir(folder) if f.endswith('.png')), key=lambda i: i.size).convert('RGB')


def rounded(im, side):
    im = im.resize((side, side), Image.LANCZOS)
    mask = Image.new('L', (side * 4, side * 4))
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, side * 4 - 1, side * 4 - 1), side * 4 * .23, fill=255)
    im.putalpha(mask.resize((side, side), Image.LANCZOS))
    return im


def card(path, name, rest, icons):
    """The picture shown when a page is shared: its icons and its sentence."""
    im, d = Image.new('RGB', (1200, 630), '#fff'), None
    d = ImageDraw.Draw(im)
    for i, x in enumerate(icons):
        im.paste(x, (80 + i * (x.width + 24), 122), x)
    font = ImageFont.truetype(f'{REPOS}/Exertional/Exertional/Fonts/PublicSans-Medium.ttf', 76)
    x, y = 80, 340
    for word, color in [(name, '#000')] + [(w, '#6e6e6e') for w in rest.split()]:
        if x + d.textlength(word, font) > 1120:
            x, y = 80, y + 90
        d.text((x, y), word, color, font)
        x += d.textlength(word + ' ', font)
    im.save(path, optimize=True)


if __name__ == '__main__':
    os.chdir(HERE)
    for d in ('i', 'og'):
        os.makedirs(d, exist_ok=True)
    apps = build.APPS + build.PENDING
    for a in apps:
        icon(a[0]).resize((128, 128), Image.LANCZOS).save(f'i/{build.slug(a[0])}.webp', quality=86, method=6)
    for name, (repo, *files) in SHOTS.items():
        for n, f in enumerate(files, 1):
            im = Image.open(f'{REPOS}/{repo}/store/screenshots/raw/iphone/en-US/{f}.png').convert('RGB')
            im.resize((680, round(680 * im.height / im.width)), Image.LANCZOS).save(f'{build.slug(name)}/{n}.webp', quality=80, method=6)
        card(f'og/{build.slug(name)}.png', name, build.says(name), [rounded(icon(name), 168)])
    card('og/index.png', 'BaltaJmn', 'makes small apps that do one job each.', [rounded(icon(n), 128) for n in list(build.FEATURED)[:7]])
    Image.open(f'{REPOS}/gk/contenido/perfil/avatar.jpg').resize((180, 180), Image.LANCZOS).save('icon-180.png', optimize=True)
    print(len(apps), 'icons,', len(SHOTS), 'apps with captures')
