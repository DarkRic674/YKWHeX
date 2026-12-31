#!/usr/bin/env python3
"""Sauvegardes de Yo-kai Watch 1 (game1.yw) : lecture et modification.

Format (découvert par comparaison de sauvegardes JAP / USA / EUR) :
  - pas d'AES : le fichier est directement  corps (couche XOR) + CRC32 + graine ;
  - 11 sections identiques dans les trois régions ;
  - section 7 : boîte de Yo-kai, enregistrements de 0x5C octets à partir de +0xC ;
  - section 8 : +0x22 nombre de Yo-kai (16 bits), +0x24 argent (32 bits) ;
  - section 3 : consommables = enregistrements de 12 octets (n, n+1, clé, quantité).
"""
import json
import os
import re
import shutil
import struct
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ywi18n import T, TList
from ywkey import KeyItems
from yw2save import SaveError, _parse_sections, _unwrap, _wrap     # même conteneur XOR+CRC que le jeu 2

YOKAI_SIZE = 0x5C
YOKAI_SLOTS = 240
EQUIP_HDR = re.compile(rb'\xfe\xff.\x00\x05\x40\x06\x00', re.S)   # sous-bloc de type 5 : 1600 octets = 100 équipements de 16 octets
EQUIP_CAP = 100
CONS_HDR = re.compile(rb'\xfe\xff.\x00\x04\x00\x0c\x00', re.S)   # l'octet variable change selon la sauvegarde      # sous-bloc de type 4, 3072 octets = 256 emplacements
CONS_CAP = 256
ROOT = os.path.dirname(os.path.abspath(__file__))

# champs d'un enregistrement de Yo-kai (mots de 32 bits)
W_SPECIES, W_ATK, W_TECH, W_SOUL, W_XP, W_HP = 0, 10, 11, 12, 13, 14
W_LEVEL = 20      # octet 0 = niveau (1-99), octet 1 = personnalité, octet 3 bit 0x08 = marqueur « nouveau »
# Bonus de stats (vérifiés en jeu, tests F0/F1/F2), ordre PV, FOR, ESP, DÉF, VIT, un octet chacun :
O_EXTRA = 0x3C    # 5 octets : points de bonus sans plafond visible (+5 de stat par point au niveau 99, environ +10 pour les PV)
O_IV = 0x41       # 5 octets : valeurs de naissance, total 10 chez tous les Yo-kai du jeu ; l'effet plafonne à 10 par stat
O_PVPLUS = 0x46   # 1 octet : bonus de PV supplémentaire, toujours 0 dans une vraie sauvegarde
STATS = TList(('PV', 'FOR', 'ESP', 'DÉF', 'VIT'))
MEDAL_ARRAYS = (0x408, 0x428, 0x448)   # section 1 : trois tableaux de 256 bits (vu / attrapé / vu), indice = champ 49 de chara_param


def load_data():
    with open(os.path.join(ROOT, 'yw1_data.json'), encoding='utf-8') as f:
        return json.load(f)


def load_lang(code):
    path = os.path.join(ROOT, 'lang_yw1', code + '.json')
    if not os.path.exists(path):
        return {'items': {}, 'yokai': {}}
    with open(path, encoding='utf-8') as f:
        return json.load(f)


def available_langs():
    d = os.path.join(ROOT, 'lang_yw1')
    return sorted(fn[:-5] for fn in os.listdir(d) if fn.endswith('.json')) if os.path.isdir(d) else []


class Save1(KeyItems):
    def __init__(self, path, lang='fr'):
        self.path = path
        with open(path, 'rb') as f:
            raw = f.read()
        try:
            self.p = bytearray(_unwrap(raw))
        except Exception as e:
            raise SaveError(T("Fichier illisible (pas un game1.yw de Yo-kai Watch 1 ?) : %s") % e)
        r = _parse_sections(bytes(self.p))
        if not r:
            raise SaveError(T("Structure non reconnue"))
        self.sec = {t: o for t, o, z in r[2]}
        self.size = {t: z for t, o, z in r[2]}
        for t in (3, 7, 8):
            if t not in self.sec:
                raise SaveError(T("Section 0x%02x introuvable : est-ce bien le jeu 1 ?") % t)
        o8 = self.sec[8]
        self.count_off = o8 + 0x22
        self.money_off = o8 + 0x24
        m = CONS_HDR.search(bytes(self.p), self.sec[3], self.sec[3] + self.size[3])
        if not m:
            raise SaveError(T("Liste des objets introuvable"))
        self.cons_off = m.end()
        m = EQUIP_HDR.search(bytes(self.p), self.cons_off, self.sec[3] + self.size[3])
        if not m:
            raise SaveError(T("Liste des équipements introuvable"))
        self.equip_off = m.end()
        self.yokai_off = self.sec[7] + 0xC
        self.data = load_data()
        self.set_lang(lang)

    # -- noms
    def set_lang(self, code):
        L = load_lang(code)
        self.lang = code
        d = self.data
        self.items = {int(k, 16): {'n': L['items'].get(v['t'], '?'), 'c': v['c']} for k, v in d['items'].items()}
        self.yokai = {int(k, 16): L['yokai'].get(v['t'], '?') for k, v in d['yokai'].items()}

    def item_name(self, key):
        return self.items.get(key, {}).get('n', '#%08x' % key)

    def yokai_name(self, key):
        return self.yokai.get(key, '#%08x' % key)

    # -- argent / nombre de Yo-kai
    def get_money(self):
        return struct.unpack_from('<I', self.p, self.money_off)[0]

    def set_money(self, v):
        if not 0 <= v <= 9999999:
            raise ValueError(T("Argent hors limites (0 - 9 999 999)"))
        struct.pack_into('<I', self.p, self.money_off, v)

    def yokai_count(self):
        return struct.unpack_from('<H', self.p, self.count_off)[0]

    # -- objets (consommables, nourriture, insectes...)
    def consumables(self):
        out = []
        for k in range(CONS_CAP):
            n, m, key, cnt = struct.unpack_from('<HHII', self.p, self.cons_off + k * 12)
            if key == 0:
                break
            out.append({'slot': k, 'n': n, 'key': key, 'count': cnt})
        return out

    def set_cons_count(self, slot, count):
        if not 0 <= count <= 99:
            raise ValueError(T("Quantité hors limites (0-99)"))
        struct.pack_into('<I', self.p, self.cons_off + slot * 12 + 8, count)

    def add_cons(self, key, count):
        lst = self.consumables()
        if any(e['key'] == key for e in lst):
            raise ValueError(T("Cet objet est déjà dans l'inventaire : modifie sa quantité."))
        if len(lst) >= CONS_CAP:
            raise ValueError(T("Inventaire plein"))
        n = max([e['n'] for e in lst], default=-1) + 1
        struct.pack_into('<HHII', self.p, self.cons_off + len(lst) * 12, n, n + 1, key, count)

    # -- objets et équipements : suppression d'une ligne, les suivantes remontent
    def _drop_row(self, off, size, count, slot):
        if not 0 <= slot < count:
            raise ValueError(T('Emplacement invalide'))
        self.p[off + slot * size:off + count * size] = self.p[off + (slot + 1) * size:off + count * size] + bytes(size)

    def remove_cons(self, slot):
        self._drop_row(self.cons_off, 12, len(self.consumables()), slot)

    def equipment(self):
        out = []
        for k in range(EQUIP_CAP):
            idx, _, key, cnt = struct.unpack_from('<HHII', self.p, self.equip_off + k * 16)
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
        struct.pack_into('<HHII4x', self.p, self.equip_off + len(lst) * 16, 0x1000 + n, n + 1, key, 1)

    def remove_equip(self, slot):
        self._drop_row(self.equip_off, 16, len(self.equipment()), slot)

    # -- Yo-kai
    def _yo(self, slot):
        return self.yokai_off + slot * YOKAI_SIZE

    def word(self, slot, w):
        return struct.unpack_from('<I', self.p, self._yo(slot) + 4 * w)[0]

    def set_word(self, slot, w, v):
        struct.pack_into('<I', self.p, self._yo(slot) + 4 * w, v & 0xFFFFFFFF)

    def yokai_list(self):
        out = []
        for s in range(YOKAI_SLOTS):
            sp = self.word(s, W_SPECIES)
            if not sp:
                continue
            a, t, so = (self.word(s, w) for w in (W_ATK, W_TECH, W_SOUL))
            hp = self.word(s, W_HP)
            out.append({'slot': s, 'species': sp, 'name': self.yokai_name(sp),
                        'atk': ((a >> 16) & 0xFF, a & 0xFFFF), 'tech': ((t >> 16) & 0xFF, t & 0xFFFF),
                        'soul': ((so >> 16) & 0xFF, so & 0xFFFF),
                        'level': self.word(s, W_LEVEL) & 0xFF, 'pers': (self.word(s, W_LEVEL) >> 8) & 0xFF,
                        'new': bool(self.word(s, W_LEVEL) >> 24 & 0x08),
                        'xp': self.word(s, W_XP), 'hp': hp & 0xFFFF, 'hp_pct': hp >> 16})
        return out

    def set_levels(self, slot, atk=None, tech=None, soul=None):
        """Niveaux (1-9) des trois attaques ; le compteur est remis à 0."""
        for w, lv in ((W_ATK, atk), (W_TECH, tech), (W_SOUL, soul)):
            if lv is None:
                continue
            if not 1 <= lv <= 9:
                raise ValueError(T("Niveau d'attaque hors limites (1-9)"))
            self.set_word(slot, w, ((0x0800 | lv) << 16) | 0)

    def personality(self, slot, lang=None):
        """Texte de personnalité (2e mot, d'après l'octet 1 du mot 20)."""
        idx = (self.word(slot, W_LEVEL) >> 8) & 0xFF
        P = self.data.get('pers', {}).get(lang or self.lang) or self.data.get('pers', {}).get('en') or {}
        suf = P.get('suf', [])
        return suf[idx - 1] if 1 <= idx <= len(suf) else '#%d' % idx

    # 1er mot (vérifié en jeu, test J) : chaque espèce a une valeur de flânerie ; l'octet 2 du mot 20 la réduit.
    # mot = (valeur - réduction) // 3, borné de 0 (Sérieux) à 4 (Méchant). La save ne peut donc que la baisser.
    def _loaf(self, slot):
        base = self.data['yokai'].get('0x%08x' % self.word(slot, W_SPECIES), {}).get('l', 0)
        return base, (self.word(slot, W_LEVEL) >> 16) & 0xFF

    def first_words(self, slot):
        """(mots possibles pour ce Yo-kai, indice du mot actuel)"""
        P = self.data.get('pers', {})
        pre = (P.get(self.lang) or P.get('en') or {}).get('pre', [])
        base, red = self._loaf(slot)
        return pre[:min(base // 3, 4) + 1], min(max(base - red, 0) // 3, 4)

    def set_first_word(self, slot, idx):
        base, _ = self._loaf(slot)
        if not 0 <= idx <= min(base // 3, 4):
            raise ValueError(T("Ce Yo-kai ne peut pas avoir ce mot : le jeu permet seulement de le rendre plus sérieux."))
        red = 0 if idx == min(base // 3, 4) else base - (3 * idx + 2)
        w = self.word(slot, W_LEVEL)
        self.set_word(slot, W_LEVEL, (w & ~0xFF0000) | red << 16)

    def full_personality(self, slot):
        pre, i = self.first_words(slot)
        return '%s %s' % (pre[i] if i < len(pre) else '?', self.personality(slot))

    def personalities(self, lang=None):
        P = self.data.get('pers', {})
        return list((P.get(lang or self.lang) or P.get('en') or {}).get('suf', []))

    def set_personality(self, slot, idx):
        """2e mot de la personnalité (1 = premier de la liste). Au-delà de la liste, le jeu n'affiche rien."""
        if not 1 <= idx <= len(self.personalities()):
            raise ValueError(T('Personnalité inconnue'))
        w = self.word(slot, W_LEVEL)
        self.set_word(slot, W_LEVEL, (w & ~0xFF00) | idx << 8)

    def species_list(self, playable=True):
        """[(clé, nom)] triés par nom ; playable = seulement les 223 Yo-kai que l'on peut obtenir (ni boss, ni versions ennemies)."""
        out = [(int(k, 16), self.yokai.get(int(k, 16), '?')) for k, v in self.data['yokai'].items()
               if v.get('ok') or not playable]
        return sorted(out, key=lambda x: x[1].lower())

    def find_species(self, text):
        """Clé d'espèce à partir d'un nom (partiel) ou d'une clé 0x..."""
        t = text.strip()
        if t.lower().startswith('0x'):
            return int(t, 16)
        low = t.lower()
        for playable in (True, False):
            lst = self.species_list(playable)
            exact = [k for k, n in lst if n.lower() == low]
            if exact:
                return exact[0]
            part = [k for k, n in lst if low in n.lower()]
            if len(part) == 1:
                return part[0]
            if len(part) > 1:
                raise ValueError('Plusieurs Yo-kai correspondent à « %s » : %s' % (t, ', '.join(sorted({self.yokai_name(k) for k in part}))))
        raise ValueError('Yo-kai inconnu : « %s »' % t)

    def add_yokai(self, species, level=1, medallium=True):
        """Ajoute un Yo-kai à la fin de la boîte (compteur, table des liens, chaînage des fiches).
        Avec medallium=True, il est aussi inscrit au Médaillium."""
        d = self.data['yokai'].get('0x%08x' % species)
        if d is None:
            raise ValueError(T('Espèce inconnue (0x%08x)') % species)
        k = self.yokai_count()
        if k >= YOKAI_SLOTS:
            raise ValueError(T('Boîte pleine (%d)') % k)
        self._check_simple()
        import random
        o = self._yo(k)
        self.p[o:o + YOKAI_SIZE] = bytes(YOKAI_SIZE)
        W = lambda w, v: self.set_word(k, w, v)
        W(W_SPECIES, species)
        W(W_ATK, 0x0801001e); W(W_TECH, 0x0801001e); W(W_SOUL, 0x08010005)
        W(W_XP, 0)
        W(W_HP, (100 << 16) | 31)      # PV de départ observés : 31 pour tous
        iv = [0] * 5
        for _ in range(10):                     # 10 points répartis, comme les Yo-kai du jeu
            iv[random.choice([i for i in range(5) if iv[i] < 5])] += 1
        self.set_iv(k, iv)
        W(19, ((k + 1) << 16) | 0x0304)
        W(W_LEVEL, (0x08 << 24) | ((d.get('p', 1) & 0xFF) << 8) | max(1, min(99, level)))
        for s in range(k):                      # rang d'arrivée : tous les anciens Yo-kai reculent d'un cran
            self.set_word(s, 21, self.word(s, 21) + 0x00010001)
        if k >= 1:
            self.set_word(k - 1, 22, k | ((k + 1) << 16))
        if k >= 2:                              # table des liens de la section 8
            struct.pack_into('<I', self.p, self.sec[8] + 0x34 + 4 * k, k | ((k + 1) << 16))
        struct.pack_into('<H', self.p, self.count_off, k + 1)
        if medallium:
            self.register_medallium(species)
        return k

    # -- structure de la boîte
    def is_simple(self):
        """Vrai si les fiches sont numérotées dans l'ordre, seul cas observé et géré pour l'ajout et la suppression."""
        n = self.yokai_count()
        if [s for s in range(YOKAI_SLOTS) if self.word(s, W_SPECIES)] != list(range(n)):
            return False
        for s in range(n):
            if self.word(s, 19) >> 16 != s + 1:
                return False
            if self.word(s, 22) != ((s + 1) | ((s + 2) << 16) if s < n - 1 else 0):
                return False
        return sorted(self._order(n)) == list(range(n))

    def _order(self, n):
        return [struct.unpack_from('<H', self.p, self.sec[8] + 0x34 + 4 * i)[0] for i in range(n)]

    def _check_simple(self):
        if not self.is_simple():
            raise ValueError(T("La boîte de cette sauvegarde est numérotée d'une façon que je ne gère pas encore : "
                             "ajout et suppression impossibles. Envoie-moi cette sauvegarde."))

    def delete_yokai(self, slot):
        """Supprime un Yo-kai ; les suivants remontent d'un cran. Le Médaillium n'est pas touché."""
        self._check_simple()
        n = self.yokai_count()
        if not 0 <= slot < n:
            raise ValueError(T('Emplacement invalide'))
        if n <= 1:
            raise ValueError(T('Impossible de supprimer le dernier Yo-kai'))
        order = [i - (i > slot) for i in self._order(n) if i != slot]
        rank = self.word(slot, 21) & 0xFFFF
        recs = [bytes(self.p[self._yo(i):self._yo(i) + YOKAI_SIZE]) for i in range(n) if i != slot]
        self.p[self._yo(0):self._yo(n)] = b''.join(recs) + bytes(YOKAI_SIZE)
        for i in range(n - 1):
            self.set_word(i, 19, ((i + 1) << 16) | (self.word(i, 19) & 0xFFFF))
            self.set_word(i, 22, ((i + 1) | ((i + 2) << 16)) if i < n - 2 else 0)
            if self.word(i, 21) & 0xFFFF > rank:
                self.set_word(i, 21, self.word(i, 21) - 0x00010001)
        for i in range(n):
            struct.pack_into('<I', self.p, self.sec[8] + 0x34 + 4 * i, order[i] | ((order[i] + 1) << 16) if i < n - 1 else 0)
        struct.pack_into('<H', self.p, self.count_off, n - 1)

    # -- Médaillium
    def _medal(self, species):
        return self.data['yokai'].get('0x%08x' % species, {}).get('m') or 0

    def in_medallium(self, species):
        m = self._medal(species)
        return bool(m and self.p[self.sec[1] + MEDAL_ARRAYS[1] + m // 8] >> (m % 8) & 1)

    def register_medallium(self, species):
        m = self._medal(species)
        if not 0 < m < 256:
            return False
        for a in MEDAL_ARRAYS:
            self.p[self.sec[1] + a + m // 8] |= 1 << (m % 8)
        return True

    def unregister_medallium(self, species):
        """Retire un Yo-kai du Médaillium, seulement s'il n'en reste aucun dans la boîte."""
        if any(y['species'] == species for y in self.yokai_list()):
            return False
        m = self._medal(species)
        if not 0 < m < 256:
            return False
        for a in MEDAL_ARRAYS:
            self.p[self.sec[1] + a + m // 8] &= ~(1 << (m % 8)) & 0xFF
        return True

    # -- bonus de stats
    def _get5(self, slot, off):
        o = self._yo(slot) + off
        return list(self.p[o:o + 5])

    def _set5(self, slot, off, vals, hi):
        vals = [int(v) for v in vals]
        if len(vals) != 5 or not all(0 <= v <= hi for v in vals):
            raise ValueError(T('Il faut 5 valeurs entre 0 et %d (PV, FOR, ESP, DÉF, VIT)') % hi)
        o = self._yo(slot) + off
        self.p[o:o + 5] = bytes(vals)

    def get_iv(self, slot): return self._get5(slot, O_IV)
    def set_iv(self, slot, vals): self._set5(slot, O_IV, vals, 10)
    def get_extra(self, slot): return self._get5(slot, O_EXTRA)
    def set_extra(self, slot, vals): self._set5(slot, O_EXTRA, vals, 100)

    def set_level(self, slot, level, reset_xp=True):
        """Niveau du Yo-kai (1-99). Les stats sont recalculées par le jeu ; l'XP de niveau est remise à 0."""
        if not 1 <= level <= 99:
            raise ValueError(T('Niveau hors limites (1-99)'))
        w = self.word(slot, W_LEVEL)
        self.set_word(slot, W_LEVEL, (w & ~0xFF) | level)
        if reset_xp:
            self.set_word(slot, W_XP, 0)

    def set_xp(self, slot, xp):
        if not 0 <= xp <= 9999999:
            raise ValueError(T('XP hors limites'))
        self.set_word(slot, W_XP, xp)

    def set_hp(self, slot, hp):
        """PV actuels (16 bits) avec 100 % dans la partie haute."""
        self.set_word(slot, W_HP, (100 << 16) | min(max(int(hp), 1), 999))

    # -- écriture
    def to_bytes(self):
        seed = struct.unpack('<I', os.urandom(4))[0] or 1
        return _wrap(bytes(self.p), seed)

    def save(self, path=None, backup=True):
        path = path or self.path
        if backup and os.path.exists(path):
            shutil.copy2(path, path + '.bak_' + time.strftime('%Y%m%d_%H%M%S'))
        data = self.to_bytes()
        _unwrap(data)     # relecture de contrôle
        with open(path, 'wb') as f:
            f.write(data)
        return path
