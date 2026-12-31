"""Sauvegardes de Yo-kai Watch 3 (3DS) : game1.yw + head.yw.

Même enveloppe que Yo-kai Watch 2 (AES-CCM + couche XOR + CRC32), mais la clé AES est calculée à partir de head.yw :
les deux fichiers d'une même sauvegarde vont donc toujours ensemble.
"""
import json, os, random, struct, time, zlib
from cryptography.hazmat.primitives.ciphers.aead import AESCCM
from ywi18n import T
from ywkey import KeyItems
from yw2save import KEY, SaveError, _XS, _XS32, _parse_sections, _unwrap, _wrap

ROOT = os.path.dirname(os.path.abspath(__file__))
SLOTS, REC = 656, 0x54
GEAR_CAP = 48
EQUIP_CAP = 110                         # sous-bloc de type 5 de la section 3 : 1320 octets, 12 par équipement
# fiche d'un Yo-kai
R_SPECIES, R_XP, R_HP, R_BONUS, R_COUNT, R_MOVES, R_LEVEL, R_PERS = 0x04, 0x28, 0x2C, 0x34, 0x40, 0x46, 0x49, 0x4C
MEDAL = (0x77C, 0x7FC, 0x87C)          # section 1 : trois tableaux de bits, indice = numéro de Médaillium
G1 = [3, 11, 15, 17, 2, 23, 24, 35]     # ordre de base des sections, mélangé d'après le CRC32 des sections 1 et 7
G2 = [8, 29, 12, 13, 14, 18, 20, 21, 32, 33, 34, 41]


def game_key(head, slot=0):
    """Clé AES d'un game1.yw à partir du contenu clair de head.yw (slot 0 = game1)."""
    b = 0x20 + 0xA8 * slot
    flags = struct.unpack_from('<20I', head, b + 0x30)
    if not flags[0] & 0x1000:
        return KEY
    r = _XS(struct.unpack_from('<I', head, 0x0C)[0] ^ flags[2])
    for _ in range(sum(struct.unpack_from('<6I', head, b + 0x40)) & 0xFF):
        r.next()
    return bytes(r.next() & 0xFF for _ in range(16))


def _shuffle(lst, seed):
    r, l = _XS32(seed), list(lst)
    for i in range(len(l) - 1, 0, -1):
        j = r.rnd(i + 1)
        l[i], l[j] = l[j], l[i]
    return l


def expected_order(p):
    d = {t: p[o:o + z] for t, o, z in _parse_sections(p)[2]}
    return [1] + _shuffle(G1, zlib.crc32(d[1])) + [7] + _shuffle(G2, zlib.crc32(d[7])) + [42]


def fix_order(p):
    start, end, secs = _parse_sections(p)
    d = {t: p[o:o + z] for t, o, z in secs}
    exp = expected_order(p)
    if sorted(d) != sorted(exp):
        raise SaveError(T('Liste de sections inattendue'))
    return p[:start] + b''.join(d[t] for t in exp) + p[end:]


def find_head(game_path):
    return os.path.join(os.path.dirname(os.path.abspath(game_path)), 'head.yw')


def available_langs():
    d = os.path.join(ROOT, 'lang_yw3')
    return sorted(fn[:-5] for fn in os.listdir(d) if fn.endswith('.json')) if os.path.isdir(d) else []


def load_lang(lang):
    with open(os.path.join(ROOT, 'lang_yw3', lang + '.json'), encoding='utf-8') as f:
        return json.load(f)


class Save3(KeyItems):
    def __init__(self, path, head_path=None, lang='fr'):
        self.path = path
        self.head_path = head_path or find_head(path)
        head_path = head_path or find_head(path)
        if not os.path.exists(head_path):
            raise SaveError(T("Il faut aussi le head.yw de la même sauvegarde, dans le même dossier."))
        with open(head_path, 'rb') as f:
            head = _unwrap(f.read())
        with open(path, 'rb') as f:
            raw = f.read()
        for slot in range(2):                 # un head.yw décrit deux emplacements de sauvegarde
            self.key = game_key(head, slot)
            try:
                self.p = bytearray(self._decode(raw))
                break
            except SaveError:
                if slot:
                    raise
        self._locate()
        with open(os.path.join(ROOT, 'yw3_data.json'), encoding='utf-8') as f:
            self.data = json.load(f)
        self.set_lang(lang)

    def _decode(self, raw):
        try:
            d = AESCCM(self.key, tag_length=16).decrypt(raw[:12], raw[32:] + raw[16:32], None)
        except Exception:
            raise SaveError(T("game1.yw et head.yw ne vont pas ensemble, ou ce n'est pas une sauvegarde de Yo-kai Watch 3."))
        return _unwrap(d)

    def _locate(self):
        r = _parse_sections(bytes(self.p))
        if not r:
            raise SaveError(T('Structure non reconnue'))
        self.sec = {t: o for t, o, z in r[2]}
        size = {t: z for t, o, z in r[2]}
        if (size.get(7), size.get(1), size.get(3), size.get(8)) != (55116, 3296, 12144, 2928):
            raise SaveError(T('Tailles de sections inattendues'))
        self.box = self.sec[7] + 8
        self.items_off = self.sec[3] + 0x10
        self.items_cap = (struct.unpack_from('<I', self.p, self.sec[3] + 0x0C)[0] >> 8) // 12
        e = self.sec[3] + 0x1D24
        if struct.unpack_from('<I', self.p, e + 4)[0] != 0x52805:
            raise SaveError(T('Liste des équipements introuvable'))
        self.equip_off = e + 8
        self.money_off = self.sec[8] + 0x10
        self.gear_off = self.sec[35] + 0x10            # réserve des Blasters : épées et boucliers
        if struct.unpack_from('<I', self.p, self.gear_off - 4)[0] != 0x24024:
            raise SaveError(T('Réserve des épées et boucliers introuvable'))
        self.order_off = self.sec[8] + 0x128

    def set_lang(self, lang):
        L = load_lang(lang)
        self.lang = lang
        self.yokai = {int(k, 16): L['yokai'].get(v['t'], '?') for k, v in self.data['yokai'].items()}
        self.items = {int(k, 16): {'n': L['items'].get(v['t'], '?'), 'c': v['c'], 's': v.get('s'), 'v': v.get('v', 2)} for k, v in self.data['items'].items()}

    # -- argent (en centimes)
    def get_money(self): return struct.unpack_from('<I', self.p, self.money_off)[0]

    def set_money(self, v):
        if not 0 <= v <= 9999999:
            raise ValueError(T('Montant hors limites'))
        struct.pack_into('<I', self.p, self.money_off, v)

    # -- objets
    def consumables(self):
        out = []
        for i in range(self.items_cap):
            n, n2, key, cnt = struct.unpack_from('<HHII', self.p, self.items_off + 12 * i)
            if key:
                out.append({'slot': i, 'serial': n2, 'key': key, 'count': cnt})
        return out

    def set_cons_count(self, slot, count):
        if not 1 <= count <= 99:
            raise ValueError(T('Quantité hors limites (1-99)'))
        struct.pack_into('<I', self.p, self.items_off + 12 * slot + 8, count)

    def add_cons(self, key, count):
        L = self.consumables()
        for e in L:
            if e['key'] == key:
                return self.set_cons_count(e['slot'], count)
        i = len(L)
        if [e['slot'] for e in L] != list(range(i)) or i >= self.items_cap:
            raise ValueError(T("Inventaire plein, ou numéroté d'une façon non gérée."))
        used = {e['serial'] - 1 for e in L}
        n = max(used, default=-1) + 1
        if n >= self.items_cap:
            n = next(x for x in range(self.items_cap) if x not in used)
        struct.pack_into('<HHII', self.p, self.items_off + 12 * i, n, n + 1, key, 0)
        self.set_cons_count(i, count)

    # -- objets et équipements : suppression d'une ligne, les suivantes remontent
    def _drop_row(self, off, size, count, slot):
        if not 0 <= slot < count:
            raise ValueError(T('Emplacement invalide'))
        self.p[off + slot * size:off + count * size] = self.p[off + (slot + 1) * size:off + count * size] + bytes(size)

    def remove_cons(self, slot):
        self._drop_row(self.items_off, 12, len(self.consumables()), slot)

    def equipment(self):
        out = []
        for k in range(EQUIP_CAP):
            idx, _, key, cnt = struct.unpack_from('<HHII', self.p, self.equip_off + k * 12)
            if key == 0:
                break
            out.append({'slot': k, 'idx': idx, 'key': key, 'count': cnt & 0xFFFF})
        return out

    def add_equip(self, key):
        lst = self.equipment()
        if any(e['key'] == key for e in lst):
            raise ValueError(T('Cet équipement est déjà présent.'))
        used = {e['idx'] & 0xFFF for e in lst}
        n = next((i for i in range(max(used, default=-1) + 1, EQUIP_CAP)), None)
        if n is None:
            n = next((i for i in range(EQUIP_CAP) if i not in used), None)
        if n is None or len(lst) >= EQUIP_CAP:
            raise ValueError(T("Liste d'équipements pleine"))
        struct.pack_into('<HHII', self.p, self.equip_off + len(lst) * 12, 0x1000 + n, n + 1, key, 1)

    def remove_equip(self, slot):
        self._drop_row(self.equip_off, 12, len(self.equipment()), slot)

    # -- épées et boucliers : réserve de 48 lignes de 12 octets (indice, série, objet, position, renfort, pouvoir, -)
    def gear(self):
        rows = [struct.unpack_from('<HHI4B', self.p, self.gear_off + 12 * i) for i in range(GEAR_CAP)]
        return [dict(slot=i, idx=r[0], serial=r[1], key=r[2], pos=r[3], level=r[4], power=r[5]) for i, r in enumerate(rows) if r[2]]

    def add_gear(self, key):
        rows = self.gear()
        used, pos = {e['idx'] & 0xFFF for e in rows}, {e['pos'] for e in rows}
        if len(rows) >= GEAR_CAP or [e['slot'] for e in rows] != list(range(len(rows))):
            raise ValueError(T("Réserve pleine, ou rangée d'une façon non gérée."))
        n = next(i for i in range(GEAR_CAP) if i not in used)
        # pouvoir à 0 : invalide pour les objets qui en ont un, le jeu en choisit alors un lui-même au chargement
        struct.pack_into('<HHI4B', self.p, self.gear_off + 12 * len(rows), n, max((e['serial'] for e in rows), default=0) + 1, key,
                         next(i for i in range(GEAR_CAP + 1) if i not in pos), 0, 0, 0)

    def remove_gear(self, slot):
        self._drop_row(self.gear_off, 12, len(self.gear()), slot)

    # -- Yo-kai
    def _r(self, slot): return self.box + REC * slot

    def yokai_list(self):
        out = []
        for s in range(SLOTS):
            o = self._r(s)
            idx, ser, sp = struct.unpack_from('<HHI', self.p, o)
            if sp:
                hp, mk = struct.unpack_from('<HH', self.p, o + R_HP)
                out.append({'slot': s, 'idx': idx, 'serial': ser, 'species': sp, 'name': self.yokai.get(sp, '?'),
                            'xp': struct.unpack_from('<I', self.p, o + R_XP)[0], 'hp': hp, 'marker': mk, 'level': self.p[o + R_LEVEL],
                            'moves': list(self.p[o + R_MOVES:o + R_MOVES + 3]), 'bonus': list(self.p[o + R_BONUS:o + R_BONUS + 5]),
                            'pers': self.p[o + R_PERS]})
        return out

    def set_level(self, slot, lv):
        if not 1 <= lv <= 99:
            raise ValueError(T('Niveau hors limites (1-99)'))
        self.p[self._r(slot) + R_LEVEL] = lv
        struct.pack_into('<I', self.p, self._r(slot) + R_XP, 0)

    def set_hp(self, slot, hp):
        if not 1 <= hp <= 999:
            raise ValueError(T('PV hors limites (1-999)'))
        struct.pack_into('<H', self.p, self._r(slot) + R_HP, hp)

    def set_moves(self, slot, lv):
        if len(lv) != 3 or not all(1 <= x <= 10 for x in lv):
            raise ValueError(T("Niveaux d'attaque hors limites"))
        self.p[self._r(slot) + R_MOVES:self._r(slot) + R_MOVES + 3] = bytes(lv)

    def order(self):
        return [struct.unpack_from('<HH', self.p, self.order_off + 4 * i) for i in range(SLOTS)]

    def is_simple(self):
        L = self.yokai_list(); n = len(L)
        return ([(y['slot'], y['idx'], y['serial']) for y in L] == [(i, i, i + 1) for i in range(n)]
                and sorted(self.order()[:n]) == [(i, i + 1) for i in range(n)]
                and not any(x != (0, 0) for x in self.order()[n:]))

    def medal_no(self, species): return self.data['yokai'].get('0x%08x' % species, {}).get('m') or 0

    def in_medallium(self, species):
        m = self.medal_no(species)
        return bool(m) and all(self.p[self.sec[1] + a + m // 8] >> (m % 8) & 1 for a in MEDAL)

    def register_medallium(self, species):
        m = self.medal_no(species)
        if 0 < m < 1024:
            for a in MEDAL:
                self.p[self.sec[1] + a + m // 8] |= 1 << (m % 8)

    def unregister_medallium(self, species):
        """Retire un Yo-kai du Médallium, seulement s'il n'en reste aucun dans la boîte."""
        if any(y['species'] == species for y in self.yokai_list()):
            return False
        m = self.medal_no(species)
        if not 0 < m < 1024:
            return False
        for a in MEDAL:
            self.p[self.sec[1] + a + m // 8] &= ~(1 << (m % 8)) & 0xFF
        return True

    # -- stats : au niveau 99, un point = +1 (vérifié en jeu, test 5). Même budget que Yo-kai Watch 2.
    @staticmethod
    def bonus_cost(v): return 0.5 * v[0] + sum(v[1:])

    def set_bonus(self, slot, v):
        if len(v) != 5 or not all(0 <= x <= 80 for x in v) or self.bonus_cost(v) > 40:
            raise ValueError(T('Total des stats trop élevé : %.1f / 40 (les PV comptent pour moitié)') % self.bonus_cost(v))
        self.p[self._r(slot) + R_BONUS:self._r(slot) + R_BONUS + 5] = bytes(v)

    # -- personnalité : quartet haut = 1er mot, quartet bas = 2e mot (à partir de 1)
    def traits(self):
        P = self.data['pers']
        P = P.get(self.lang) or P['en']
        return P['pre'], P['suf']

    def allowed_second(self, slot):
        """Deuxièmes mots acceptés par le jeu pour l'espèce ; tout autre mot est remplacé au chargement."""
        sp = struct.unpack_from('<I', self.p, self._r(slot) + 4)[0]
        return self.data['yokai'].get('0x%08x' % sp, {}).get('g') or []

    def set_personality(self, slot, a, b):
        pre, suf = self.traits()
        if not (0 <= a < len(pre) and 1 <= b <= len(suf)):
            raise ValueError(T('Personnalité inconnue'))
        ok = self.allowed_second(slot)
        if ok and b not in ok:
            raise ValueError(T('Ce Yo-kai accepte seulement : ') + ', '.join(suf[i - 1] for i in ok))
        self.p[self._r(slot) + R_PERS] = a << 4 | b

    def species_list(self):
        return sorted(((int(k, 16), self.yokai[int(k, 16)]) for k, v in self.data['yokai'].items() if v['ok'] == 1 and v['m']),
                      key=lambda x: x[1].lower())

    def add_yokai(self, species, level=1):
        if not self.is_simple():
            raise ValueError(T("Boîte numérotée d'une façon non gérée : envoie-moi cette sauvegarde."))
        L = self.yokai_list(); n = len(L)
        if not L or n >= SLOTS:
            raise ValueError(T('Boîte vide ou pleine'))
        r = bytearray(self.p[self._r(0):self._r(0) + REC])        # modèle : premier Yo-kai de la boîte
        struct.pack_into('<HHI', r, 0, n, n + 1, species)
        struct.pack_into('<HHH', r, R_COUNT, 30, 30, 5)
        r[R_PERS] = self.data['yokai']['0x%08x' % species].get('p', r[R_PERS])       # personnalité propre à l'espèce
        r[R_BONUS:R_BONUS + 5] = bytes((16, 8, 8, 8, 8))
        r[R_MOVES:R_MOVES + 3] = bytes((1, 1, 1))
        self.p[self._r(n):self._r(n) + REC] = r
        self.set_level(n, level)
        struct.pack_into('<HH', self.p, self.order_off + 4 * n, n, n + 1)
        self.register_medallium(species)
        return n

    def item_name(self, key): return self.items.get(key, {}).get('n', '?')

    def delete_yokai(self, slot):
        """Supprime un Yo-kai ; les suivants remontent d'un cran. Le Médallium n'est pas touché."""
        if not self.is_simple():
            raise ValueError(T("Boîte numérotée d'une façon non gérée : envoie-moi cette sauvegarde."))
        n = len(self.yokai_list())
        if n <= 1:
            raise ValueError(T('Impossible de supprimer le dernier Yo-kai'))
        order = [i - (i > slot) for i, _ in self.order()[:n] if i != slot]
        recs = [bytearray(self.p[self._r(i):self._r(i) + REC]) for i in range(n) if i != slot]
        for i, r in enumerate(recs):
            struct.pack_into('<HH', r, 0, i, i + 1)
        self.p[self._r(0):self._r(n)] = b''.join(recs) + bytes(REC)
        for i in range(n):
            struct.pack_into('<HH', self.p, self.order_off + 4 * i, *((order[i], order[i] + 1) if i < n - 1 else (0, 0)))

    # -- écriture
    def to_bytes(self):
        body = _wrap(fix_order(bytes(self.p)), random.getrandbits(32))
        nonce = os.urandom(12)
        c = AESCCM(self.key, tag_length=16).encrypt(nonce, body, None)
        return nonce + bytes(4) + c[-16:] + c[:-16]

    def save(self, path=None, backup=True):
        path = path or self.path
        out = self.to_bytes()
        if self._decode(out) != fix_order(bytes(self.p)):
            raise SaveError(T('Vérification après écriture échouée, rien n’a été enregistré'))
        if backup and os.path.exists(path):
            stamp = time.strftime('%Y%m%d_%H%M%S')      # les deux fichiers vont ensemble : copie de secours des deux
            for src in (path, self.head_path):
                with open(src, 'rb') as f, open('%s.bak_%s' % (src, stamp), 'wb') as g:
                    g.write(f.read())
        with open(path, 'wb') as f:
            f.write(out)
        return path
