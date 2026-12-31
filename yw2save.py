"""Chiffrement/déchiffrement des sauvegardes Yo-kai Watch 2 (3DS) : game1.yw / head.yw.

game1.yw : [nonce 12 o][4 o à zéro][tag AES-CCM 16 o][données chiffrées en AES-CCM]
           données = corps (XOR) + CRC32 du corps (u32) + graine (u32)
head.yw  : pas d'AES : corps (XOR) + CRC32 du corps (u32) + graine (u32)
Couche XOR : flux dérivé de la graine (xorshift128 -> permutation de 256 octets).
"""
import os, struct, zlib
from ywi18n import T
from cryptography.hazmat.primitives.ciphers.aead import AESCCM

KEY = b'5+NI8WVq09V7LI5w'
M = 0xFFFFFFFF


def _primes():
    out, n = [], 3
    while len(out) < 256:
        if all(n % p for p in range(2, int(n ** .5) + 1)):
            out.append(n)
        n += 2
    return out

PR = _primes()


class _XS:
    def __init__(s, seed):
        s.st = [0x6c078966, 0xdd5254a5, 0xb9523b81, 0x03df95b3]
        if seed:
            m = 0x6c078965
            a = ((seed ^ (seed >> 30)) * m + 1) & M
            b = (((a ^ (a >> 30)) * m) + 2) & M
            c = (((b ^ (b >> 30)) * m) + 3) & M
            s.st[0], s.st[1], s.st[2] = a, b, c

    def next(s):
        x, y, z, w = s.st
        t = (x ^ (x << 11)) & M
        t ^= t >> 8
        n = (w ^ (w >> 19) ^ t) & M
        s.st = [y, z, w, n]
        return n


def _perm(seed):
    r = _XS(seed)
    S = list(range(256))
    for _ in range(0x1000):
        v = r.next() & 0xFFFF
        a, b = v & 0xff, v >> 8
        if a != b:
            ia, ib = S[a], S[b]
            S[ia], S[ib] = S[ib], S[ia]
    return S


def xor_layer(buf, seed):
    """Involution : la même fonction chiffre et déchiffre."""
    S = _perm(seed)
    out = bytearray(buf)
    p = 0
    for i in range(len(buf)):
        if (i & 0xff) == 0:
            p = PR[S[(i >> 8) & 0xff]]
        out[i] ^= S[(((i & 0xff) + 1) * p) & 0xff]
    return bytes(out)


# ---------------------------------------------------------------- ordre des sections
# Le jeu exige que les 15 sections du fichier soient dans un ordre calculé à partir du CRC32 des
# sections n°1 et n°7 (la n°7 contient la boîte des Yo-kai). Principe tiré de yw_save (togenyan, MIT).
_ORDER0 = [0x01, 0x03, 0x0B, 0x0F, 0x10, 0x11, 0x02, 0x07,
           0x08, 0x0C, 0x0D, 0x0E, 0x12, 0x14, 0x15, 0x00]
_BAD_TYPES = (0x00, 0x04, 0x05, 0x06, 0x09, 0x0A, 0x13)


def _parse_sections(p):
    """Renvoie (début, fin, [(type, début, taille)]) de la zone des sections, ou None."""
    if len(p) < 16:
        return None
    a, b = struct.unpack_from('<H2xI', p, 0)
    if a != 0xFFFE or (b & 0xFF) != 0xF1:
        return None
    pos = 8
    while pos + 8 <= len(p) - 4:
        a, b = struct.unpack_from('<H2xI', p, pos)
        if a != 0xFFFE:
            return None
        t, size = b & 0xFF, b >> 8
        if t == 0xF2:
            pos += 8 + size + 4
        elif t == 0xF3:
            start = pos + 8
            end = start + size
            secs = []
            off = start
            while off < end:
                c, d = struct.unpack_from('<H2xI', p, off)
                if c != 0xFFFE:
                    return None
                st, sz = d & 0xFF, (d >> 8) + 12
                if st in _BAD_TYPES:
                    return None
                secs.append((st, off, sz))
                off += sz
            return start, end, secs
        else:
            return None
    return None


class _XS32:
    def __init__(self, seed):
        self.s = [0x6C078966, 0xDD5254A5, 0xB9523B81, 0x03DF95B3]
        if seed:
            m = 0x6C078965
            a = (((seed ^ (seed >> 30)) * m) + 1) & M
            b = (((a ^ (a >> 30)) * m) + 2) & M
            c = (((b ^ (b >> 30)) * m) + 3) & M
            self.s[0], self.s[1], self.s[2] = a, b, c

    def rnd(self, n):
        x, y = self.s[0], self.s[3]
        self.s[0], self.s[1], self.s[2] = self.s[1], self.s[2], self.s[3]
        x ^= (x << 11) & M
        x ^= x >> 8
        y ^= y >> 19
        self.s[3] = (x ^ y) & M
        return self.s[3] % n


def expected_order(p, secs):
    data = {t: bytes(p[o:o + z]) for t, o, z in secs}
    if 0x01 not in data or 0x07 not in data:
        return None
    r1 = _XS32(zlib.crc32(data[0x01]) & M)
    r7 = _XS32(zlib.crc32(data[0x07]) & M)
    st = list(_ORDER0)
    for i in range(5, 0, -1):
        pos = r1.rnd(i + 1)
        st[pos + 1], st[i + 1] = st[i + 1], st[pos + 1]
    for i in range(6, 0, -1):
        pos = r7.rnd(i + 1)
        st[pos + 8], st[i + 8] = st[i + 8], st[pos + 8]
    return st[:15]


def section_order_ok(p):
    r = _parse_sections(p)
    if not r:
        return None
    exp = expected_order(p, r[2])
    return exp is not None and [t for t, _, _ in r[2]][:15] == exp


def fix_section_order(plain):
    """Remet les sections dans l'ordre exigé par le jeu. Renvoie les octets (inchangés si déjà bon)."""
    p = bytes(plain)
    r = _parse_sections(p)
    if not r:
        return p
    start, end, secs = r
    exp = expected_order(p, secs)
    types = [t for t, _, _ in secs]
    if types == sorted(types):          # Esprits farceurs / Fantômes bouffis : ordre simple, à garder tel quel
        return p
    if exp is None or types[:15] == exp or sorted(types) != sorted(exp) or len(secs) != 15:
        return p
    by = {t: p[o:o + z] for t, o, z in secs}
    return p[:start] + b''.join(by[t] for t in exp) + p[end:]


class SaveError(Exception):
    pass


def decode_game(raw):
    """game1.yw -> contenu clair (bytes)."""
    if len(raw) < 0x28:
        raise SaveError(T("fichier trop court"))
    try:
        p = AESCCM(KEY, tag_length=16).decrypt(raw[:12], raw[0x20:] + raw[0x10:0x20], None)
    except Exception:
        raise SaveError(T("Échec d'authentification AES-CCM : fichier corrompu ou pas un game1.yw de YW2"))
    return _unwrap(p)


def decode_head(raw):
    """head.yw -> contenu clair (bytes)."""
    return _unwrap(raw)


def _unwrap(p):
    crc, seed = struct.unpack('<II', p[-8:])
    body = p[:-8]
    if zlib.crc32(body) & M != crc:
        raise SaveError(T("CRC32 invalide"))
    return xor_layer(body, seed)


def _wrap(plain, seed=None):
    if seed is None:
        seed = struct.unpack('<I', os.urandom(4))[0] or 1
    body = xor_layer(plain, seed)
    return body + struct.pack('<II', zlib.crc32(body) & M, seed)


def encode_head(plain, seed=None):
    return _wrap(plain, seed)


def encode_game(plain, seed=None, nonce=None):
    plain = fix_section_order(plain)
    nonce = nonce or os.urandom(12)
    enc = AESCCM(KEY, tag_length=16).encrypt(nonce, _wrap(plain, seed), None)
    ct, tag = enc[:-16], enc[-16:]
    return nonce + b'\0\0\0\0' + tag + ct
