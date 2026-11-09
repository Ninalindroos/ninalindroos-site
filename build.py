# -*- coding: utf-8 -*-
"""Bygger de tre språksidorna ur src/page.html.

Sajten hade ett enda index.html där alla tre språken låg som data-attribut
och byttes med JavaScript. Sökmotorer indexerar inte attribut, så bara
finskan fanns att hitta. Här blir varje språk en riktig sida med sin text i
HTML:en, sitt eget lang, sin canonical och hreflang till de andra två.

Körs för hand när innehållet ändras:

    python build.py

Utfilerna checkas in, så Vercel bygger fortfarande ingenting.
"""
import pathlib, re, sys

ROOT = pathlib.Path(__file__).parent
SRC  = ROOT / 'src' / 'page.html'
BASE = 'https://www.ninalindroos.fi'

# Sidtitel och beskrivning per språk. Låg förut i META i script.js.
META = {
  'fi': ('Nina Lindroos — Laulaja ja juontaja',
         'Laulua ja juontoa juhliin, yritystilaisuuksiin ja tapahtumiin. Jokainen kokonaisuus rakentuu tilaisuuden, tunnelman ja toiveiden mukaan.'),
  'sv': ('Nina Lindroos — Sångerska och konferencier',
         'Sång och konferencierskap för fester, företagsevenemang och tillställningar. Varje helhet byggs enligt tillfället, stämningen och önskemålen.'),
  'en': ('Nina Lindroos — Singer and host',
         'Singing and hosting for parties, corporate events and celebrations. Every set is built around the occasion, the atmosphere and your wishes.'),
}
LOCALE = {'fi': 'fi_FI', 'sv': 'sv_FI', 'en': 'en_GB'}
PATH   = {'fi': '/',     'sv': '/sv',   'en': '/en'}
OUT    = {'fi': 'index.html', 'sv': 'sv.html', 'en': 'en.html'}
LANGS  = ('fi', 'sv', 'en')


def esc_attr(s):
    return s.replace('&', '&amp;').replace('"', '&quot;')


def build(lang, src):
    h = src

    # ---- texten: data-<lang> blir elementets riktiga innehåll -------------
    def swap(m):
        tag, attrs, inner = m.group(1), m.group(2), m.group(3)
        v = re.search(r'\bdata-%s="([^"]*)"' % lang, attrs)
        return '<%s%s>%s</%s>' % (tag, attrs, v.group(1), tag) if v else m.group(0)
    h = re.sub(r'<([a-z0-9]+)\b([^>]*\bdata-fi="[^"]*"[^>]*)>(.*?)</\1>', swap, h, flags=re.S)

    # ---- aria-label och alt ur sina egna attribut ------------------------
    for kind in ('aria', 'alt'):
        target = 'aria-label' if kind == 'aria' else 'alt'
        def put(m, kind=kind, target=target):
            tag, attrs = m.group(1), m.group(2)
            v = re.search(r'\bdata-%s-%s="([^"]*)"' % (lang, kind), attrs)
            if not v:
                return m.group(0)
            if re.search(r'\b%s="[^"]*"' % target, attrs):
                attrs = re.sub(r'\b%s="[^"]*"' % target, '%s="%s"' % (target, v.group(1)), attrs, count=1)
            else:
                attrs = ' %s="%s"%s' % (target, v.group(1), attrs)
            return '<%s%s>' % (tag, attrs)
        h = re.sub(r'<([a-z0-9]+)\b([^>]*\bdata-fi-%s="[^"]*"[^>]*)>' % kind, put, h)

    # ---- plocka bort alla språkattribut; sidan bär ett språk nu ----------
    h = re.sub(r'\s*\bdata-(?:fi|sv|en)(?:-aria|-alt)?="[^"]*"', '', h)

    # ---- head ------------------------------------------------------------
    title, desc = META[lang]
    url = BASE + PATH[lang]
    h = h.replace('<html lang="fi">', '<html lang="%s">' % lang, 1)
    h = re.sub(r'<title>.*?</title>', '<title>%s</title>' % title, h, count=1, flags=re.S)
    h = re.sub(r'<meta name="description" content="[^"]*">',
               '<meta name="description" content="%s">' % esc_attr(desc), h, count=1)
    h = re.sub(r'<link rel="canonical" href="[^"]*">',
               '<link rel="canonical" href="%s">' % url, h, count=1)
    h = re.sub(r'<meta property="og:url" content="[^"]*">',
               '<meta property="og:url" content="%s">' % url, h, count=1)
    h = re.sub(r'<meta property="og:title" content="[^"]*">',
               '<meta property="og:title" content="%s">' % esc_attr(title), h, count=1)
    h = re.sub(r'<meta property="og:description" content="[^"]*">',
               '<meta property="og:description" content="%s">' % esc_attr(desc), h, count=1)
    h = re.sub(r'<meta property="og:locale" content="[^"]*">\s*(<meta property="og:locale:alternate" content="[^"]*">\s*)*',
               '<meta property="og:locale" content="%s">\n' % LOCALE[lang] +
               ''.join('<meta property="og:locale:alternate" content="%s">\n' % LOCALE[o]
                       for o in LANGS if o != lang), h, count=1)

    alts = ''.join('<link rel="alternate" hreflang="%s" href="%s%s">\n' % (o, BASE, PATH[o]) for o in LANGS)
    alts += '<link rel="alternate" hreflang="x-default" href="%s/">\n' % BASE
    h = h.replace('<link rel="canonical"', alts + '<link rel="canonical"', 1)

    # ---- språkvalet blir länkar i stället för knappar ---------------------
    def lang_link(m):
        code = m.group(1)
        cur = ' aria-current="page"' if code == lang else ''
        return ('<a class="lang" href="%s" hreflang="%s"%s>%s</a>'
                % (PATH[code], code, cur, code.upper()))
    h, n = re.subn(r'<button type="button" class="lang" data-lang="([a-z]{2})"[^>]*>([A-Z]{2})</button>',
                   lang_link, h)
    if n != 3:
        sys.exit('language switch: expected 3 buttons, rewrote %d' % n)

    return h


def main():
    src = SRC.read_text(encoding='utf-8')
    for lang in LANGS:
        out = build(lang, src)
        left = re.findall(r'data-(?:fi|sv|en)(?:-aria|-alt)?=', out)
        if left:
            sys.exit('%s: %d language attributes survived' % (OUT[lang], len(left)))
        (ROOT / OUT[lang]).write_text(out, encoding='utf-8')
        print('  %-11s %-5s %6d bytes   %s' % (OUT[lang], lang, len(out.encode()), BASE + PATH[lang]))


if __name__ == '__main__':
    main()
