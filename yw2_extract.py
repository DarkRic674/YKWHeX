#!/usr/bin/env python3
"""Extracteur d'archives .fa (format ARC0 de Level-5) - Yo-kai Watch 2.

  python yw2_extract.py list    yw2_a.fa [--grep MOT]      -> liste les fichiers (nom, position, taille)
  python yw2_extract.py extract yw2_a.fa NOM [NOM...] -o dossier   (NOM peut contenir * ?)
  python yw2_extract.py pack    yw2_a.fa -o dossier        -> extrait les fichiers utiles à l'éditeur
Aucun module externe nécessaire.
"""
import argparse, fnmatch, os, struct, sys, zlib


def lz10(src, size):
    out = bytearray(); i = 0
    while len(out) < size:
        flag = src[i]; i += 1
        for b in range(7, -1, -1):
            if len(out) >= size: break
            if (flag >> b) & 1 == 0:
                out.append(src[i]); i += 1
            else:
                b0, b1 = src[i], src[i + 1]; i += 2
                ln = (b0 >> 4) + 3; disp = (((b0 & 15) << 8) | b1) + 1
                for _ in range(ln):
                    if len(out) >= size: break
                    out.append(out[-disp])
    return bytes(out)


def rle(src, size):
    out = bytearray(); i = 0
    while len(out) < size:
        flag = src[i]; i += 1
        if flag & 0x80:
            out += bytes([src[i]]) * ((flag & 0x7f) + 3); i += 1
        else:
            out += src[i:i + flag + 1]; i += flag + 1
    return bytes(out[:size])


def huffman4(src, size):
    half = huffman8(src, size * 2)          # une feuille = 4 bits, quartet bas d'abord
    return bytes((half[i] & 15) | ((half[i + 1] & 15) << 4) for i in range(0, size * 2, 2))


def huffman8(src, size):
    ts = src[0]; tree = src[:(ts + 1) * 2]; bs = src[(ts + 1) * 2:]
    out = bytearray(); p = 1
    for w in range(0, len(bs) - 3, 4):
        v = struct.unpack_from('<I', bs, w)[0]
        for k in range(31, -1, -1):
            b = (v >> k) & 1; n = tree[p]
            nxt = (p & ~1) + 2 * ((n & 0x3f) + 1) + b
            if (n >> (7 - b)) & 1:
                out.append(tree[nxt]); p = 1
                if len(out) >= size: return bytes(out)
            else:
                p = nxt
    return bytes(out)


def l5decode(blob):
    h = struct.unpack_from('<I', blob, 0)[0]; t = h & 7; size = h >> 3; src = blob[4:]
    if t == 0: return src[:size]
    if t == 1: return lz10(src, size)
    if t == 2: return huffman4(src, size)
    if t == 3: return huffman8(src, size)
    if t == 4: return rle(src, size)
    raise SystemExit("Type de compression %d non géré" % t)


def read_index(f):
    f.seek(0); hd = f.read(0x48)
    if hd[:4] != b'ARC0': raise SystemExit("Ce n'est pas une archive ARC0")
    _, _, fent_off, name_off, data_off = struct.unpack_from('<5I', hd, 4)
    f.seek(fent_off); ents_raw = l5decode(f.read(name_off - fent_off))
    f.seek(name_off); names_raw = l5decode(f.read(data_off - name_off))
    ents = [struct.unpack_from('<IIII', ents_raw, i * 16) for i in range(len(ents_raw) // 16)]
    names = [n for n in names_raw.split(b'\0') if n]
    byhash = {}
    for e in ents: byhash.setdefault(e[0], []).append(e)
    files = []; cur = ''; used = {}
    for raw in names:
        n = raw.decode('utf-8', 'replace')
        if n.endswith('/'): cur = n; continue
        h = zlib.crc32(raw) & 0xffffffff
        k = used.get(h, 0); used[h] = k + 1
        lst = byhash.get(h, [])
        if k < len(lst):
            files.append((cur + n, data_off + lst[k][2], lst[k][3]))
    return files


PACK = ['chara_base_*.cfg.bin', 'chara_param_*.cfg.bin', 'chara_ability_*.cfg.bin',
        'item_config_*.cfg.bin', 'skill_config_*.cfg.bin', 'soul_config_*.cfg.bin']


def extract(f, files, patterns, outdir):
    os.makedirs(outdir, exist_ok=True); n = 0; seen = {}
    for path, off, size in files:
        base = os.path.basename(path)
        if any(fnmatch.fnmatch(base, p) or fnmatch.fnmatch(path, p) for p in patterns):
            f.seek(off); data = f.read(size)
            name = base
            if name in seen: name = '%d_%s' % (seen[name], base)
            seen[base] = seen.get(base, 0) + 1
            open(os.path.join(outdir, name), 'wb').write(data)
            print('extrait', name, size, 'octets'); n += 1
    if n == 0: print('Aucun fichier ne correspond.')


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd', required=True)
    a = sub.add_parser('list'); a.add_argument('archive'); a.add_argument('--grep', default='')
    b = sub.add_parser('extract'); b.add_argument('archive'); b.add_argument('names', nargs='+'); b.add_argument('-o', required=True)
    c = sub.add_parser('pack'); c.add_argument('archive'); c.add_argument('-o', required=True)
    args = ap.parse_args()
    with open(args.archive, 'rb') as f:
        files = read_index(f)
        if args.cmd == 'list':
            for path, off, size in files:
                if args.grep.lower() in path.lower(): print('%s\t%d\t%d' % (path, off, size))
        elif args.cmd == 'extract':
            extract(f, files, args.names, args.o)
        else:
            extract(f, files, PACK, args.o)

if __name__ == '__main__':
    main()
