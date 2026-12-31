#!/usr/bin/env python3
"""Builds https://baltajmn.dev/ (GitHub Pages) and the GitHub profile README from one list.

Since 30-12-2026 the front page is one sentence per app (SAYS), with its icon inside the text: every app does one job, so it
gets one sentence. The site is also written to be quoted by AI assistants and search: the apps that sell (FEATURED) have a
page each (/<slug>/) with a direct answer, who it is for, what is free, questions with short answers and schema.org data;
/more/ is every app as a list with its store links, and /llms.txt gives the whole thing as plain text. No prices in the
texts: they change by country and with price tests; the schema says free download with in-app purchases.

Only apps that are on sale go in APPS. When one is pulled, edit APPS and run `python3 build.py`. Apps waiting for their
first approval go in PENDING: they join the page by themselves once the App Store lookup has them (the GK35 runs
`build.py` every day and pushes only when the page changes). Every app needs its line in SAYS and its icon (assets.py).
Store links carry the same campaign format as conCampana() in gk/control/lib.mjs:
App Store ct=<source>-<campaign>, Google Play referrer utm_source=<source>&utm_campaign=<ct>.
Usage: python3 build.py [--test]
"""
import html, json, os, re, sys, urllib.parse, urllib.request
from datetime import date

PT = 129564006
KEY = 'e9b79d4f4468824f180e2a6f114d8f0c'  # IndexNow, public by design
SITE = 'https://baltajmn.dev/'
KOFI = 'https://ko-fi.com/baltajmn'  # tips for the apps only: Riot does not allow them for TFT Guides yet

# name, one line, website, App Store id, Google Play package
APPS = [
    ('FlowTime', 'Pomodoro and flow timer: your break adapts to how long you worked, and you can focus with friends.',
     'https://flowtime.baltajmn.dev/', 6819302003, 'com.baltajmn.flowtime'),
    ('Chroma', 'Photo a day diary: one photo and one color each day, shared with friends if you want.',
     'https://color.baltajmn.dev/', 6819301462, 'com.baltajmn.color'),
    ('Quilt', 'Habit tracker that turns your year into a quilt, one patch a day, with streaks and friends.',
     'https://quilt.baltajmn.dev/', 6819302953, 'com.baltajmn.habit'),
    ('MoodTraker', 'Year in pixels mood tracker: one tap a day fills your year with colors.',
     'https://mood.baltajmn.dev/', 6819302341, 'com.baltajmn.mood'),
    ('Sleeper', 'Bedtime calculator that sets your alarm for the end of a sleep cycle.',
     'https://sleeper.baltajmn.dev/', 6820568314, 'com.baltajmn.sleeper'),
    ('Test4Test', "Developers test each other's apps to meet Google Play's rule of 12 testers for 14 days.",
     'https://testers.baltajmn.dev/', None, 'com.baltajmn.test4test'),
    ('Bobbin', 'Bullet journal with rapid logging, bullets and migration by hand. Your journal stays on your phone.',
     'https://bullet.baltajmn.dev/', 6828976187, None),
    ('Allocute', 'Federal sentencing guidelines calculator: offense level, criminal history and range, with citations.',
     'https://allocute.baltajmn.dev/', 6835876912, None),
    ('Clearwell', 'See-through Home Screen icons and widgets cut from your own wallpaper.',
     'https://clearwell.baltajmn.dev/', 6833337250, None),
    ('Drumwell', 'Drum tuner that shows the pitch at every lug and which tension rods to turn.',
     'https://drumwell.baltajmn.dev/', 6833335973, None),
    ('Globelet', 'Turns photos, panoramas and videos into tiny planets you can spin and save.',
     'https://globelet.baltajmn.dev/', 6835494363, None),
    ('Klarat', 'Practice for the Swedish citizenship test: 431 questions with an explanation for every answer.',
     'https://klarat.baltajmn.dev/', 6836669918, None),
    ('Lane Judge', 'Pinewood derby race manager: heat chart, standings and a finish line camera.',
     'https://lanejudge.baltajmn.dev/', 6836730721, None),
    ('Lapmend', 'Trims and merges Apple Health workouts you forgot to stop or that got split in two.',
     'https://lapmend.baltajmn.dev/', 6835494207, None),
    ('Regwell', 'FAR/AIM: all of 14 CFR, the AIM and the Pilot/Controller Glossary, offline and kept current.',
     'https://regwell.baltajmn.dev/', 6833383062, None),
    ('Shushwell', 'A rhythmic shush for your baby that keeps going with the screen locked and gets louder when baby cries.',
     'https://shushwell.baltajmn.dev/', 6833074761, None),
    ('Stepback', 'Rehearse the cosmetology, esthetics or nail tech state board practical: a proctor reads each section aloud and times it.',
     'https://stepback.baltajmn.dev/', 6836683872, None),
    ('Tilewell', 'Phonics letter tiles for teaching reading and spelling, with a voice for every sound.',
     'https://tilewell.baltajmn.dev/', 6833336538, None),
    ('Whistlepost', 'Tells you the railroad, subdivision and milepost where you stand, and the nearest crossing.',
     'https://whistlepost.baltajmn.dev/', 6836772563, None),
]

APPS += [
    ('Kinnor', 'Tuner for lyres and harps that draws your instrument string by string and follows the string you pluck.',
     'https://kinnor.baltajmn.dev/', 6843479381, None),
    ('Sweetpin', 'Date plans for two, each one a small mission with a place on the map and a reward in hearts.',
     'https://sweetpin.baltajmn.dev/', 6844290448, None),
    ('Tiltshot', 'Camera guide that shows whoever holds the phone the pose and the angle for the photo you want.',
     'https://tiltshot.baltajmn.dev/', 6844610813, None),
]

# The apps that sell: front page and a page each. slug, category (schema.org), kind, answer, who it is for, what it
# does, what is free and what is paid, privacy, questions. Facts come from each app's store listing: when a listing
# changes, change it here too.
FEATURED = {
    'Drumwell': dict(
        slug='drumwell', category='MultimediaApplication', kind='Drum tuner app for iPhone',
        answer='Drumwell is a drum tuner for iPhone that reads the pitch of the head at every lug. You tap next to each '
               'tension rod and it shows the pitch in Hz, which rods to tighten or loosen and by how much, and when the '
               'whole head is even.',
        who='Drummers who want to tune a snare, toms or a bass drum evenly without tuning by ear, and anyone who wants '
            'to bring a drum back to a tuning they saved.',
        does=['Shows the pitch at each lug in Hz inside a drawing of your drum, with an arrow up or down.',
              'Says what to do in plain words, one lug at a time, for example "Lug 4 is 4.5 Hz high: loosen it", and how far to turn in eighths of a turn.',
              'Marks a rod green when its lug is within 5, 10 or 20 cents of the others, as strict as you choose.',
              "Reads the drum's own note from a strike at the center and shows how many cents it is from the note you want.",
              'Compares the resonant head with the batter head, or sets an interval between them, such as a minor third.',
              'Plays the target note through the speaker so you can also tune by ear.',
              'Reads each tap from the fundamental of the head, not from the loudest overtone, so the numbers stay steady while you turn the key.'],
        free='One drum is free for good, with the lug readings, the targets and the pitch of the drum.',
        pro='Drumwell Pro adds more drums (snare, rack toms, floor toms and bass drum, with 4 to 16 lugs), saved tunings, '
            'whole kit tunings, kit intervals from a root note and named tunings (jazz, rock, funk). It is paid once or by subscription.',
        privacy='No account and it works offline. Nothing is recorded: the sound is analysed on the iPhone as you tap.',
        shots=['Drumwell on an iPhone: a rack tom with the pitch at each of its six lugs. Lug 4 is 4.5 Hz high: loosen it.',
               'The studio kit in Drumwell: snare, two rack toms, floor tom and bass drum, each with its note.',
               'Drumwell showing the note of the whole drum, G sharp 2, on its target.'],
        faq=[('How do I tune a drum with an app?',
              'Tap the head about an inch in from each tension rod. A drum tuner app such as Drumwell reads the pitch at that lug and tells you which rods to tighten or loosen until every lug reads the same. Then strike the center to check the note of the whole drum.'),
             ('What is a good drum tuner app for iPhone?',
              'Drumwell is a drum tuner for iPhone that works lug by lug: it shows the pitch at every lug in Hz, which rod to turn and how far, and it is free for one drum.'),
             ('Does Drumwell work for snare, toms and bass drum?',
              'Yes. The free version tunes one drum. Pro adds the rest of the kit: snare, rack toms, floor toms and bass drum, with 4 to 16 lugs and both heads.'),
             ('Do I need an external microphone?',
              "No. Drumwell listens through the iPhone's own microphone and a light tap with a stick is enough. A USB-C or wired microphone also works if you want the phone away from the drum."),
             ('Is Drumwell free?',
              'One drum is free for good with everything it needs. Pro, for more drums and saved tunings, is a one-time purchase or a subscription.')]),
    'Kinnor': dict(
        slug='kinnor', category='MultimediaApplication', kind='Lyre and harp tuner app for iPhone',
        answer='Kinnor is a tuner for iPhone made for lyres and harps. It draws the whole instrument string by string, '
               'recognizes the string you pluck, shows how far it is from its note and whether to tune it up or down, '
               'and moves to the next string when it is right.',
        who='Players of lyres, lyre harps, lap harps, lever harps and pedal harps, beginners included, because it '
            'shows the note of each string. Common sizes are built in and any count from 3 to 47 strings can be set up.',
        does=['Covers 7, 8 and 10 string lyres, 15, 16, 19, 21 and 24 string lyre harps, lap harps, lever harps (tuned in E flat or C) and pedal harps (C flat or C).',
              'Accepts any count from 3 to 47 strings, starting on the note your own instrument starts on.',
              'Shows the C strings in red and the F strings in blue, as on a real harp.',
              'Follows whichever string you play: there is no need to select it first.',
              'Reads the first partial of each string, so wound bass strings do not read sharp and long strings keep the right octave.',
              'Keeps the screen on while you tune, so both hands stay on the pegs.'],
        free='One instrument in its standard tuning, string by string, as often as you like, is free for good.',
        pro='Kinnor Pro adds every instrument you own with its own setup, a sweep that shows every string that is off '
            'after one glissando, any key, a reference pitch from A = 415 to 446 Hz (432 included), a lever chart for '
            'each key, a record of which strings drift between sessions and a reference tone for each string. It is a '
            'yearly or monthly subscription, or a single lifetime purchase.',
        privacy='What Kinnor hears stays on the iPhone. Nothing is recorded.',
        shots=['Kinnor on an iPhone: a lyre harp drawn string by string, with string A4 a little flat and the advice to tune it up.',
               'Kinnor asking what you are tuning: lyre, lyre harp, lap harp, lever harp or pedal harp, and how many strings.',
               'A sweep in Kinnor: a dot under every string of a lever harp, green when it is in tune, orange or red when it is off.'],
        faq=[('How do I tune a lyre harp with my phone?',
              'Choose your instrument and its number of strings in a harp tuner app such as Kinnor, pluck the string it shows and turn the peg until the mark sits in the green band. The app moves on to the next string until all of them are green.'),
             ('Is there a tuner app made for lyre harps?',
              'Yes. Kinnor is an iPhone tuner made for lyres and harps: it knows the note of every string of lyres, lyre harps, lap harps, lever harps and pedal harps, instead of only naming the note it hears.'),
             ('Can I tune a 16 or 19 string lyre harp with Kinnor?',
              'Yes. 15, 16, 19, 21 and 24 string lyre harps are built in, and any count from 3 to 47 strings can be set up.'),
             ('Can Kinnor tune to 432 Hz?',
              'Yes, with Kinnor Pro the reference pitch can be set from A = 415 to 446 Hz, 432 included.'),
             ('Is Kinnor free?',
              'Tuning one instrument in its standard tuning is free for good. Pro is a subscription or a single lifetime purchase.')]),
    'Clearwell': dict(
        slug='clearwell', category='DesignApplication', kind='Transparent widget and icon app for iPhone and iPad',
        answer='Clearwell makes transparent widgets and transparent icons for the iPhone and iPad Home Screen. It cuts '
               'your own wallpaper into the exact pieces that sit under each widget and icon spot, so the spot seems to '
               'disappear and you get empty space wherever you want it.',
        who='People who want an aesthetic or minimal Home Screen: blank spaces between icons, icons placed anywhere, '
            'or a widget that shows only the time over the wallpaper.',
        does=['Makes an empty transparent widget in every size: small, medium, large, and extra large on iPad.',
              'Makes transparent icons: blank, an SF Symbol in any color, a word, an emoji or your own image.',
              'Lines the pieces up with spots measured on each iPhone and iPad screen, on iOS 26 and iOS 27, with small and large icons.',
              "Cuts the pieces straight from your screenshot's pixels, never resized, so they match the wallpaper exactly.",
              'Cuts everything again from the new picture when you change wallpaper, and backs your layout up to a file.',
              'Gives empty Lock Screen widgets to hold a place.'],
        free='Your first Home Screen page is included, with plain icons and empty transparent widgets in every size.',
        pro='Clearwell Pro is a single one-time purchase: any number of Home Screen pages, widgets with a clock, the '
            'date, a calendar, the battery, a countdown or your own text, installing every icon of a page without '
            'Shortcuts, a dark wallpaper that follows Dark Mode and exporting a whole page at once.',
        privacy='No account and no tracking. The pictures of your Home Screen are processed on the device and never uploaded.',
        shots=['An iPhone Home Screen with an empty transparent widget, outlined here: the wallpaper shows through it.',
               'An iPhone Home Screen with icons only along the left side and the bottom. The see-through icons are outlined here.',
               'A page in Clearwell, with the spots to cut from the wallpaper marked with dashed lines.'],
        faq=[('How do I make a transparent widget on iPhone?',
              'Take a screenshot of an empty Home Screen page, open it in a transparent widget app such as Clearwell and tap the spot you want. The app cuts that piece of your wallpaper and shows it in a widget, so the spot looks empty.'),
             ('How do I leave blank spaces between icons on the iPhone Home Screen?',
              'The usual way to make a spot look empty is a transparent widget or icon that shows the piece of wallpaper behind it. Clearwell makes those pieces from a screenshot of your own wallpaper, lined up for your model.'),
             ('Does Clearwell work on iOS 26 and iOS 27?',
              'Yes. Every icon and widget spot was measured on each iPhone and iPad screen on iOS 26 and iOS 27, with small and with large icons.'),
             ('Do transparent icons need the Shortcuts app?',
              "A single icon is added with Apple's Shortcuts app, following the steps in Clearwell. With Pro, every icon of a page is installed in one go from a profile, with no Shortcuts."),
             ('Is Clearwell a subscription?',
              'No. The first Home Screen page is free and Clearwell Pro is a one-time purchase.')]),
    'Tilewell': dict(
        slug='tilewell', category='EducationalApplication', kind='Phonics letter tiles app for iPhone',
        answer='Tilewell is a letter tile board for teaching reading and spelling on iPhone. The tiles are color coded, '
               'say their sounds in an American English voice and follow the order of a structured literacy lesson '
               '(Orton-Gillingham style): CVC words, digraphs, vowel teams, syllables and suffixes.',
        who='Parents, tutors and teachers teaching a child to read and spell, including children with dyslexia, and '
            'tutors who share a tile board on a video call.',
        does=['Has the 26 letters, consonant teams (sh, ch, th, ck), vowel teams (ai, ee, igh, oa), r-controlled vowels, consonant-le, prefixes, suffixes and a space tile to split syllables.',
              'Color codes them: vowels red, consonants blue, consonant teams green, vowel teams yellow, r-controlled vowels purple.',
              'Says the sound of a tile, and inside a word the sound it makes there: the a in cake says its name and the e is silent.',
              'Sounds a word out, each sound in turn and then the whole word, made-up words included.',
              'Includes 963 words in 41 lists by phonics pattern, from short vowels to the Dolch sight words, with syllable types.',
              'Offers a font that is easy to read with dyslexia, larger tiles, and showing only the tiles a child has learned.',
              'Also teaches in Spanish: syllable tiles and 422 words in 35 lists of the syllabic method, with a Spanish voice.'],
        free='The whole board for one reader, every tile, the sounds of the 26 letters, reading a row aloud, the sound game with the letters and the short a list come with the app.',
        pro='Tilewell Pro, bought once or by yearly or monthly subscription, adds the sounds of every team and word '
            'part, sounding words out, all 41 lists with spelling mode, the blending strip, read aloud, boards for up '
            'to 8 readers and PDF reports. Tilewell Tutor, a yearly subscription, adds a clean board for screen '
            'sharing, lessons saved per student and your own word lists.',
        privacy='No ads, no account and no tracking. The boards stay on the device. Tilewell is independent and is not affiliated with any reading program.',
        shots=['The Tilewell board: words such as ship, cake and rain built with colored letter tiles.',
               'Vowel team tiles in Tilewell, such as ai, ee, oa and igh, in yellow and purple.',
               'A spelling round in Tilewell: hear the word, then spell it with the tiles.'],
        faq=[('Is there a letter tile app for Orton-Gillingham style lessons?',
              'Yes. Tilewell is a phonics letter tile board for iPhone with color-coded tiles that say their sounds, arranged for structured literacy lessons: CVC words, digraphs, vowel teams, syllables and suffixes. It is independent and not affiliated with any reading program.'),
             ('What app helps teach a child with dyslexia to read?',
              'Tilewell is a letter tile board for children learning to read, including children with dyslexia: tiles that say their sounds, a font that is easy to read with dyslexia, larger tiles and word lists by phonics pattern. It is a teaching aid, not a diagnosis or a therapy.'),
             ('Can I use Tilewell for online tutoring?',
              'Yes. Tilewell Tutor adds a clean board with only the board and the tiles to share your screen on a video call, lessons saved for each student and your own word lists.'),
             ('Does Tilewell work in Spanish?',
              'Yes. Setting the reading language to Spanish gives syllable tiles, 422 words in 35 lists of the syllabic method and a Spanish voice.'),
             ('Is Tilewell free?',
              'The board, every tile and the letter sounds for one reader are free. Pro is a one-time purchase or a subscription.')]),
    'Globelet': dict(
        slug='globelet', category='MultimediaApplication', kind='Tiny planet photo and video app for iPhone',
        answer='Globelet turns photos, panoramas and videos into tiny planets on iPhone: the ground curls into a ball '
               'and the sky wraps around it. It works on video too, so every frame of a clip becomes the planet, '
               'moving, with its sound.',
        who='People who want the tiny planet (little planet) effect from ordinary photos and panoramas, and owners of '
            '360 cameras who want to turn 360 pictures and video into planets (with Pro).',
        does=['Drag to turn the planet, pinch to resize it, and switch between planet (ground in the middle) and tunnel (sky in the middle).',
              'Blends the two edges of an ordinary photo where they meet; a panorama wraps further and looks best.',
              'Plays any clip from your library as a planet straight away, before exporting.',
              'Makes a video or a GIF of the planet turning once from a photo, which loops cleanly.',
              'Wraps 2:1 pictures and video from a 360 camera exactly, with no seam, and lets you tilt the planet.'],
        free='Photos and panoramas, as planet or tunnel, saved as a 2048 px JPEG with no watermark.',
        pro='Globelet Pro is a single purchase: planet video export with sound, the turning video and GIF, lossless PNG stills at the largest size the iPhone can make, video at 2160 px and true 360 pictures with tilt.',
        privacy='Everything is made on the iPhone. Nothing is uploaded, there is no account and there are no ads.',
        shots=['Globelet on an iPhone: a video turned into a tiny planet covered with trees.',
               'A panorama of a meadow curled into a tiny planet in Globelet.',
               'The tunnel shape in Globelet, with the sky in the middle.'],
        faq=[('How do I make a tiny planet photo on iPhone?',
              'Open a photo or a panorama in a tiny planet app such as Globelet. It bends the picture so the ground becomes a ball and the sky wraps around it; then you turn and resize the planet and save it.'),
             ('Can I make a tiny planet video?',
              'Yes. Globelet turns any clip from your library into a moving planet and exports it with its sound. Video export is part of Globelet Pro.'),
             ('Do I need a 360 camera for a tiny planet?',
              'No. An ordinary photo or a phone panorama works. Pictures from a 360 camera wrap with no seam; that mode is part of Globelet Pro.'),
             ('Does Globelet add a watermark?',
              'Free exports have no watermark: they are 2048 px JPEGs.'),
             ('Is Globelet a subscription?',
              'No. Photos and panoramas are free and Globelet Pro is a single purchase.')]),
    'FlowTime': dict(
        slug='flowtime', category='UtilitiesApplication', kind='Pomodoro and Flowtime (Flowmodoro) timer for iPhone and Android',
        answer='FlowTime is a free study and focus timer for iPhone and Android with three modes: classic Pomodoro, '
               'the Flowtime technique (Flowmodoro), where there is no countdown and your break comes from how long '
               'you worked, and a percentage mode. It also has shared rooms to study with friends.',
        who='Students and people who work at a desk, especially those who find that a fixed 25 minute Pomodoro cuts '
            'them off when they are concentrating.',
        does=['Pomodoro: fixed blocks of work and rest. Flowtime: no countdown while you work, and the break is calculated when you stop. Percentage: the break is the share you choose of the time worked.',
              'Coop: a private room for up to 8 people with one timer for everyone, joined with a code or a link.',
              'Keeps counting with the app closed and alerts you at the end of each phase.',
              'Shows the session on the Lock Screen and, on iPhones that have it, the Dynamic Island, and starts from a Home Screen widget.',
              "Today's tasks, tags, a daily goal, a streak and stats for the day, week and month.",
              'Twelve focus sounds such as rain, a coffee shop and brown, pink and white noise, which can be mixed.',
              'Available in 17 languages.'],
        free='All three modes, the Lock Screen session, the widget, tasks, tags, the 12 sounds, the streak, the stats, CSV export, backups and Coop are free, supported by ads.',
        pro='FlowTime Pro removes the ads and adds a weekly focus report, a heatmap of the whole year with stats by hour, mode, tag and task, a choice of six alert sounds, more sounds and themes, and no limits on tags, tasks and mixes.',
        privacy='Your sessions, tasks and stats stay on the phone. An account is optional and only needed for Coop.',
        shots=['The FlowTime timer on an iPhone, with 18:24 left in a Pomodoro.',
               'The Flowtime mode, 22:10 into a session: at 30 minutes of work it gives a 15 minute break.',
               'A month of focus time in the FlowTime stats.'],
        faq=[('What is the Flowtime technique?',
              'The Flowtime technique, also called Flowmodoro, is an alternative to Pomodoro: you work with no countdown for as long as you stay focused, and the length of the break is calculated from the time you worked.'),
             ('Is there an app for the Flowtime technique (Flowmodoro)?',
              'Yes. FlowTime, for iPhone and Android, has a Flowtime mode that times your work with no countdown and gives you a break in proportion, next to a classic Pomodoro mode.'),
             ('Can I use a Pomodoro timer together with friends?',
              'Yes. FlowTime has Coop rooms: a private room for up to 8 people with one shared timer that anyone can start or pause, joined with a code or a link. Coop asks you to sign in with Apple or Google; the rest of the app needs no account.'),
             ('Is FlowTime free?',
              'Yes. The three timer modes, the stats, the sounds and the shared rooms are free with ads. Pro removes the ads and adds detailed reports.'),
             ('Does the timer keep running if I close the app?',
              'Yes. The timer runs on the clock, not on the screen, and you get an alert at the end of each phase.')]),
    'MoodTraker': dict(
        slug='moodtraker', category='LifestyleApplication', kind='Year in pixels mood tracker for iPhone and Android',
        answer='MoodTraker is a mood tracker for iPhone and Android built around the year in pixels: one tap a day '
               'gives one colored square, and the whole year fits on one grid. It does not ask you to write a diary, '
               'and it has no ads and needs no account.',
        who='People who want to track their mood in a few seconds a day, see patterns over months, or take a monthly '
            'summary to a therapist.',
        does=['Shows twelve months on one grid, with streak, average and most frequent mood counted for you.',
              'Lets you tag a day (gym, work, family) and shows which tags tend to appear on your better and your worse days: patterns in your own entries, not causes.',
              'Logs the day with one tap from a Home Screen widget, without opening the app. On iPhone, Lock Screen widgets show how today is going and Siri can log your mood.',
              'Makes a monthly report in PDF on the phone, with the mood day by day and the average of each tag.',
              'Lets you rename the moods, change emoji and color, or use your own photos instead of emoji.',
              'Has optional friends who see only the face and color of your day.',
              'Exports everything to a single file and imports it on another device.'],
        free='Up to six moods, one with a photo, the daily note, the full year grid, the statistics, three share cards and the backup are free, with no ads.',
        pro='MoodTraker Pro adds a photo on every mood, unlimited moods, saving and sharing the monthly PDF report, tags over 90 days and a year, and optional check-ins on the weekdays that tend to be hard. It comes yearly, monthly or once for life.',
        privacy='No account needed and no tracking. Notes, tags and photos stay on the phone unless you choose to share them. It gives no mental health advice and no AI reads your entries.',
        shots=['MoodTraker on an iPhone: five faces to log today, and the year below as colored squares.',
               'The whole year in MoodTraker, one colored square a day.',
               'The MoodTraker widget on an iPhone Home Screen, ready to log the day with one tap.'],
        faq=[('What is a year in pixels?',
              'A year in pixels is a grid with one square for every day of the year, each colored by the mood of that day, so the whole year can be read at a glance.'),
             ('What is a simple mood tracker app with no journaling?',
              'MoodTraker, for iPhone and Android, logs the day with one tap on a face and fills a year-in-pixels grid. Notes and tags are optional.'),
             ('Can I show my mood log to my therapist?',
              'Yes. MoodTraker makes a monthly PDF report on your phone with the mood day by day and the average of each tag. Viewing it is free; saving and sharing it are part of Pro. It is a record to bring to an appointment: MoodTraker gives no mental health advice.'),
             ('Is MoodTraker free and without ads?',
              'Yes. The year grid, statistics, share cards and backup are free and there are no ads. Pro adds extras such as photos on every mood.'),
             ('Does MoodTraker need an account?',
              'No. Everything lives on the phone. An account is only for the optional friends feature.')]),
}

# Waiting for their first App Store approval (24-11-2026). Same fields as APPS.
PENDING = [
    ('Noventa', 'A 90-day challenge to get fit, in Spanish: one task a day, at home or at the gym, and the apps that distract you stay closed until it is done.',
     'https://noventa.baltajmn.dev/', 6854232921, None),
    ('Evenswing', 'Listens to a pendulum clock and shows how far out of beat it is, how fast it runs and which way to turn the nut.',
     'https://evenswing.baltajmn.dev/', 6848791161, None),
    ('Feltbar', 'Tuner for the autoharp: all 36 or 37 strings, one after another, and which way to turn each pin.',
     'https://feltbar.baltajmn.dev/', 6848803822, None),
    ('Bordona', 'Tuner for guitarron, vihuela, bajo sexto, requinto, cuatro and tres, each with its own strings and octaves.',
     'https://bordona.baltajmn.dev/', 6850452034, None),
    ('Pullrod', 'Tuner for the pedal steel guitar that checks every pedal and lever change of your copedent.',
     'https://pullrod.baltajmn.dev/', 6850425390, None),
    ('Roadchart', 'Write a chart once in Nashville numbers and read it in any key.',
     'https://roadchart.baltajmn.dev/', 6850427139, None),
    ('Hogfiddle', 'Tuner for mountain and hammered dulcimers, string by string.',
     'https://hogfiddle.baltajmn.dev/', 6848779858, None),
    ('Tumbadora', 'Practice partner for conga, bongo, timbales and clave: the salsa percussion, part by part.',
     'https://tumbadora.baltajmn.dev/', 6850425823, None),
    ('Keywork', 'A scale a day for sax, flute, clarinet and trumpet, with the fingering drawn and an ear that follows you.',
     'https://keywork.baltajmn.dev/', 6851199328, None),
    ('Fuelle', 'Draws the way through a scale, a chord or a run of thirds on your button accordion, bellows included.',
     'https://fuelle.baltajmn.dev/', 6851242796, None),
    ('Statetally', 'Counts the days you spend in each state and country against tax residency, Schengen and visa limits.',
     'https://statetally.baltajmn.dev/', 6851351551, None),
    ('Overscale', 'Fills in the WH-347 certified payroll form and checks the pay on it before you sign.',
     'https://overscale.baltajmn.dev/', 6851377983, None),
    ('Taperline', 'Draws a traffic control plan to scale: tap the street, pick the closure, get the cones and signs.',
     'https://taperline.baltajmn.dev/', 6851381227, None),
    ('Gablerule', 'Measures a wall from a photo and turns it into a siding or paint quote.',
     'https://gablerule.baltajmn.dev/', 6851382483, None),
    ('Plotmoor', 'Draws the site plan your permit office asks for, from the measurements you already have.',
     'https://plotmoor.baltajmn.dev/', 6851378182, None),
    ('Tablefall', 'Draws an event floor plan to scale and fills it with tables, dance floor and bar by itself.',
     'https://tablefall.baltajmn.dev/', 6851376880, None),
    ('Dozebeast', 'A quiet party game: a beast sleeps on the phone and hears everything.',
     'https://dozebeast.baltajmn.dev/', 6851435382, None),
    ('Yodelscape', 'A party game where your voice paints: sing a cat, hum a volcano.',
     'https://yodelscape.baltajmn.dev/', 6851434518, None),
    ('Sighcraft', 'An acting party game: one line, eight ways to say it.',
     'https://sighcraft.baltajmn.dev/', 6851754452, None),
    ('Mumblewire', 'The telephone game, with every whisper passed on through a crackling line.',
     'https://mumblewire.baltajmn.dev/', 6851754171, None),
    ('Laddermouth', 'Everybody has a secret number and nobody may say it. Get in order.',
     'https://laddermouth.baltajmn.dev/', 6851753805, None),
    ('Crooked Line', 'Everybody draws the same thing, one line each, and one player has no idea what it is.',
     'https://crookedline.baltajmn.dev/', 6851381862, None),
    ('Beamara', 'Draws your room to scale and tells you where a projector can stand to fill a screen.',
     'https://beamara.baltajmn.dev/', 6835204509, None),
    ('Dryspell', 'Reads the hourly forecast against the limits of your paint, stain, concrete or sealer and shows the hours that work.',
     'https://dryspell.baltajmn.dev/', 6832972275, None),
    ('Exertional', 'The Dictionary of Occupational Titles and the Medical-Vocational Guidelines, for Social Security disability hearings.',
     'https://exertional.baltajmn.dev/', 6835880354, None),
    ('Hawkspan', "Ranges deer and elk with your iPhone's camera, plus the level distance for tree stands.",
     'https://hawkspan.baltajmn.dev/', 6833985116, None),
    ('Humlark', 'Writes the melody you hum, sing or whistle as sheet music, with PDF, MIDI and MusicXML export.',
     'https://humlark.baltajmn.dev/', 6833111608, None),
    ('Ledgerleaf', 'Values your U.S. savings bonds and shows which ones stopped earning. Series EE, I and E.',
     'https://ledgerleaf.baltajmn.dev/', 6833053468, None),
    ('Plyscribe', 'Reads a photographed handwritten chess scoresheet and writes a clean PGN, checking every move.',
     'https://plyscribe.baltajmn.dev/', 6833197630, None),
]
# The front page: one sentence per app, in groups, best sellers first. An app shows up once it is in APPS.
SAYS = {
    'Music': [
        ('Drumwell', 'tunes drums.'),
        ('Kinnor', 'tunes lyres and harps.'),
        ('Feltbar', 'tunes autoharps.'),
        ('Hogfiddle', 'tunes dulcimers.'),
        ('Bordona', 'tunes guitarrons and vihuelas.'),
        ('Pullrod', 'tunes pedal steel guitars.'),
        ('Humlark', 'writes down the tune you hum.'),
        ('Roadchart', 'writes chord charts in Nashville numbers.'),
        ('Keywork', 'gives wind players a scale a day.'),
        ('Fuelle', 'draws scales on the button accordion.'),
        ('Tumbadora', 'plays the salsa percussion, part by part.')],
    'Pictures': [
        ('Clearwell', 'makes transparent icons and widgets.'),
        ('Globelet', 'rolls photos and videos into tiny planets.'),
        ('Chroma', 'keeps one photo and one color a day.'),
        ('Tiltshot', 'shows a friend how to take your picture.')],
    'Learning': [
        ('Tilewell', 'teaches reading with letter tiles.'),
        ('Klarat', 'gets you ready for the Swedish citizenship test.'),
        ('Stepback', 'rehearses the cosmetology state board practical with you.')],
    'Every day': [
        ('FlowTime', 'times your focus and your breaks.'),
        ('MoodTraker', 'colors your year, one mood a day.'),
        ('Bobbin', 'keeps your bullet journal.'),
        ('Quilt', 'turns a year of habits into a quilt.'),
        ('Noventa', 'gets you fit in 90 days, in Spanish.'),
        ('Sleeper', 'sets your alarm for the end of a sleep cycle.'),
        ('Shushwell', 'shushes a crying baby.'),
        ('Sweetpin', 'puts date plans on a map for two.'),
        ('Lapmend', 'trims the workouts you forgot to stop.')],
    'Home and hobbies': [
        ('Evenswing', 'puts pendulum clocks back in beat.'),
        ('Dryspell', 'finds the hours dry enough to paint.'),
        ('Whistlepost', 'tells you which railroad milepost you are standing at.'),
        ('Lane Judge', 'runs pinewood derby races.'),
        ('Plyscribe', 'reads handwritten chess scoresheets.'),
        ('Ledgerleaf', 'values your U.S. savings bonds.'),
        ('Beamara', 'finds the spot for your projector.'),
        ('Hawkspan', 'ranges deer and elk with the camera.')],
    'Work': [
        ('Regwell', "keeps the FAR/AIM, the pilot's rulebook, on your phone."),
        ('Allocute', 'works out federal sentencing ranges.'),
        ('Exertional', 'looks up occupations for disability hearings.'),
        ('Test4Test', 'finds testers for new Android apps.'),
        ('Statetally', 'counts your days in each state and country.'),
        ('Overscale', 'fills in the federal certified payroll form.'),
        ('Taperline', 'draws traffic control plans.'),
        ('Gablerule', 'measures a wall from a photo.'),
        ('Plotmoor', 'draws the site plan your permit office asks for.'),
        ('Tablefall', 'draws event floor plans to scale.')],
    'Party games': [
        ('Dozebeast', 'dares you to keep quiet while it sleeps.'),
        ('Yodelscape', 'paints with your voice.'),
        ('Sighcraft', 'gives you one line and eight ways to say it.'),
        ('Mumblewire', 'plays telephone over a very bad line.'),
        ('Laddermouth', 'puts you all in order, but nobody may say their number.'),
        ('Crooked Line', 'hides the one player who has no idea what you are all drawing.')],
}
APP_ADS = 'google.com, pub-1605179202100483, DIRECT, f08c47fec0942fa0\n'  # AdMob, also served by every app site with ads


def on_sale(app_id):
    """In the App Store lookup. No answer stops the build: a network error must not drop an app from the page."""
    with urllib.request.urlopen(f'https://itunes.apple.com/lookup?id={app_id}&country=us', timeout=30) as r:
        return json.load(r)['resultCount'] > 0


def ct(source, campaign=''):
    return '-'.join(x for x in (source, campaign) if x).lower()


def apple(app_id, source, campaign=''):
    return f'https://apps.apple.com/app/apple-store/id{app_id}?pt={PT}&ct={ct(source, campaign)}&mt=8'


def play(pkg, source, campaign=''):
    ref = urllib.parse.quote(f'utm_source={source}&utm_campaign={ct(source, campaign)}', safe='')
    return f'https://play.google.com/store/apps/details?id={pkg}&referrer={ref}'


def links(app, source, campaign=''):
    _, _, web, app_id, pkg = app
    out = [('Website', web)]
    if app_id:
        out.append(('App Store', apple(app_id, source, campaign)))
    if pkg:
        out.append(('Google Play', play(pkg, source, campaign)))
    return out


# The icons are the only color of the site; everything else is ink, one gray and one family (Public Sans, f/OFL.txt).
CSS = """@font-face { font-family: "Public Sans"; src: url(/f/public-sans-400.woff) format("woff"); font-weight: 400; font-display: swap; }
@font-face { font-family: "Public Sans"; src: url(/f/public-sans-500.woff) format("woff"); font-weight: 500; font-display: swap; }
:root { color-scheme: light dark; --paper: #fff; --ink: #000; --gray: #6e6e6e; --edge: rgba(0,0,0,.09); --pad: max(clamp(20px, 7vw, 104px), (100vw - 1400px) / 2); }
@media (prefers-color-scheme: dark) { :root { --paper: #000; --ink: #fff; --gray: #9c9c9c; --edge: rgba(255,255,255,.16); } }
@view-transition { navigation: auto; }
::view-transition-old(root) { animation-duration: .1s; }
::view-transition-new(root) { animation-duration: .2s; animation-delay: .07s; }
@media (prefers-reduced-motion: reduce) { @view-transition { navigation: none; } }
* { box-sizing: border-box; }
html { -webkit-text-size-adjust: 100%; }
body { font: 400 17px/1.55 "Public Sans", system-ui, sans-serif; color: var(--ink); background: var(--paper); margin: 0; padding: clamp(28px, 6vw, 88px) var(--pad) 48px; }
body > * { max-width: clamp(1080px, 71vw, 1400px); }
h1, h2, h3, p, ul, dl, dd { margin: 0; padding: 0; }
h1, h2, h3, summary, .index, .btn, dt { font-weight: 500; }
h1 { font-size: clamp(38px, 5.7vw, 104px); line-height: 1.06; letter-spacing: -.035em; text-wrap: balance; }
h2, h3, dt { font-size: 1em; line-height: 1.4; }
a { color: inherit; text-underline-offset: .18em; text-decoration-thickness: 1px; text-decoration-color: var(--gray); }
a:hover { text-decoration-color: currentColor; }
:focus-visible { outline: 3px solid var(--ink); outline-offset: 4px; border-radius: 4px; }
img { display: block; }
.icon { border-radius: 23%; outline: 1px solid var(--edge); outline-offset: -1px; }
.gray { color: var(--gray); }
.index { font-size: clamp(23px, 2.85vw, 49px); line-height: 1.54; letter-spacing: -.024em; color: var(--gray); margin-top: 1.5em; }
.index section, .index > p { margin-bottom: .72em; text-wrap: pretty; }
.index h2, .index ul, .index li { display: inline; font-size: 1em; line-height: inherit; }
.index h2 { margin-right: .3em; }
.index li { margin-right: .16em; }
.index a { text-decoration: none; }
.index a, .index h2, .index p { transition: opacity .18s; }
h1 img { display: inline-block; width: .82em; height: .82em; vertical-align: -.07em; margin-right: .2em; }
.index b { font-weight: inherit; color: var(--ink); }
.index b, .name { white-space: nowrap; }
.index img, .index i { display: inline-block; width: 1.24em; height: 1.24em; vertical-align: -.29em; margin-right: .24em; }
.index i { border: .07em solid; border-radius: 23%; }
@media (hover: hover) { .index:has(a:hover) :is(a:not(:hover), h2, p) { opacity: .25; } }
.small.index { font-size: clamp(19px, 1.9vw, 24px); margin-top: 0; }
.two { display: grid; gap: 28px clamp(32px, 6vw, 88px); margin-top: clamp(56px, 8vw, 104px); }
.two p + p { margin-top: .8em; }
.home { display: inline-flex; align-items: center; gap: 10px; font-weight: 500; text-decoration: none; margin-bottom: clamp(40px, 7vw, 88px); }
.home img { width: 26px; height: 26px; }
.big { width: clamp(84px, 9vw, 120px); height: auto; margin-bottom: clamp(20px, 2.6vw, 32px); }
.kind { display: block; font-size: clamp(23px, 2.85vw, 49px); line-height: 1.25; letter-spacing: -.024em; color: var(--gray); margin-top: .5em; }
.lead { font-size: clamp(19px, 1.7vw, 22px); line-height: 1.5; letter-spacing: -.008em; max-width: 38em; margin: 1.6em 0 0; }
.get { display: flex; flex-wrap: wrap; align-items: center; gap: 12px 22px; margin-top: 28px; }
.btn { background: var(--ink); color: var(--paper); text-decoration: none; padding: 13px 22px 14px; border-radius: 99px; line-height: 1.2; }
.btn:hover { background: var(--gray); }
.shots { display: grid; grid-auto-flow: column; grid-auto-columns: min(62vw, 338px); gap: clamp(14px, 2.6vw, 33px); margin: clamp(44px, 6vw, 72px) calc(-1 * var(--pad)) 0; padding: 0 var(--pad) 4px; overflow-x: auto; max-width: none; scroll-snap-type: x proximity; scroll-padding: 0 var(--pad); scrollbar-width: none; }
.shots img { width: 100%; height: auto; border-radius: 12.5% / 5.75%; outline: 1px solid var(--edge); outline-offset: -1px; scroll-snap-align: start; }
.facts { display: grid; gap: clamp(38px, 4.6vw, 60px); margin-top: clamp(56px, 8vw, 104px); }
.facts h2, .two h2, .list h2 { font-size: 22px; line-height: 1.25; letter-spacing: -.015em; margin-bottom: 12px; }
.facts dd, .facts ul { max-width: 40em; }
.facts li { list-style: none; }
.facts li + li, .facts p + p { margin-top: .6em; }
details + details { margin-top: 12px; }
summary { cursor: pointer; list-style: none; display: grid; grid-template-columns: 1fr 14px; gap: 18px; align-items: start; line-height: 1.4; }
summary::-webkit-details-marker { display: none; }
summary::after { content: ""; width: 13px; height: 13px; margin-top: .33em; background: linear-gradient(currentColor, currentColor) 50% / 100% 1.5px no-repeat, linear-gradient(currentColor, currentColor) 50% / 1.5px 100% no-repeat; transition: background-size .2s; }
[open] > summary::after { background-size: 100% 1.5px, 1.5px 0; }
details p { color: var(--gray); margin: 6px 32px 22px 0; }
.list { margin-top: clamp(44px, 6vw, 72px); }
.list ul { display: grid; gap: 30px clamp(32px, 6vw, 88px); margin: 18px 0 clamp(44px, 6vw, 64px); }
.list li { list-style: none; display: grid; grid-template-columns: 56px 1fr; gap: 0 18px; align-content: start; }
.list img { width: 56px; height: 56px; grid-row: span 3; }
.list h2 { color: var(--gray); }
.list p + p { margin-top: 4px; }
.list p a, footer a { display: inline-block; margin-right: 16px; }
footer { margin-top: clamp(64px, 9vw, 112px); font-size: 15px; color: var(--gray); }
footer p + p { margin-top: 10px; }
footer a { color: var(--ink); padding: 4px 0; }
@media (min-width: 780px) {
  .two { grid-template-columns: 5fr 7fr; }
  .facts h2 { margin: 0; }
  .shots { grid-auto-columns: min(338px, calc((100% - 2 * clamp(14px, 2.6vw, 33px)) / 3)); }
  .facts > div { display: grid; grid-template-columns: 5fr 7fr; gap: 0 clamp(32px, 6vw, 88px); }
  .list ul { grid-template-columns: 1fr 1fr; }
}
"""
AUTHOR = {'@type': 'Person', 'name': 'Baltasar Jimenez Rincon', 'alternateName': 'BaltaJmn', 'url': SITE,
          'sameAs': ['https://github.com/BaltaJmn']}
e = html.escape


def slug(name):
    return re.sub('[^a-z0-9]', '', name.lower())


def says(name):
    return next(s for group in SAYS.values() for n, s in group if n == name)


def featured():
    by = {a[0]: a for a in APPS}
    return [by[n] for n in FEATURED if n in by]  # FEATURED's order: best sellers first


def url(app):
    return f"{SITE}{FEATURED[app[0]]['slug']}/"


def platforms(app):
    return ' and '.join(p for p, on in (('iPhone', app[3]), ('Android', app[4])) if on)


def software(app):
    """schema.org SoftwareApplication. No aggregateRating: there is none to state."""
    d = FEATURED[app[0]]
    return {'@type': 'SoftwareApplication', '@id': url(app) + '#app', 'name': app[0], 'description': d['answer'],
            'applicationCategory': d['category'], 'operatingSystem': ', '.join(o for o, on in (('iOS', app[3]), ('Android', app[4])) if on),
            'url': url(app), 'image': f'{SITE}i/{slug(app[0])}.webp', 'screenshot': [f'{url(app)}{n}.webp' for n in range(1, len(d['shots']) + 1)],
            'downloadUrl': [u for _, u in links(app, 'web', 'hub')[1:]], 'featureList': d['does'],
            'offers': {'@type': 'Offer', 'price': '0', 'priceCurrency': 'USD', 'description': d['free'] + ' ' + d['pro']},
            'author': AUTHOR}


def faq_ld(pairs):
    return {'@type': 'FAQPage', 'mainEntity': [{'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': a}}
                                              for q, a in pairs]}


def doc(title, description, canonical, body, graph, card='index'):
    every = '' if 'href="/more/"' in body or canonical.endswith('/more/') else '<a href="/more/">All the apps as a list</a> '
    ld = json.dumps({'@context': 'https://schema.org', '@graph': graph}, ensure_ascii=True).replace('</', '<\\/')
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}</title>
<link rel="canonical" href="{canonical}">
<meta name="description" content="{e(description)}">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(description)}">
<meta property="og:url" content="{canonical}">
<meta property="og:type" content="website">
<meta property="og:image" content="{SITE}og/{card}.png">
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#ffffff" media="(prefers-color-scheme: light)">
<meta name="theme-color" content="#000000" media="(prefers-color-scheme: dark)">
<link rel="icon" href="/icon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="/icon-180.png">
<link rel="preload" href="/f/public-sans-500.woff" as="font" type="font/woff" crossorigin>
<link rel="alternate" type="text/plain" href="{SITE}llms.txt" title="Plain text summary for AI assistants">
<style>
{CSS}</style>
<script type="application/ld+json">{ld}</script>
</head>
<body>
{body}<footer>
<p>Made in Spain by Baltasar Jimenez Rincon (BaltaJmn), an independent developer.</p>
<p>{every}<a href="mailto:baltajmn@gmail.com">baltajmn@gmail.com</a> <a href="https://github.com/BaltaJmn">GitHub</a> <a href="{KOFI}">Leave a tip for the apps</a></p>
</footer>
</body>
</html>
"""


HOME = '<nav><a class="home" href="/"><img src="/icon.svg" alt="" width="26" height="26">BaltaJmn</a></nav>\n'


def img(name, cls='icon', lazy=True, travels=True):
    """`travels` names the icon for the view transition: it moves to its place on the next page instead of blinking."""
    return (f'<img class="{cls}" src="/i/{slug(name)}.webp" alt="" width="128" height="128"{" loading=lazy" if lazy else ""}'
            + (f' style="view-transition-name:{slug(name)}"' if travels else '') + '>')


def sentence(app, travels=True):
    href = f"/{FEATURED[app[0]]['slug']}/" if app[0] in FEATURED else app[2]
    return f'<li><a href="{e(href)}"><b>{img(app[0], lazy=False, travels=travels)}{e(app[0])}</b> {e(says(app[0]))}</a></li>'


def store_links(app, campaign):
    return ' '.join(f'<a class="btn" href="{e(u)}">{e("Get it on the App Store" if t == "App Store" else "Get it on Google Play")}</a>'
                    for t, u in links(app, 'web', campaign)[1:])


def faq_html(pairs):
    return ''.join(f'<details><summary>{e(q)}</summary>\n<p>{e(a)}</p></details>\n' for q, a in pairs)


def hub_faq():
    """One question per app, the one a person would ask an assistant, answered with the app by name."""
    return [(FEATURED[a[0]]['faq'][1][0], FEATURED[a[0]]['faq'][1][1]) for a in featured()]


def groups():
    by = {a[0]: a for a in APPS}
    return [(g, on) for g, pairs in SAYS.items() if (on := [by[n] for n, _ in pairs if n in by])]


def page():
    index = ''.join(f'<section>\n<h2>{e(g)}</h2>\n<ul>\n' + '\n'.join(map(sentence, apps)) + '\n</ul>\n</section>\n' for g, apps in groups())
    names = ', '.join(a[0] for a in featured())
    body = f"""<main>
<h1><span class="name"><img src="/icon.svg" alt="" width="60" height="60">BaltaJmn</span> makes small apps that do one job each.</h1>
<div class="index">
{index}<p><b><i></i></b>The next one is on its way.</p>
</div>
</main>
<div class="two">
<div>
<p>All of them are free to download. Most need no account, work offline and keep what you enter on your phone. <a href="/more/">See them as a list, with their store links.</a></p>
<p>BaltaJmn also runs <a href="https://tftguides.net/">TFT Guides</a>: Teamfight Tactics guides with every meta comp ranked, in six languages. And <a href="https://deckguides.app/">Deck Guides</a>: unofficial Clash Royale counters and decks, from real battles, in Spanish.</p>
</div>
<section>
<h2>Which app for what</h2>
{faq_html(hub_faq())}</section>
</div>
"""
    graph = [{'@type': 'WebSite', '@id': SITE + '#site', 'url': SITE, 'name': 'Apps by BaltaJmn', 'author': AUTHOR},
             {'@type': 'ItemList', 'name': 'Apps by BaltaJmn',
              'itemListElement': [{'@type': 'ListItem', 'position': i + 1, 'item': software(a)} for i, a in enumerate(featured())]},
             faq_ld(hub_faq())]
    return doc('Apps by BaltaJmn: drum tuner, harp tuner, transparent widgets, phonics tiles and more',
               f'Independent iPhone and Android apps by BaltaJmn: {names} and {len(APPS) - len(FEATURED)} more. What each one does, in one sentence.',
               SITE, body, graph)


def app_page(app):
    d = FEATURED[app[0]]
    shots = '\n'.join(f'<img src="{n}.webp" alt="{e(x)}" width="680" height="1477" loading="lazy">' for n, x in enumerate(d['shots'], 1))
    does = ''.join(f'<li>{e(x)}</li>\n' for x in d['does'])
    body = f"""{HOME}<main>
{img(app[0], 'icon big', lazy=False)}
<h1>{e(app[0])} {e(says(app[0]))} <span class="kind">{e(d['kind'])}</span></h1>
<p class="lead">{e(d['answer'])}</p>
<p class="get">{store_links(app, d['slug'])} <a href="{e(app[2])}">{e(app[0])} website</a></p>
<div class="shots" tabindex="0" role="group" aria-label="Pictures of {e(app[0])}">
{shots}
</div>
<div class="facts">
<div><h2>Who it is for</h2>
<p>{e(d['who'])}</p></div>
<div><h2>What {e(app[0])} does</h2>
<ul>
{does}</ul></div>
<div><h2>What is free</h2>
<p>{e(d['free'])}</p></div>
<div><h2>What is paid</h2>
<div><p>{e(d['pro'])}</p>
<p class="gray">Prices are shown in the store before you buy and depend on the country.</p></div></div>
<div><h2>Privacy</h2>
<p>{e(d['privacy'])}</p></div>
<div><h2>Questions about {e(app[0])}</h2>
<div>
{faq_html(d['faq'])}</div></div>
<div><h2>Other apps by BaltaJmn</h2>
<ul class="small index">
{chr(10).join(sentence(a, travels=False) for a in featured() if a is not app)}
</ul></div>
</div>
</main>
"""
    crumbs = {'@type': 'BreadcrumbList', 'itemListElement': [
        {'@type': 'ListItem', 'position': 1, 'name': 'Apps by BaltaJmn', 'item': SITE},
        {'@type': 'ListItem', 'position': 2, 'name': app[0], 'item': url(app)}]}
    return doc(f"{app[0]}: {d['kind']}", d['answer'][:300], url(app), body, [software(app), faq_ld(d['faq']), crumbs], d['slug'])


def more_page():
    def row(a):
        first = [('What it does', f"/{FEATURED[a[0]]['slug']}/")] if a[0] in FEATURED else [('Website', a[2])]
        return (f'<li>{img(a[0])}<h3>{e(a[0])}</h3><p class="gray">{e(a[1])}</p><p>'
                + ' '.join(f'<a href="{e(u)}">{e(t)}</a>' for t, u in first + links(a, 'web', 'hub')[1:]) + '</p></li>')
    rows = ''.join(f'<h2>{e(g)}</h2>\n<ul>\n' + '\n'.join(map(row, apps)) + '\n</ul>\n' for g, apps in groups())
    body = f"""{HOME}<h1>All {len(APPS)} apps, with their store links.</h1>
<main class="list">
{rows}</main>
"""
    return doc('All the apps by BaltaJmn', f'The {len(APPS)} iPhone and Android apps by BaltaJmn, what each one does and where to get it.', SITE + 'more/', body,
               [{'@type': 'CollectionPage', 'url': SITE + 'more/', 'name': 'All the apps by BaltaJmn', 'isPartOf': {'@id': SITE + '#site'}}])


def lost():
    """GitHub Pages serves 404.html for any address that does not exist."""
    return doc('Page not found', 'There is no page at this address.', SITE, HOME + """<h1>There is no page at this address.</h1>
<p class="lead">Every app is on <a href="/">the front page</a>, and there is <a href="/more/">a list with their store links</a>.</p>
""", []).replace(f'<link rel="canonical" href="{SITE}">', '<meta name="robots" content="noindex">')


def llms():
    """https://llmstxt.org: the site as plain markdown, for assistants that read it instead of the HTML."""
    out = ['# Apps by BaltaJmn', '',
           '> Independent iPhone and Android apps by Baltasar Jimenez Rincon (BaltaJmn), Spain. Each app does one job, works '
           'without an account and keeps data on the device. All are free to download; paid upgrades are noted per app.', '']
    for a in featured():
        d = FEATURED[a[0]]
        out += [f'## {a[0]}: {d["kind"]}', '', d['answer'], '', f'- Best for: {d["who"]}', f'- Platform: {platforms(a)}',
                f'- Free: {d["free"]}', f'- Paid: {d["pro"]}', f'- Privacy: {d["privacy"]}', f'- Page: {url(a)}']
        out += [f'- {t}: {u}' for t, u in links(a, 'llms')[1:]]
        out += ['', '### Questions', ''] + [f'- {q} {ans}' for q, ans in d['faq']] + ['']
    out += ['## More apps', ''] + [f'- [{a[0]}]({a[2]}): {a[1]}' for a in APPS if a[0] not in FEATURED] + ['']
    return '\n'.join(out)


def readme():
    rows = '\n'.join(f'- **{a[0]}**: {a[1]} ' + ' | '.join(f'[{t}]({u})' for t, u in links(a, 'github')) for a in APPS)
    return f"""# BaltaJmn

Independent app developer in Spain. Small, focused apps for iPhone and Android.

All apps: [baltajmn.dev]({SITE})

If one of the apps is useful to you, you can [leave a tip]({KOFI}).

{rows}

Also by me: [TFT Guides](https://tftguides.net/), Teamfight Tactics comp guides in six languages, and [Deck Guides](https://deckguides.app/), unofficial Clash Royale counters and decks from real battles, in Spanish.
"""


def test():
    assert apple(1, 'web', 'hub') == 'https://apps.apple.com/app/apple-store/id1?pt=129564006&ct=web-hub&mt=8'
    assert play('a.b', 'web', 'hub') == 'https://play.google.com/store/apps/details?id=a.b&referrer=utm_source%3Dweb%26utm_campaign%3Dweb-hub'
    assert play('a.b', 'github').endswith('utm_source%3Dgithub%26utm_campaign%3Dgithub')
    assert len(featured()) == len(FEATURED), 'every featured app is in APPS'
    every, said = [a[0] for a in APPS + PENDING], [n for g in SAYS.values() for n, _ in g]
    assert sorted(every) == sorted(said), ('each app has one sentence', set(every) ^ set(said))
    assert all(s.endswith('.') and len(s) < 64 for g in SAYS.values() for _, s in g)
    assert all(os.path.exists(f'i/{slug(n)}.webp') for n in every), 'run assets.py'
    p, m, r, t = page(), more_page(), readme(), llms()
    assert p.count('<li><a ') == len(APPS) and all(f'</b> {e(says(a[0]))}</a>' in p for a in APPS)
    assert m.count('<li>') == len(APPS) and '&amp;ct=web-hub&amp;mt=8' in m and 'ct=github' not in p + m
    assert r.count('\n- **') == len(APPS) and 'ct=web-hub' not in r
    assert all(f'href="https://{d}/"' in p and f'https://{d}/' in r for d in ('tftguides.net', 'deckguides.app'))
    pages = [app_page(a) for a in featured()]
    for x in [p, m] + pages:  # the structured data parses and says what the page says
        ld = json.loads(x.split('<script type="application/ld+json">')[1].split('</script>')[0].replace('<\\/', '</'))
        assert ld['@graph']
        names = re.findall('view-transition-name:([a-z0-9]+)', x)
        assert len(names) == len(set(names)), 'a repeated name cancels the transition'
    for a, x in zip(featured(), pages):
        d = FEATURED[a[0]]
        assert f'ct=web-{d["slug"]}' in x and all(e(q) in x for q, _ in d['faq']) and len(d['faq']) >= 4
        assert '$' not in x and 'free trial' not in x.lower(), 'no prices, no trials: they change'
        assert d['slug'] == slug(a[0]) and all(os.path.exists(f"{d['slug']}/{n}.webp") for n in range(1, len(d['shots']) + 1))
        assert os.path.exists(f"og/{d['slug']}.png")
    assert t.count('\n## ') == len(FEATURED) + 1
    assert 'noindex' in lost() and 'canonical' not in lost() and 'noindex' not in p + m + ''.join(pages)
    assert all(ord(c) < 128 for c in p + m + r + t + lost() + ''.join(pages)), 'ASCII only'
    print('test ok')


if __name__ == '__main__':
    if '--test' in sys.argv:
        test(); sys.exit()
    APPS.extend(a for a in PENDING if on_sale(a[3]))
    out = {'index.html': page(), 'more/index.html': more_page(), 'llms.txt': llms(), 'README.md': readme(),
           'robots.txt': f'User-agent: *\nAllow: /\n\nSitemap: {SITE}sitemap.xml\n', f'{KEY}.txt': KEY, 'app-ads.txt': APP_ADS,
           'CNAME': 'baltajmn.dev\n', '.nojekyll': '', '404.html': lost()}
    out.update({f"{FEATURED[a[0]]['slug']}/index.html": app_page(a) for a in featured()})
    urls = [SITE] + [url(a) for a in featured()] + [SITE + 'more/']
    out['sitemap.xml'] = ('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
                          + ''.join(f'<url><loc>{u}</loc><lastmod>{date.today().isoformat()}</lastmod></url>\n' for u in urls) + '</urlset>\n')
    for path, text in out.items():
        os.makedirs(os.path.dirname(path) or '.', exist_ok=True)
        open(path, 'w').write(text)
    print('built', len(APPS), 'apps,', len(FEATURED), 'with a page')
