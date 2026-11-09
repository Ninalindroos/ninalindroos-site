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
import datetime, html, json, pathlib, re, sys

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


# ---------------------------------------------------------------- strukturdata
# Ersätter det gamla MusicGroup-blocket: hon är en person som sjunger och
# konfererar, inte en grupp. Två fält som låg nära till hands finns inte på
# Person i schema.org — genre hör till MusicGroup och areaServed till
# Organization — så de blir knowsAbout respektive homeLocation/workLocation.
JOB = {'fi': 'Laulaja ja juontaja',
       'sv': 'Sångerska och konferencier',
       'en': 'Singer and host'}

HOME = {'fi': 'Kauniainen', 'sv': 'Grankulla', 'en': 'Kauniainen'}

WORK = {'fi': ['Uusimaa', 'Helsinki', 'Espoo', 'Vantaa', 'Kauniainen'],
        'sv': ['Nyland', 'Helsingfors', 'Esbo', 'Vanda', 'Grankulla'],
        'en': ['Uusimaa', 'Helsinki', 'Espoo', 'Vantaa', 'Kauniainen']}

GENRES = {'fi': ['pop', 'iskelmä', 'rock', 'folk', 'soul', 'R&B', 'funk', 'jazz'],
          'sv': ['pop', 'schlager', 'rock', 'folk', 'soul', 'R&B', 'funk', 'jazz'],
          'en': ['pop', 'iskelmä', 'rock', 'folk', 'soul', 'R&B', 'funk', 'jazz']}

SAME_AS = [
    'https://open.spotify.com/artist/6fSB2ETywxqSjTmRN5jZI2',
    'https://www.youtube.com/@NinaLindroos',
    'https://www.tiktok.com/@lindhni',
    'https://www.instagram.com/nina_lindroos/',
    'https://www.facebook.com/p/Nina-Lindroos-Official-100064129415029/',
]


def plain(s):
    """Taggar bort, entiteter upp, blanksteg ihop."""
    return html.unescape(re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', '', s))).strip()


def schema(lang, page):
    """Person + FAQPage. Frågorna läses ur den färdigbyggda sidan, så
       strukturdatan inte kan glida ifrån det som faktiskt står där."""
    url = BASE + PATH[lang]
    person = {
        '@context': 'https://schema.org',
        '@type': 'Person',
        '@id': BASE + '/#person',        # samma person på alla tre sidorna
        'name': 'Nina Lindroos',
        'jobTitle': JOB[lang],
        'description': META[lang][1],
        'url': url,
        'mainEntityOfPage': url,
        'image': BASE + '/assets/og-image.jpg',
        'email': 'nina@ninalindroos.fi',
        'telephone': '+358440700967',
        'homeLocation': {'@type': 'Place', 'address': {
            '@type': 'PostalAddress',
            'addressLocality': HOME[lang],
            'addressCountry': 'FI'}},
        'workLocation': [{'@type': 'Place', 'name': n} for n in WORK[lang]],
        'knowsLanguage': ['fi', 'sv', 'en'],
        'knowsAbout': GENRES[lang],
        'sameAs': SAME_AS,
    }

    qa = re.findall(r'<h3 class="faq__q"[^>]*>(.*?)</h3>\s*<p class="faq__a"[^>]*>(.*?)</p>',
                    page, re.S)
    if len(qa) != 6:
        sys.exit('%s: expected 6 FAQ pairs in the built page, found %d' % (lang, len(qa)))
    faq = {
        '@context': 'https://schema.org',
        '@type': 'FAQPage',
        'inLanguage': lang,
        'mainEntity': [{'@type': 'Question', 'name': plain(q),
                        'acceptedAnswer': {'@type': 'Answer', 'text': plain(a)}}
                       for q, a in qa],
    }

    out = []
    for obj in (person, faq):
        j = json.dumps(obj, ensure_ascii=False, indent=2)
        if '</script' in j.lower():
            sys.exit('%s: schema would close the script tag early' % lang)
        out.append('<script type="application/ld+json">' + chr(10) + j + chr(10) + '</script>')
    return chr(10).join(out)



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

    # strukturdatan sist, när sidans text är den slutliga
    h = h.replace('</head>', schema(lang, h) + chr(10) + '</head>', 1)

    return h


def sitemap():
    """De tre sidorna, var och en med samtliga språkalternativ.

       Varje <url> måste räkna upp alla tre plus x-default, sig själv
       inräknad — annars läser Google inte ihop dem till en grupp.

       lastmod tas från src/page.html, alltså när innehållet ändrades, inte
       när bygget kördes. Ett datum som flyttar sig vid varje bygge slutar
       Google att lita på."""
    stamp = datetime.date.fromtimestamp(SRC.stat().st_mtime).isoformat()
    alts = ''.join(
        '    <xhtml:link rel="alternate" hreflang="%s" href="%s%s"/>\n' % (o, BASE, PATH[o])
        for o in LANGS) + \
        '    <xhtml:link rel="alternate" hreflang="x-default" href="%s/"/>\n' % BASE

    urls = ''
    for lang in LANGS:
        urls += ('  <url>\n'
                 '    <loc>%s%s</loc>\n'
                 '    <lastmod>%s</lastmod>\n'
                 '%s'
                 '  </url>\n' % (BASE, PATH[lang], stamp, alts))

    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"\n'
            '        xmlns:xhtml="http://www.w3.org/1999/xhtml">\n'
            + urls + '</urlset>\n')


def main():
    src = SRC.read_text(encoding='utf-8')
    for lang in LANGS:
        out = build(lang, src)
        left = re.findall(r'data-(?:fi|sv|en)(?:-aria|-alt)?=', out)
        if left:
            sys.exit('%s: %d language attributes survived' % (OUT[lang], len(left)))
        (ROOT / OUT[lang]).write_text(out, encoding='utf-8')
        print('  %-11s %-5s %6d bytes   %s' % (OUT[lang], lang, len(out.encode()), BASE + PATH[lang]))

    sm = sitemap()
    (ROOT / 'sitemap.xml').write_text(sm, encoding='utf-8')
    print('  %-11s %-5s %6d bytes   %d urls' % ('sitemap.xml', 'xml', len(sm.encode()), len(LANGS)))


if __name__ == '__main__':
    main()
