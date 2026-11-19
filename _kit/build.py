"""Build a creator mockup page from a JSON config.

Usage: python3 _kit/build.py <config.json> <out.html>

The config is the object rendered by template.html (see _kit/example-config.json),
plus build-only keys:
  theme  : CSS custom properties string (colors, --serif, --serif-w)
  fonts  : [[family, fontsource-package, weight], ...]  (headline font; body is Figtree,
           or IBM Plex Sans Hebrew when "he": true)
  img    : {key: absolute path to a .jpg}
  he     : true for Hebrew/RTL pages
Everything (fonts, images, GSAP) is inlined, so the output is one self-contained file.
"""
import base64, json, os, subprocess, sys
KIT = os.path.dirname(os.path.abspath(__file__))
NM = os.path.join(KIT, 'node_modules')

def ensure(pkgs):
    missing = [p for p in pkgs if not os.path.isdir(os.path.join(NM, p))]
    if missing:
        subprocess.run(['npm', 'i', '--silent', '--prefix', KIT] + missing, check=True)

def font(fam, pkg, w, subset='latin', rng=None):
    p = os.path.join(NM, '@fontsource', pkg, 'files', f'{pkg}-{subset}-{w}-normal.woff2')
    b = base64.b64encode(open(p, 'rb').read()).decode()
    r = f';unicode-range:{rng}' if rng else ''
    return f"@font-face{{font-family:'{fam}';font-weight:{w};font-display:swap;src:url(data:font/woff2;base64,{b}) format('woff2'){r}}}\n"

HE = 'U+0590-05FF,U+200C-2010,U+20AA,U+25CC,U+FB1D-FB4F'

def main(cfg_path, out):
    cfg = json.load(open(cfg_path, encoding='utf8'))
    he = cfg.get('he', False)
    pkgs = ['gsap', '@fontsource/figtree'] + ['@fontsource/' + f[1] for f in cfg['fonts']]
    if he: pkgs.append('@fontsource/ibm-plex-sans-hebrew')
    ensure(pkgs)
    fonts = ''
    if he:
        for w in (400, 500, 600, 700):
            fonts += font('Figtree', 'ibm-plex-sans-hebrew', w, 'hebrew', HE) + font('Figtree', 'ibm-plex-sans-hebrew', w, 'latin')
    else:
        for w in (400, 500, 600, 700): fonts += font('Figtree', 'figtree', w)
    for fam, pkg, w in cfg.pop('fonts'):
        fonts += font(fam, pkg, w, 'hebrew' if he and os.path.exists(os.path.join(NM, '@fontsource', pkg, 'files', f'{pkg}-hebrew-{w}-normal.woff2')) else 'latin')
    cfg['img'] = {k: 'data:image/jpeg;base64,' + base64.b64encode(open(v, 'rb').read()).decode() for k, v in cfg['img'].items()}
    G = os.path.join(NM, 'gsap', 'dist')
    t = open(os.path.join(KIT, 'template.html'), encoding='utf8').read()
    t = (t.replace('{{LANG}}', 'he' if he else 'en').replace('{{DIR}}', 'rtl' if he else 'ltr')
          .replace('{{TITLE}}', cfg['title']).replace('{{FONTS}}', fonts).replace('{{THEME}}', cfg.pop('theme'))
          .replace('{{GSAP}}', open(os.path.join(G, 'gsap.min.js')).read())
          .replace('{{ST}}', open(os.path.join(G, 'ScrollTrigger.min.js')).read())
          .replace('{{CONFIG}}', json.dumps(cfg, ensure_ascii=False)))
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    open(out, 'w', encoding='utf8').write(t)
    print(out, round(len(t) / 1024), 'KB')

if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
