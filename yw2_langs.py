#!/usr/bin/env python3
"""Crée les fichiers de langue de l'éditeur (noms des objets et des Yo-kai) à partir des archives du jeu.

Utilisation (aucun module externe nécessaire) :
    python yw2_langs.py DOSSIER_ROMFS            -> cherche tous les yw2_lg_XX.fa dans ce dossier et ses sous-dossiers
    python yw2_langs.py .                        -> dossier courant (ou sans argument)
    python yw2_langs.py DOSSIER_ROMFS -o lang    -> dossier de sortie (par défaut : lang, à côté du script)
    python yw2_langs.py yw2_lg_en.fa yw2_lg_de.fa  -> ou des archives précises

Les fichiers créés (lang/en.json, lang/de.json, ...) sont lus par ykwhex.py (liste « Langue des noms »).
"""
import argparse, fnmatch, glob, json, os, re, struct, sys

from yw2_extract import read_index

LABELS = {'en': 'English', 'fr': 'Français', 'de': 'Deutsch', 'es': 'Español', 'it': 'Italiano',
          'nl': 'Nederlands', 'esus': 'Español (Amérique)', 'frca': 'Français (Canada)', 'ptbr': 'Português (Brésil)', 'ptpt': 'Português', 'enus': 'English (US)', 'engb': 'English (UK)', 'zhcn': '中文 (简体)', 'zhtw': '中文 (繁體)', 'ru': 'Русский', 'jp': '日本語', 'ja': '日本語', 'ko': '한국어', 'zh': '中文'}
FURI = re.compile(r'\[([^/\]]*)/[^\]]*\]')   # furigana japonais [漢字/かな] -> 漢字
NAME_TYPE = 0x2240EA93          # type d'entrée « nom » dans les fichiers *_text_*.cfg.bin
WANTED = {'items': 'item_text_*.cfg.bin', 'yokai': 'chara_text_*.cfg.bin'}


def parse_cfgbin(d):
    n, stroff, strlen, _ = struct.unpack_from('<IIII', d, 0)
    strs = d[stroff:stroff + strlen]

    def s(o):
        raw = strs[o:strs.find(b'\0', o)]
        for enc in ('utf-8', 'cp932'):      # le JAP est en Shift-JIS
            try:
                return raw.decode(enc)
            except UnicodeDecodeError:
                pass
        return raw.decode('utf-8', 'replace')
    p, ents = 0x10, []
    for _ in range(n):
        h, cnt = struct.unpack_from('<IB', d, p)
        p += 5
        types = [(d[p + i // 4] >> ((i % 4) * 2)) & 3 for i in range(cnt)]
        p += (cnt + 3) // 4
        p = (p + 3) & ~3
        vals = []
        for t in types:
            v = struct.unpack_from('<I', d, p)[0]
            p += 4
            vals.append(('s', s(v)) if t == 0 else ('i', v))
        ents.append((h, vals))
    return ents


def name_table(data):
    """{clé de texte (hex) : nom} à partir d'un fichier *_text_*.cfg.bin."""
    out = {}
    for h, vals in parse_cfgbin(data):
        if h == NAME_TYPE and vals and vals[0][0] == 'i':
            names = [FURI.sub(r'\1', x) for t, x in vals if t == 's' and x]   # retire le furigana [漢字/かな]
            if names:
                out['0x%08x' % vals[0][1]] = names[0]
    return out


def read_file(f, files, pattern):
    for path, off, size in files:
        if fnmatch.fnmatch(os.path.basename(path), pattern):
            f.seek(off)
            return os.path.basename(path), f.read(size)
    return None, None


def build(archive, outdir):
    """Crée un lang/XX.json par langue trouvée. Gère yw2_lg_XX.fa (1 langue) et les archives
    complètes (yw2_a.fa, yw1_a.fa) qui contiennent une ou plusieurs langues."""
    try:
        f = open(archive, 'rb')
        files = read_index(f)
    except (OSError, SystemExit, struct.error, IndexError) as e:
        print('  %s : lecture impossible (%s)' % (os.path.basename(archive), e))
        return None
    with f:
        return build_from(f, files, os.path.basename(archive), outdir)


def build_from(f, files, name_arc, outdir):
    """Comme build, mais à partir d'une archive déjà ouverte (f, index files)."""
    m = re.search(r'yw2_lg_([A-Za-z]+)\.fa$', name_arc)
    if True:
        if m:
            codes = [m.group(1).lower()]
        else:   # archive sans code de langue : on déduit les langues des fichiers chara_text_XX
            codes = []
            for p, _, _ in files:
                mm = re.fullmatch(r'chara_text_([A-Za-z]+)\.cfg\.bin', os.path.basename(p))
                if mm and mm.group(1).lower() not in codes:
                    codes.append(mm.group(1).lower())
            if not codes:
                print('  %s : aucun fichier chara_text_XX trouvé' % name_arc)
                return None
        paths = []
        for code in codes:
            result = {'code': code}
            for key, pattern in WANTED.items():
                pattern = pattern.replace('*', code)
                name, data = read_file(f, files, pattern)
                if data is None:
                    similar = [os.path.basename(p) for p, _, _ in files if key[:4] in os.path.basename(p) and 'text' in p][:6]
                    print('  %s : fichier « %s » introuvable. Fichiers voisins : %s' % (code, pattern, similar))
                    result = None
                    break
                result[key] = name_table(data)
                print('  %s : %s -> %d noms' % (code, name, len(result[key])))
            if result is None:
                continue
            result['label'] = LABELS.get(code, code)
            os.makedirs(outdir, exist_ok=True)
            path = os.path.join(outdir, code + '.json')
            with open(path, 'w', encoding='utf-8') as g:
                json.dump(result, g, ensure_ascii=False)
            print('  écrit :', path)
            paths.append(path)
    return paths or None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('sources', nargs='*', default=['.'], help='dossier du romfs ou archives yw2_lg_XX.fa (défaut : dossier courant)')
    ap.add_argument('-o', '--out', default=os.path.join(os.path.dirname(os.path.abspath(__file__)), 'lang'))
    args = ap.parse_args()
    archives = []
    for src in args.sources:
        if os.path.isdir(src):
            found = sorted(sorted(set(glob.glob(os.path.join(src, '**', 'yw2_lg_*.fa'), recursive=True) + glob.glob(os.path.join(src, '**', 'yw1_a.fa'), recursive=True))))
            if not found:
                print("Aucune archive yw2_lg_*.fa trouvée dans « %s » (sous-dossiers compris)." % os.path.abspath(src))
            archives += found
        elif os.path.isfile(src):
            archives.append(src)
        else:
            print("Chemin introuvable : « %s » (dossier courant : %s)." % (src, os.getcwd()))
            print("Astuce : si tu es déjà dans le dossier du jeu, lance simplement :  python yw2_langs.py .")
    if not archives:
        sys.exit("Rien à faire : indique le dossier qui contient les fichiers yw2_lg_XX.fa (le dossier « romfs » du jeu).")
    print('%d archive(s) trouvée(s) : %s' % (len(archives), ', '.join(os.path.basename(a) for a in archives)))
    ok = [a for a in archives if build(a, args.out)]
    print('%d langue(s) créée(s) sur %d.' % (len(ok), len(archives)))


if __name__ == '__main__':
    main()
