#!/usr/bin/env python3
"""Éditeur de sauvegarde Yo-kai Watch 2 : Psychic Specters (3DS, version européenne) - version de test.

Prérequis : Python 3.9+ avec tkinter (inclus sur Windows) et `pip install cryptography`.
Fichiers à garder dans le même dossier : ykwhex.py, yw2save.py, yw2_data.json.

TOUJOURS travailler sur une copie : une sauvegarde de secours est créée avant chaque
écriture, mais mieux vaut ne jamais toucher à l'original.
"""
import re
import json
import os
import struct
import subprocess
import sys
import time

from ywi18n import T, TDict, TList, UI_LANGS, set_ui, system_lang, ui
from ywkey import WARN_ADD, WARN_DEL, KeyItems, options as key_options
from yw2save import SaveError, _parse_sections, decode_game, decode_head, encode_game, encode_head, fix_section_order

if getattr(sys, 'frozen', False):           # version empaquetée (.exe) : données dans le paquet, réglages à côté du .exe
    ROOT = getattr(sys, '_MEIPASS', os.path.dirname(sys.executable))
    CONFIG_PATH = os.path.join(os.path.dirname(sys.executable), 'ykwhex_config.json')
else:
    ROOT = os.path.dirname(os.path.abspath(__file__))
    CONFIG_PATH = os.path.join(ROOT, 'ykwhex_config.json')

CONFIG_DIR = os.path.dirname(CONFIG_PATH)
LANG_DIR = os.path.join(CONFIG_DIR, 'lang')          # fichiers de langue créés par yw2_langs.py
if not os.path.isdir(LANG_DIR):
    LANG_DIR = os.path.join(ROOT, 'lang')             # langues incluses dans le .exe
ACTIVE_LANG = {'code': 'fr', 'items': {}, 'yokai': {}}

YOKAI_SLOTS = 406
YOKAI_SIZE = 0x5C
YOKAI_SIG = bytes.fromhex('fffe6d08feff460807e89100')
CONS_HDR = bytes.fromhex('03482400feff000004281400')
CONS_CAP = 430
EQUIP_HDR = bytes.fromhex('feff000005a00500')
EQUIP_CAP = 89
YK_MAGIC = b'YW2YOKAI1'
ITEM_CATS = TDict({'food': 'Nourriture', 'item': 'Objets', 'bug': 'Insectes / poissons', 'equip': 'Équipements',
             'soul': 'Âmes', 'key': 'Objets importants'})
LINKS_HDR = re.compile(rb'\xfe\xff.\x08\x0a\x58\x06\x00', re.S)   # l'octet variable change selon la région (EUR/USA 0x47, JAP 0x4e)
LINKS_CAP = 406
HEAD_TEAM_OFF = 0x53B8      # 6 identifiants de base (32 bits) dans head.yw
HEAD_SLOTS = 6
ACTIVE_WINDOW = (0x70, 0xA0)  # section 0x14 : compagnons actifs (identifiants de base)
MEDAL_BASE = {1628: 0x410, 1596: 0x408}   # Médaillium : taille de la section 0x01 (Spectres psychiques / Esprits farceurs) -> début
MEDAL_STEPS = (0, 0x40, 0x80)             # trois tableaux de 64 octets (512 bits)


def load_medal():
    """indice de bit (champ 49 de chara_param) de chaque Yo-kai dans les tableaux du Médaillium"""
    with open(os.path.join(ROOT, 'yw2_data.json'), encoding='utf-8') as f:
        d = json.load(f)
    return {int(k, 16): v for k, v in d.get('medal', {}).items()}


def available_languages():
    """[(code, libellé)] : le français est intégré, les autres viennent du dossier lang/."""
    out = [('fr', 'Français')]
    if os.path.isdir(LANG_DIR):
        for fn in sorted(os.listdir(LANG_DIR)):
            if fn.endswith('.json') and fn[:-5] != 'fr':
                try:
                    with open(os.path.join(LANG_DIR, fn), encoding='utf-8') as f:
                        d = json.load(f)
                    out.append((d.get('code', fn[:-5]), d.get('label', fn[:-5])))
                except Exception:
                    pass
    return out


def names_for(ui_code):
    """Langue des noms la plus proche de la langue de l'application."""
    codes = [c for c, _ in available_languages()]
    return next((c for c in (ui_code, 'engb', 'en') if c in codes), 'fr')


def set_traits(code):
    """Mots de personnalité officiels dans la langue des noms (mêmes mots que dans Yo-kai Watch 3)."""
    with open(os.path.join(ROOT, 'yw3_data.json'), encoding='utf-8') as f:
        P = json.load(f)['pers']
    w = P[{'frca': 'fr', 'esus': 'es'}.get(code, code if code in P else 'en')]
    Save.TRAITS1 = {i: w['pre'][i] for i in range(1, 6)}
    Save.TRAITS1[0] = '%s (0)' % w['pre'][2]
    Save.TRAITS2 = {i + 1: (x.lower() if code != 'de' else x) for i, x in enumerate(w['suf'])}


def set_language(code):
    """Active une langue pour les noms d'objets et de Yo-kai. Renvoie le code réellement actif."""
    ACTIVE_LANG.update(code='fr', items={}, yokai={})
    set_traits(code or 'fr')
    if not code or code == 'fr':
        return 'fr'
    try:
        with open(os.path.join(LANG_DIR, code + '.json'), encoding='utf-8') as f:
            d = json.load(f)
    except Exception:
        return 'fr'
    ACTIVE_LANG.update(code=code, items=d.get('items', {}), yokai=d.get('yokai', {}))
    return code


def _localized(d):
    li, ly = ACTIVE_LANG['items'], ACTIVE_LANG['yokai']
    ik, yk_ = d.get('ikeys', {}), d.get('ykeys', {})
    items = {int(k, 16): {'n': li.get(ik.get(k), v['n']), 'c': v['c']} for k, v in d['items'].items()}
    yokai = {int(k, 16): ly.get(yk_.get(k), n) for k, n in d['yokai'].items()}
    return items, yokai


def load_base():
    """(espèce -> identifiant de base, identifiant de base -> nom dans la langue active)"""
    with open(os.path.join(ROOT, 'yw2_data.json'), encoding='utf-8') as f:
        d = json.load(f)
    sp2base = {int(k, 16): int(v, 16) for k, v in d.get('base', {}).items()}
    yokai = _localized(d)[1]
    names = {}
    for k, v in d.get('base', {}).items():
        names.setdefault(int(v, 16), yokai.get(int(k, 16), '?'))
    return sp2base, names


def load_db():
    with open(os.path.join(ROOT, 'yw2_data.json'), encoding='utf-8') as f:
        d = json.load(f)
    return _localized(d)


# ---------------------------------------------------------------- logique sauvegarde
class Save(KeyItems):
    """Contenu déchiffré d'un game1.yw, avec accès aux champs connus."""

    def __init__(self, path):
        self.path = path
        with open(path, 'rb') as f:
            self.p = bytearray(decode_game(f.read()))
        self._locate()

    # -- repérage des sections (elles peuvent changer de place d'une sauvegarde à l'autre)
    def _locate(self):
        p = bytes(self.p)
        r = _parse_sections(p)
        if not r:
            raise SaveError(T("Structure de la sauvegarde non reconnue"))
        self.sec = {t: o for t, o, z in r[2]}
        self.medal_base = MEDAL_BASE.get({t: z for t, o, z in r[2]}.get(1))
        types = [t for t, _, _ in r[2]]
        self.is_ps = types != sorted(types)      # sections mélangées = Spectres psychiques
        for t in (1, 3, 7, 8):
            if t not in self.sec:
                raise SaveError(T("Section 0x%02x introuvable") % t)
        o8 = self.sec[8]
        self.count_off = o8 + 0x22          # nombre de Yo-kai (16 bits)
        self.money_off = o8 + 0x24          # argent en centimes (32 bits)
        m = LINKS_HDR.search(p, o8)
        if not m:
            raise SaveError(T("Table des liens de Yo-kai introuvable"))
        self.links_off = m.end()
        i = p.find(CONS_HDR, self.sec[3])
        if i < 0:
            raise SaveError(T("Liste des consommables introuvable"))
        self.cons_off = i + 12
        j = p.find(EQUIP_HDR)
        if j < 0:
            raise SaveError(T("Liste des équipements introuvable"))
        self.equip_off = j + 8
        self.yokai_off = self.sec[7] + 0xC
        if self.yokai_off + YOKAI_SLOTS * YOKAI_SIZE > len(p):
            raise SaveError(T("Boîte des Yo-kai hors limites"))

    # -- argent (en centimes d'euro)
    def get_money(self):
        return struct.unpack_from('<I', self.p, self.money_off)[0]

    def set_money(self, cents):
        if not 0 <= cents <= 99999999:
            raise ValueError(T("Argent hors limites"))
        struct.pack_into('<I', self.p, self.money_off, cents)

    # -- consommables : enregistrements de 12 octets (n, n+1, clé, quantité)
    def consumables(self):
        out = []
        for k in range(CONS_CAP):
            o = self.cons_off + k * 12
            n, m, key, cnt = struct.unpack_from('<HHII', self.p, o)
            if key == 0:
                break
            out.append({'slot': k, 'n': n, 'key': key, 'count': cnt})
        return out

    def set_cons_count(self, slot, count):
        if not 0 <= count <= 99:
            raise ValueError(T("Quantité hors limites (0-99)"))
        struct.pack_into('<I', self.p, self.cons_off + slot * 12 + 8, count)

    def remove_cons(self, slot):
        lst = self.consumables()
        for k in range(slot, len(lst) - 1):
            a = self.cons_off + (k + 1) * 12
            self.p[self.cons_off + k * 12:self.cons_off + k * 12 + 12] = self.p[a:a + 12]
        last = self.cons_off + (len(lst) - 1) * 12
        self.p[last:last + 12] = b'\x00' * 12

    def add_cons(self, key, count):
        lst = self.consumables()
        if any(e['key'] == key for e in lst):
            raise ValueError(T("Cet objet est déjà dans l'inventaire : modifie sa quantité."))
        if len(lst) >= CONS_CAP:
            raise ValueError(T("Inventaire plein"))
        n = max([e['n'] for e in lst], default=-1) + 1
        struct.pack_into('<HHII', self.p, self.cons_off + len(lst) * 12, n, n + 1, key, count)

    # -- équipements : enregistrements de 16 octets (0x1000+k, k+1, clé, quantité, 0)
    def equipment(self):
        out = []
        for k in range(EQUIP_CAP):
            o = self.equip_off + k * 16
            a, b, key, cnt, _ = struct.unpack_from('<HHIII', self.p, o)
            if key == 0:
                break
            out.append({'slot': k, 'idx': a, 'key': key, 'count': cnt})
        return out

    def add_equip(self, key):
        lst = self.equipment()
        if any(e['key'] == key for e in lst):
            raise ValueError(T("Cet équipement est déjà présent."))
        if len(lst) >= EQUIP_CAP:
            raise ValueError(T("Liste d'équipements pleine"))
        k = max([e['idx'] - 0x1000 for e in lst], default=-1) + 1
        struct.pack_into('<HHIII', self.p, self.equip_off + len(lst) * 16, 0x1000 + k, k + 1, key, 1, 0)

    def remove_equip(self, slot):
        lst = self.equipment()
        if not 0 <= slot < len(lst):
            raise ValueError(T("Emplacement invalide"))
        for k in range(slot, len(lst) - 1):
            a = self.equip_off + (k + 1) * 16
            self.p[self.equip_off + k * 16:self.equip_off + k * 16 + 16] = self.p[a:a + 16]
        last = self.equip_off + (len(lst) - 1) * 16
        self.p[last:last + 16] = b'\x00' * 16

    # -- Yo-kai : 406 emplacements de 0x5C octets, l'espèce est le 1er mot de l'enregistrement
    def yokai_raw(self, slot):
        o = self.yokai_off + slot * YOKAI_SIZE
        return bytes(self.p[o:o + YOKAI_SIZE])

    def yokai(self, slot):
        o = self.yokai_off + slot * YOKAI_SIZE
        sp = struct.unpack_from('<I', self.p, o)[0]
        return {'slot': slot, 'species': sp,
                'hp': struct.unpack_from('<H', self.p, o + 0x34)[0],
                'level': self.p[o + 0x4B]}

    def yokai_list(self):
        return [self.yokai(i) for i in range(YOKAI_SLOTS) if self.yokai(i)['species']]

    def set_yokai(self, slot, species=None, level=None, hp=None):
        o = self.yokai_off + slot * YOKAI_SIZE
        if species is not None:
            struct.pack_into('<I', self.p, o, species)
        if level is not None:
            if not 1 <= level <= 99:
                raise ValueError(T("Niveau hors limites (1-99)"))
            self.p[o + 0x4B] = level
        if hp is not None:
            if not 0 <= hp <= 9999:
                raise ValueError(T("PV hors limites"))
            struct.pack_into('<H', self.p, o + 0x34, hp)

    def export_yokai(self, slot, path):
        raw = self.yokai_raw(slot)
        if raw[:4] == b'\x00\x00\x00\x00':
            raise ValueError(T("Emplacement vide"))
        with open(path, 'wb') as f:
            f.write(YK_MAGIC + raw)

    # -- Médaillium : un bit par Yo-kai dans trois tableaux (comme le fait le jeu quand on devient ami)
    def medal_registered(self, species):
        idx = load_medal().get(species)
        if idx is None or self.medal_base is None:
            return None
        base = self.sec[1] + self.medal_base
        return all((self.p[base + a + idx // 8] >> (idx % 8)) & 1 for a in MEDAL_STEPS)

    def register_medallium(self, species):
        idx = load_medal().get(species)
        if idx is None or self.medal_base is None:
            return False
        base = self.sec[1] + self.medal_base
        for a in MEDAL_STEPS:
            self.p[base + a + idx // 8] |= 1 << (idx % 8)
        return True

    def unregister_medallium(self, species):
        """Retire un Yo-kai du Médaillium, seulement s'il n'en reste aucun dans la boîte."""
        if any(y['species'] == species for y in self.yokai_list()):
            return False
        idx = load_medal().get(species)
        if idx is None or self.medal_base is None:
            return False
        base = self.sec[1] + self.medal_base
        for a in MEDAL_STEPS:
            self.p[base + a + idx // 8] &= ~(1 << (idx % 8)) & 0xFF
        return True

    # -- ajout / suppression : le jeu relie les Yo-kai entre eux (ordre, lien « suivant », table de liens, compteurs)
    def _order_of(self, slot):
        return self.p[self.yokai_off + slot * YOKAI_SIZE + 0x4E]

    # --- numéros de série (octet 0x4E) et nœuds de liens (w22) ------------------------------------
    def serial_of(self, slot):
        return self.p[self.yokai_off + slot * YOKAI_SIZE + 0x4E]

    def next_serial(self):
        used = [self.serial_of(y['slot']) for y in self.yokai_list()]
        return max(used, default=0) + 1

    def _links(self, slot):
        w = struct.unpack_from('<I', self.p, self.yokai_off + slot * YOKAI_SIZE + 0x58)[0]
        return w & 0xFFFF, w >> 16

    def _pairs(self):
        return [struct.unpack_from('<HH', self.p, self.links_off + 4 * k) for k in range(LINKS_CAP)]

    def is_simple(self):
        """Vrai si la boîte suit le schéma des petites sauvegardes (numéros = positions, liens successifs)."""
        lst = self.yokai_list()
        n = len(lst)
        if [y['slot'] for y in lst] != list(range(n)):
            return False
        for i in range(n):
            a, b = self._links(i)
            if self.serial_of(i) != i + 1:
                return False
            if i < n - 1 and (a, b) != (i + 1, i + 2):
                return False
            if i == n - 1 and (a, b) != (0, 0):
                return False
        got = sorted(p for p in self._pairs() if p != (0, 0))
        return got == sorted([(0, 1)] + [(i, i + 1) for i in range(1, n)])

    def add_yokai(self, raw):
        """Ajoute un Yo-kai (enregistrement de 0x5C octets) à la fin de la boîte, comme le fait le jeu."""
        if len(raw) != YOKAI_SIZE or raw[:4] == b'\x00\x00\x00\x00':
            raise ValueError(T("Enregistrement de Yo-kai invalide"))
        lst = self.yokai_list()
        n = len(lst)
        if [y['slot'] for y in lst] != list(range(n)):
            raise ValueError(T("La boîte a des trous : ajout impossible"))
        if n >= YOKAI_SLOTS:
            raise ValueError(T("Boîte pleine"))
        serial = self.next_serial()
        if serial > 255:
            raise ValueError(T("Plus de numéro de série disponible"))
        count = struct.unpack_from('<H', self.p, self.count_off)[0]
        if self.is_simple():
            tail_node, new_node = n, n + 1
        else:                                               # sauvegarde avancée : numéros de nœuds non positionnels
            tail_node = max([self._links(i)[1] for i in range(n)], default=n)
            new_node = max(count, tail_node) + 1
        rec = bytearray(raw)
        keys = [struct.unpack_from('<I', self.p, self.yokai_off + i * YOKAI_SIZE + 0x38)[0] for i in range(n)]
        if keys:                                            # w14 : valeur commune à tous les Yo-kai de CETTE sauvegarde
            struct.pack_into('<I', rec, 0x38, max(set(keys), key=keys.count))
        rec[0x4E] = serial                                  # numéro de série UNIQUE
        rec[0x54:0x5C] = b'\x00' * 8                        # dernier de la chaîne : pas de lien « suivant »
        o = self.yokai_off + n * YOKAI_SIZE
        self.p[o:o + YOKAI_SIZE] = rec
        if n > 0:                                           # l'ancien dernier pointe vers le nouveau
            po = self.yokai_off + (n - 1) * YOKAI_SIZE + 0x58
            struct.pack_into('<I', self.p, po, tail_node | (new_node << 16))
        for k in range(LINKS_CAP):
            q = self.links_off + k * 4
            if struct.unpack_from('<HH', self.p, q) == (0, 0):
                struct.pack_into('<HH', self.p, q, tail_node, new_node)
                break
        else:
            raise ValueError(T("Table des liens pleine"))
        struct.pack_into('<H', self.p, self.count_off, new_node)
        self.register_medallium(struct.unpack_from('<I', rec, 0)[0])
        return n

    def in_active_list(self, species):
        """Vrai si ce Yo-kai figure dans la liste des compagnons actifs (section 0x14)."""
        base = load_base()[0].get(species)
        if base is None:
            return False
        o = self.sec[0x14]
        return any(struct.unpack_from('<I', self.p, o + x)[0] == base for x in range(ACTIVE_WINDOW[0], ACTIVE_WINDOW[1], 4))

    def delete_yokai(self, slot):
        """Supprime le Yo-kai de l'emplacement donné. Les suivants remontent d'un cran."""
        lst = self.yokai_list()
        n = len(lst)
        if [y['slot'] for y in lst] != list(range(n)):
            raise ValueError(T("La boîte a des trous : suppression impossible"))
        if not 0 <= slot < n:
            raise ValueError(T("Emplacement invalide"))
        if n <= 1:
            raise ValueError(T("Impossible de supprimer le dernier Yo-kai restant"))
        if self.in_active_list(lst[slot]['species']):
            raise ValueError(T("Ce Yo-kai est un compagnon actif de la partie : retire-le d'abord de l'équipe en jeu."))
        simple = self.is_simple()
        recs = [bytearray(self.yokai_raw(i)) for i in range(n)]
        del recs[slot]
        if simple:
            for i, r in enumerate(recs):                    # petites sauvegardes : tout est positionnel, on renumérote
                r[0x4E] = i + 1
                struct.pack_into('<I', r, 0x58, ((i + 1) | ((i + 2) << 16)) if i < len(recs) - 1 else 0)
        for i, r in enumerate(recs):                        # sauvegardes avancées : numéros et liens conservés tels quels
            o = self.yokai_off + i * YOKAI_SIZE
            self.p[o:o + YOKAI_SIZE] = r
        o = self.yokai_off + (n - 1) * YOKAI_SIZE
        self.p[o:o + YOKAI_SIZE] = b'\x00' * YOKAI_SIZE
        if simple:
            for k in range(LINKS_CAP):
                q = self.links_off + k * 4
                if struct.unpack_from('<HH', self.p, q) == (n - 1, n):
                    self.p[q:q + 4] = b'\x00\x00\x00\x00'
                    break
            struct.pack_into('<H', self.p, self.count_off, n - 1)

    def remove_last_yokai(self):
        self.delete_yokai(len(self.yokai_list()) - 1)

    # personnalité = 1er octet de w20 : quartet haut = 1er mot (0 à 5), quartet bas = 2e mot (1 à 12, objets « Rend le Yo-kai … »)
    TRAITS2 = {1: 'grognon', 2: 'logique', 3: 'prudent', 4: 'gentil', 5: 'bizarre', 6: 'altruiste',
               7: 'dur', 8: 'futé', 9: 'calme', 10: 'tendre', 11: 'cruel', 12: 'dévoué'}
    TRAITS1 = {0: 'Détendu (valeur 0)', 1: 'Ferme', 2: 'Détendu', 3: 'Frivole', 4: 'Distrait', 5: 'Maladroit'}   # vérifié sur 6 Yo-kai (0 : seulement vu sur Jibanyan)

    def get_personality(self, slot):
        b = self.p[self.yokai_off + slot * YOKAI_SIZE + 0x50]
        return b >> 4, b & 15

    def set_personality(self, slot, trait1, trait2):
        if not 0 <= trait1 <= 5 or trait2 not in self.TRAITS2:
            raise ValueError(T("Personnalité invalide"))
        self.p[self.yokai_off + slot * YOKAI_SIZE + 0x50] = (trait1 << 4) | trait2

    def new_yokai_record(self, species, level=1):
        """Enregistrement d'un nouveau Yo-kai de cette espèce, bâti sur le Yo-kai de plus bas niveau de la sauvegarde."""
        lst = self.yokai_list()
        if not lst:
            raise ValueError(T("Aucun Yo-kai modèle dans la sauvegarde"))
        tpl = min(lst, key=lambda y: y['level'])
        r = bytearray(self.yokai_raw(tpl['slot']))
        struct.pack_into('<I', r, 0, species)
        struct.pack_into('<I', r, 12 * 4, 0)                       # expérience
        struct.pack_into('<I', r, 13 * 4, (250 << 16) | 30)        # marqueur « nouveau » + PV actuels (à soigner en jeu)
        r[0x3C:0x40] = bytes([16, 8, 8, 8])                        # bonus : budget de 40 points (0,5 x 16 + 8 + 8 + 8 + 8)
        struct.pack_into('<I', r, 16 * 4, 8)
        struct.pack_into('<I', r, 18 * 4, (level & 0xFF) << 24)
        r[0x54:0x5C] = b'\x00' * 8
        return bytes(r)

    def create_yokai(self, species, level=1):
        if not 1 <= level <= 99:
            raise ValueError(T("Niveau hors limites (1-99)"))
        return self.add_yokai(self.new_yokai_record(species, level))

    MOVES = TList(('Attaque', 'Technique', 'Âme suprême'))

    def get_moves(self, slot):
        """[(niveau, compteur)] pour l'attaque, la technique, l'âme suprême (w9, w10, w11)."""
        o = self.yokai_off + slot * YOKAI_SIZE
        out = []
        for k in (9, 10, 11):
            w = struct.unpack_from('<I', self.p, o + k * 4)[0]
            out.append(((w >> 16) & 0xFF, w & 0xFFFF))
        return out

    def set_moves(self, slot, moves):
        if len(moves) != 3:
            raise ValueError(T("3 couples (niveau, compteur) attendus"))
        o = self.yokai_off + slot * YOKAI_SIZE
        for k, (lv, cnt) in zip((9, 10, 11), moves):
            if not 1 <= lv <= 9 or not 0 <= cnt <= 65535:
                raise ValueError(T("Niveau 1 à 9 et compteur 0 à 65535 attendus"))
            struct.pack_into('<I', self.p, o + k * 4, ((0x0800 | lv) << 16) | cnt)

    VERSIONS = {0x08: 'EF', 0x10: 'FB'}   # icône à côté du niveau : EF = Esprits farceurs, FB = Fantômes bouffis (2e octet de w20)

    def get_version(self, slot):
        b = self.p[self.yokai_off + slot * YOKAI_SIZE + 0x51]
        return self.VERSIONS.get(b, '?')

    def set_version(self, slot, version):
        code = {v: k for k, v in self.VERSIONS.items()}.get(version)
        if code is None:
            raise ValueError(T("Version inconnue (EF ou FB)"))
        self.p[self.yokai_off + slot * YOKAI_SIZE + 0x51] = code

    BONUS_LABELS = TList(('PV', 'Force', 'Esprit', 'Défense', 'Vitesse'))   # ordre vérifié en jeu
    BONUS_BUDGET = 40                                                  # 0,5 x octet PV + les 4 autres = 40 (vérifié sur 65 Yo-kai)

    @staticmethod
    def bonus_cost(values):
        return 0.5 * values[0] + sum(values[1:])

    def get_bonus(self, slot):
        o = self.yokai_off + slot * YOKAI_SIZE
        return [self.p[o + 0x3C], self.p[o + 0x3D], self.p[o + 0x3E], self.p[o + 0x3F], self.p[o + 0x40]]

    def set_bonus(self, slot, values):
        if len(values) != 5 or any(not 0 <= v <= 255 for v in values):
            raise ValueError(T("5 valeurs entre 0 et 255 attendues"))
        if self.bonus_cost(values) > self.BONUS_BUDGET:
            raise ValueError(T("Total trop élevé (%.1f > %d) : le jeu recalculerait les valeurs.") % (self.bonus_cost(values), self.BONUS_BUDGET))
        o = self.yokai_off + slot * YOKAI_SIZE
        for i, v in enumerate(values):
            self.p[o + 0x3C + i] = v

    def set_yokai_words(self, slot, words):
        """Écrit les mots bruts (32 bits) d'un enregistrement, en conservant l'ordre et la chaîne de liens."""
        o = self.yokai_off + slot * YOKAI_SIZE
        keep_w19 = self.p[o + 0x4E]
        keep_w22 = bytes(self.p[o + 0x58:o + 0x5C])
        for j, w in enumerate(words):
            struct.pack_into('<I', self.p, o + j * 4, w & 0xFFFFFFFF)
        self.p[o + 0x4E] = keep_w19
        self.p[o + 0x58:o + 0x5C] = keep_w22

    def import_yokai(self, path):
        with open(path, 'rb') as f:
            d = f.read()
        if not d.startswith(YK_MAGIC) or len(d) != len(YK_MAGIC) + YOKAI_SIZE:
            raise ValueError(T("Fichier Yo-kai invalide"))
        return self.add_yokai(d[len(YK_MAGIC):])

    # -- écriture
    def save(self, out_path=None):
        out_path = out_path or self.path
        if os.path.exists(out_path):
            bak = '%s.bak_%s' % (out_path, time.strftime('%Y%m%d_%H%M%S'))
            with open(out_path, 'rb') as f, open(bak, 'wb') as g:
                g.write(f.read())
        # le jeu exige un ordre précis des sections, qui dépend de leur contenu : on le recalcule
        fixed = fix_section_order(bytes(self.p))
        with open(out_path, 'wb') as f:
            f.write(encode_game(fixed))
        self.p = bytearray(fixed)
        self._locate()
        return out_path


def is_yw3(path):
    """True : save de Yo-kai Watch 3. Texte : save du jeu 3 probable, mais illisible (explication). False : autre chose."""
    if os.path.getsize(path) != 113856:
        return False
    try:
        from yw3save import Save3
        Save3(path)
        return True
    except Exception as e:
        return T('Sauvegarde de Yo-kai Watch 3 : ') + str(e)


def is_yw1(path):
    """Vrai si le fichier est un game1.yw de Yo-kai Watch 1 (même conteneur, mais sans AES)."""
    try:
        from yw1save import Save1
        Save1(path)
        return True
    except Exception:
        return False


class HeadFile:
    """Résumé du journal (head.yw) : liste des 6 Yo-kai de l'équipe affichés à l'écran de choix de sauvegarde."""

    def __init__(self, path):
        self.path = path
        with open(path, 'rb') as f:
            self.p = bytearray(decode_head(f.read()))
        if len(self.p) < HEAD_TEAM_OFF + HEAD_SLOTS * 4 + 8:
            raise SaveError(T("head.yw invalide"))

    def team(self):
        return [struct.unpack_from('<I', self.p, HEAD_TEAM_OFF + 4 * i)[0] for i in range(HEAD_SLOTS)]

    def set_team(self, ids):
        ids = list(ids)[:HEAD_SLOTS] + [0] * (HEAD_SLOTS - len(ids))
        for i, v in enumerate(ids):
            struct.pack_into('<I', self.p, HEAD_TEAM_OFF + 4 * i, v)

    def sync_with_box(self, box_species):
        """Garde l'ordre actuel des Yo-kai encore présents, puis ajoute ceux de la boîte (6 au maximum)."""
        sp2base = load_base()[0]
        in_box = [sp2base[sp] for sp in box_species if sp in sp2base]
        keep = [b for b in self.team() if b and b in in_box]
        for b in in_box:
            if b not in keep:
                keep.append(b)
        self.set_team(keep)
        return keep[:HEAD_SLOTS]

    def save(self, out_path=None):
        out_path = out_path or self.path
        if os.path.exists(out_path):
            bak = '%s.bak_%s' % (out_path, time.strftime('%Y%m%d_%H%M%S'))
            with open(out_path, 'rb') as f, open(bak, 'wb') as g:
                g.write(f.read())
        with open(out_path, 'wb') as f:
            f.write(encode_head(bytes(self.p)))
        return out_path


# ---------------------------------------------------------------- configuration / émulateur
GAMES = TDict({'ps': 'Spectres psychiques', 'bs': 'Esprits farceurs', 'fs': 'Fantômes bouffis'})


def ps_only():
    """(espèces, objets) qui n'existent que dans Spectres psychiques."""
    with open(os.path.join(ROOT, 'yw2_data.json'), encoding='utf-8') as f:
        d = json.load(f).get('ps_only', {})
    return {int(k, 16) for k in d.get('yokai', [])}, {int(k, 16) for k in d.get('items', [])}


def obtenables():
    """Yo-kai qu'on peut réellement avoir (sans boss, versions ennemies ni doublons)."""
    with open(os.path.join(ROOT, 'yw2_data.json'), encoding='utf-8') as f:
        return {int(k, 16) for k in json.load(f)['obtenables']}


def guess_game(s):
    """ps, bs ou fs : l'icône de version des Yo-kai départage Esprits farceurs et Fantômes bouffis."""
    if s.is_ps:
        return 'ps'
    icons = [s.p[s.yokai_off + y['slot'] * YOKAI_SIZE + 0x51] for y in s.yokai_list()]
    ef, fb = icons.count(0x08), icons.count(0x10)
    return 'fs' if fb > ef else 'bs' if ef > fb else None


def load_config():
    old = os.path.join(CONFIG_DIR, 'yw2editor_config.json')        # réglages de l'ancien nom
    if os.path.isfile(old) and not os.path.isfile(CONFIG_PATH):
        try:
            os.replace(old, CONFIG_PATH)
        except OSError:
            pass
    try:
        with open(CONFIG_PATH, encoding='utf-8') as f:
            return json.load(f)
    except Exception:
        return {}


def save_config(cfg):
    with open(CONFIG_PATH, 'w', encoding='utf-8') as f:
        json.dump(cfg, f, ensure_ascii=False, indent=2)


def launch_emulator(emulator, rom):
    if not emulator or not os.path.isfile(emulator):
        raise ValueError(T("Chemin de l'émulateur invalide (Azahar / AzaharPlus)."))
    if not rom or not os.path.isfile(rom):
        raise ValueError(T("Chemin de la ROM invalide."))
    return subprocess.Popen([emulator, rom], cwd=os.path.dirname(emulator))


def euros(cents):
    return '%d,%02d' % (cents // 100, cents % 100)


def parse_euros(text):
    t = text.strip().replace('€', '').replace(' ', '').replace(',', '.')
    return int(round(float(t) * 100))


# ---------------------------------------------------------------- interface
def run_gui():
    import tkinter as tk
    from tkinter import filedialog, messagebox, ttk

    import ywtheme

    cfg = load_config()
    set_ui(cfg.get('ui') or system_lang())
    set_language(cfg.get('lang') or names_for(ui()))
    items_db, yokai_db = load_db()
    cfg = load_config()
    state = {'save': None}

    root = tk.Tk()
    root.title('YKWHex')
    root.geometry('1040x800')
    root.minsize(960, 620)
    ywtheme.window(root, 'YO-KAI WATCH EDITOR', T('Jeux 1, 2 et 3'))

    def item_name(key):
        e = items_db.get(key)
        return e['n'] if e else '? (0x%08x)' % key

    def yk_name(h):
        return yokai_db.get(h, '? (0x%08x)' % h)

    # ----- barre du haut : fichiers
    top = ttk.Frame(root, padding=10, style='Card.TFrame')
    top.pack(fill='x', padx=12, pady=(12, 0))
    vars_ = {k: tk.StringVar(value=cfg.get(k, '')) for k in ('save', 'rom', 'emu', 'head', 'lang', 'game', 'game3', 'ui')}
    vars_['ui'].set(ui())
    vars_['lang'].set(ACTIVE_LANG['code'])
    labels = (('save', T('Sauvegarde (game1.yw)')), ('rom', 'ROM (.cci)'), ('emu', T('Émulateur (azahar.exe)')))
    for r, (k, lab) in enumerate(labels):
        ttk.Label(top, text=lab, width=24).grid(row=r, column=0, sticky='w')
        ttk.Entry(top, textvariable=vars_[k], width=70).grid(row=r, column=1, sticky='we')
        ttk.Button(top, text=T('Parcourir…'), command=lambda k=k: browse(k)).grid(row=r, column=2, padx=(8, 0), pady=2)
    ui_disp = tk.StringVar(value=dict(UI_LANGS)[ui()])
    ttk.Label(top, text=T("Langue de l'application"), width=24).grid(row=3, column=0, sticky='w')
    ui_cb = ttk.Combobox(top, textvariable=ui_disp, values=[lab for c, lab in UI_LANGS], state='readonly', width=24)
    ui_cb.grid(row=3, column=1, sticky='w', pady=2)

    def ui_changed(*_):
        code = {lab: c for c, lab in UI_LANGS}[ui_disp.get()]
        if code == ui():
            return
        opened = state['save'] or any(isinstance(w, tk.Toplevel) for w in root.winfo_children())
        if opened and not messagebox.askyesno('YKWHex', T('Changer la langue ferme les sauvegardes ouvertes. Les modifications non enregistrées seront perdues. Continuer ?')):
            ui_disp.set(dict(UI_LANGS)[ui()])
            return
        vars_['ui'].set(code)
        vars_['lang'].set(names_for(code))
        persist()
        state['restart'] = True
        root.destroy()
    ui_cb.bind('<<ComboboxSelected>>', ui_changed)
    langs = available_languages()
    lang_disp = tk.StringVar(value=dict(langs).get(ACTIVE_LANG['code'], 'Français'))
    ttk.Label(top, text=T('Langue des noms'), width=24).grid(row=4, column=0, sticky='w')
    lang_cb = ttk.Combobox(top, textvariable=lang_disp, values=[lab for c, lab in langs], state='readonly', width=24)
    lang_cb.grid(row=4, column=1, sticky='w')
    game_disp = tk.StringVar(value=GAMES.get(vars_['game'].get(), GAMES['ps']))
    ttk.Label(top, text=T('Jeu (Yo-kai Watch 2)'), width=24).grid(row=5, column=0, sticky='w')
    game_cb = ttk.Combobox(top, textvariable=game_disp, values=list(GAMES.values()), state='readonly', width=24)
    game_cb.grid(row=5, column=1, sticky='w', pady=2)
    PS_YOKAI, PS_ITEMS = ps_only()
    OBTENABLES = obtenables()

    def game_changed(*_):
        vars_['game'].set({v: k for k, v in GAMES.items()}[game_disp.get()])
        persist()
        status.set(T('Jeu : %s. Les listes d\'ajout ne proposent que son contenu.') % game_disp.get())
    game_cb.bind('<<ComboboxSelected>>', game_changed)

    def allowed(key):
        return vars_['game'].get() not in ('bs', 'fs') or (key not in PS_YOKAI and key not in PS_ITEMS)

    top.columnconfigure(1, weight=1)

    def browse(k):
        p = filedialog.askopenfilename()
        if p:
            vars_[k].set(p)
            persist()

    def persist():
        save_config({k: v.get() for k, v in vars_.items()})

    btns = ttk.Frame(root, padding=(0, 8), style='Bar.TFrame')
    btns.pack(fill='x', padx=12)
    status = tk.StringVar(value=T("Ouvre un fichier game1.yw (de préférence une COPIE)."))

    nb = ttk.Notebook(root)
    nb.pack(fill='both', expand=True, padx=12)
    ttk.Label(root, textvariable=status, style='Status.TLabel', anchor='w').pack(side='bottom', fill='x', pady=(10, 0), before=nb)

    # ----- onglet Général
    tab_g = ttk.Frame(nb, padding=12)
    nb.add(tab_g, text=T('Général'))
    money_var = tk.StringVar()
    ttk.Label(tab_g, text=T('Argent (en €) :')).grid(row=0, column=0, sticky='w')
    ttk.Entry(tab_g, textvariable=money_var, width=14).grid(row=0, column=1, padx=6)
    ttk.Button(tab_g, text=T('Appliquer'), command=lambda: apply_money()).grid(row=0, column=2)

    def apply_money():
        s = state['save']
        if not s:
            return
        try:
            s.set_money(parse_euros(money_var.get()))
            status.set(T('Argent mis à jour (pense à enregistrer).'))
        except Exception as e:
            messagebox.showerror(T('Argent'), str(e))

    # ----- sélecteur avec filtre
    def pick(title, options):
        """options : liste de (libellé, valeur). Renvoie la valeur choisie ou None."""
        win = tk.Toplevel(root)
        win.title(title)
        win.geometry('420x480')
        win.transient(root)
        win.grab_set()
        q = tk.StringVar()
        ttk.Entry(win, textvariable=q).pack(fill='x', padx=6, pady=6)
        lb = tk.Listbox(win)
        lb.pack(fill='both', expand=True, padx=6)
        result = {'v': None}
        shown = []

        def refill(*_):
            lb.delete(0, 'end')
            shown.clear()
            t = q.get().lower()
            for lab, val in options:
                if t in lab.lower():
                    shown.append(val)
                    lb.insert('end', lab)
        q.trace_add('write', refill)
        refill()

        def ok(*_):
            sel = lb.curselection()
            if sel:
                result['v'] = shown[sel[0]]
                win.destroy()
        lb.bind('<Double-Button-1>', ok)
        ttk.Button(win, text=T('Choisir'), command=ok).pack(pady=6)
        root.wait_window(win)
        return result['v']

    def ask_int(title, prompt, initial, lo, hi):
        from tkinter import simpledialog
        return simpledialog.askinteger(title, prompt, initialvalue=initial, minvalue=lo, maxvalue=hi, parent=root)

    # ----- onglet Inventaire
    tab_i = ttk.Frame(nb, padding=6)
    nb.add(tab_i, text=T('Inventaire'))
    tv_i = ywtheme.stripes(ttk.Treeview(tab_i, columns=('nom', 'qte', 'cle'), show='headings', height=6), scrollbar=True)
    for c, t, w in (('nom', T('Objet'), 380), ('qte', T('Quantité'), 80), ('cle', T('Clé interne'), 120)):
        tv_i.heading(c, text=t)
        tv_i.column(c, width=w)
    tv_i.pack(fill='both', expand=True)
    bi = ttk.Frame(tab_i)
    bi.pack(fill='x', pady=4)

    def refresh_inv():
        tv_i.delete(*tv_i.get_children())
        s = state['save']
        if not s:
            return
        for e in s.consumables():
            tv_i.insert('', 'end', iid=str(e['slot']), values=(item_name(e['key']), e['count'], '0x%08x' % e['key']))

    def cur_slot(tv):
        sel = tv.selection()
        return int(sel[0]) if sel else None

    def inv_qty():
        s, sl = state['save'], cur_slot(tv_i)
        if s is None or sl is None:
            return
        cur = s.consumables()[sl]['count']
        v = ask_int(T('Quantité'), T('Nouvelle quantité (0-99) :'), cur, 0, 99)
        if v is not None:
            s.set_cons_count(sl, v)
            refresh_inv()

    def inv_del():
        s, sl = state['save'], cur_slot(tv_i)
        if s is None or sl is None:
            return
        s.remove_cons(sl)
        refresh_inv()

    def inv_add():
        s = state['save']
        if s is None:
            return
        opts = [(e['n'] + '   [' + ITEM_CATS[e['c']] + ']', k) for k, e in items_db.items() if e['c'] in ('food', 'item', 'bug') and allowed(k)]
        opts.sort()
        key = pick(T("Ajouter un objet (nourriture, objets, insectes, poissons)"), opts)
        if key is None:
            return
        v = ask_int(T('Quantité'), T('Quantité (1-99) :'), 1, 1, 99)
        if v is None:
            return
        try:
            s.add_cons(key, v)
        except Exception as e:
            messagebox.showerror(T('Ajout'), str(e))
        refresh_inv()

    ttk.Button(bi, text=T('Modifier la quantité'), command=inv_qty).pack(side='left')
    ttk.Button(bi, text=T('Supprimer'), command=inv_del).pack(side='left', padx=6)
    ttk.Button(bi, text=T('Ajouter un objet…'), command=inv_add).pack(side='left')

    # ----- onglet Équipements
    tab_e = ttk.Frame(nb, padding=6)
    nb.add(tab_e, text=T('Équipements'))
    tv_e = ywtheme.stripes(ttk.Treeview(tab_e, columns=('nom', 'cle'), show='headings', height=6), scrollbar=True)
    tv_e.heading('nom', text=T('Équipement'))
    tv_e.heading('cle', text=T('Clé interne'))
    tv_e.column('nom', width=460)
    tv_e.column('cle', width=140)
    tv_e.pack(fill='both', expand=True)

    def refresh_eq():
        tv_e.delete(*tv_e.get_children())
        s = state['save']
        if not s:
            return
        for e in s.equipment():
            tv_e.insert('', 'end', iid=str(e['slot']), values=(item_name(e['key']), '0x%08x' % e['key']))

    def eq_add():
        s = state['save']
        if s is None:
            return
        opts = sorted((e['n'], k) for k, e in items_db.items() if e['c'] == 'equip')
        key = pick(T('Ajouter un équipement'), opts)
        if key is None:
            return
        try:
            s.add_equip(key)
        except Exception as e:
            messagebox.showerror(T('Ajout'), str(e))
        refresh_eq()

    def eq_del():
        s, sl = state['save'], cur_slot(tv_e)
        if s is None or sl is None:
            return
        try:
            s.remove_equip(sl)
        except Exception as e:
            messagebox.showerror(T('Suppression'), str(e))
        refresh_eq()

    be = ttk.Frame(tab_e)
    be.pack(fill='x', pady=4)
    ttk.Button(be, text=T('Ajouter un équipement…'), command=eq_add).pack(side='left')
    ttk.Button(be, text=T('Supprimer'), command=eq_del).pack(side='left', padx=6)

    # ----- onglet Objets importants
    tab_k = ttk.Frame(nb, padding=6)
    nb.add(tab_k, text=T('Objets importants'))
    tv_k = ywtheme.stripes(ttk.Treeview(tab_k, columns=('nom', 'cle'), show='headings', height=6), scrollbar=True)
    tv_k.heading('nom', text=T('Objet'))
    tv_k.heading('cle', text=T('Code'))
    tv_k.column('nom', width=460)
    tv_k.column('cle', width=140)
    tv_k.pack(fill='both', expand=True)

    def refresh_key():
        tv_k.delete(*tv_k.get_children())
        s = state['save']
        for e in s.key_items() if s else ():
            tv_k.insert('', 'end', iid=str(e['slot']), values=(item_name(e['key']), '0x%08x' % e['key']))

    def key_add():
        s = state['save']
        if s is None:
            return
        have = {e['key'] for e in s.key_items()}
        key = pick(T('Ajouter un objet important'), key_options([(e['n'], k) for k, e in items_db.items() if e['c'] == 'key' and k not in have and allowed(k)]))
        if key is None or not messagebox.askyesno(T('Objet important'), T(WARN_ADD) % item_name(key)):
            return
        try:
            s.add_key_item(key)
        except Exception as e:
            messagebox.showerror(T('Ajout'), str(e))
        refresh_key()

    def key_del():
        s, sl = state['save'], cur_slot(tv_k)
        if s is None or sl is None:
            return
        name = item_name(next(e['key'] for e in s.key_items() if e['slot'] == sl))
        if messagebox.askyesno(T('Objet important'), T(WARN_DEL) % name, icon='warning'):
            try:
                s.remove_key_item(sl)
            except Exception as e:
                messagebox.showerror(T('Suppression'), str(e))
            refresh_key()

    bk = ttk.Frame(tab_k)
    bk.pack(fill='x', pady=4)
    ttk.Button(bk, text=T('Ajouter un objet important…'), command=key_add).pack(side='left')
    ttk.Button(bk, text=T('Supprimer'), command=key_del).pack(side='left', padx=6)

    # ----- onglet Yo-kai
    tab_y = ttk.Frame(nb, padding=6)
    nb.add(tab_y, text=T('Yo-kai'))
    tv_y = ywtheme.stripes(ttk.Treeview(tab_y, columns=('slot', 'nom', 'niv', 'pv', 'ver', 'perso', 'med'), show='headings', height=6), scrollbar=True)
    for c, t, w in (('slot', T('Empl.'), 60), ('nom', T('Yo-kai'), 230), ('niv', T('Niveau'), 65), ('pv', T('PV'), 65), ('ver', T('Version'), 60), ('perso', T('Personnalité'), 130), ('med', T('Médaillium'), 80)):
        tv_y.heading(c, text=t)
        tv_y.column(c, width=w)
    tv_y.pack(fill='both', expand=True)
    by = ttk.Frame(tab_y)
    by.pack(fill='x', pady=4)

    def refresh_yk():
        tv_y.delete(*tv_y.get_children())
        s = state['save']
        if not s:
            return
        for y in s.yokai_list():
            r = s.medal_registered(y['species'])
            tv_y.insert('', 'end', iid=str(y['slot']), values=(y['slot'], yk_name(y['species']), y['level'], y['hp'], s.get_version(y['slot']), '%s, %s' % (Save.TRAITS1.get(s.get_personality(y['slot'])[0], 'n°%d' % s.get_personality(y['slot'])[0]), Save.TRAITS2.get(s.get_personality(y['slot'])[1], '?')), '?' if r is None else (T('oui') if r else T('non'))))

    def yk_edit():
        s, sl = state['save'], cur_slot(tv_y)
        if s is None or sl is None:
            return
        y = s.yokai(sl)
        lv = ask_int(T('Niveau'), T('Niveau (1-99) :'), y['level'], 1, 99)
        if lv is None:
            return
        hp = ask_int(T('PV'), T('PV actuels :'), y['hp'], 0, 9999)
        if hp is None:
            return
        s.set_yokai(sl, level=lv, hp=hp)
        refresh_yk()

    def yk_species():
        s, sl = state['save'], cur_slot(tv_y)
        if s is None or sl is None:
            return
        opts = sorted((n + '   [0x%08x]' % h, h) for h, n in yokai_db.items() if h in OBTENABLES and allowed(h))
        h = pick(T("Changer l'espèce (expérimental)"), opts)
        if h is not None:
            s.set_yokai(sl, species=h)
            refresh_yk()

    def yk_export():
        s, sl = state['save'], cur_slot(tv_y)
        if s is None or sl is None:
            return
        p = filedialog.asksaveasfilename(defaultextension='.yk2', filetypes=[(T('Yo-kai'), '*.yk2')],
                                         initialfile='%s.yk2' % yk_name(s.yokai(sl)['species']))
        if p:
            try:
                s.export_yokai(sl, p)
                status.set(T('Yo-kai exporté : ') + p)
            except Exception as e:
                messagebox.showerror('Export', str(e))

    def yk_import():
        s = state['save']
        if s is None:
            return
        p = filedialog.askopenfilename(filetypes=[(T('Yo-kai'), '*.yk2')])
        if not p:
            return
        try:
            with open(p, 'rb') as f:
                d = f.read()
            if d.startswith(YK_MAGIC) and len(d) == len(YK_MAGIC) + YOKAI_SIZE and \
                    any(not allowed(x) for x in struct.unpack('<23I', d[len(YK_MAGIC):])):
                raise ValueError(T("Ce Yo-kai n'existe pas dans %s.") % game_disp.get())
            sl = s.import_yokai(p)
            status.set(T("Yo-kai importé à l'emplacement %d.") % sl)
        except Exception as e:
            messagebox.showerror('Import', str(e))
        refresh_yk()

    def yk_delete():
        s, sl = state['save'], cur_slot(tv_y)
        if s is None or sl is None:
            return
        y = s.yokai(sl)
        if messagebox.askyesno(T('Supprimer'), T('Supprimer %s (emplacement %d) ?\nLes Yo-kai suivants remontent d\'un cran.') % (yk_name(y['species']), sl)):
            try:
                s.delete_yokai(sl)
                if s.medal_registered(y['species']) and not any(o['species'] == y['species'] for o in s.yokai_list()) and \
                        messagebox.askyesno(T('Médaillium'), T('Retirer aussi %s du Médaillium ?\n(Le jeu, lui, garde les Yo-kai déjà obtenus.)') % yk_name(y['species'])):
                    s.unregister_medallium(y['species'])
            except Exception as e:
                messagebox.showerror(T('Suppression'), str(e))
            refresh_yk()

    def yk_stats():
        s, sl = state['save'], cur_slot(tv_y)
        if s is None or sl is None:
            return
        orig = s.get_bonus(sl)
        win = tk.Toplevel(root)
        win.title(T('Statistiques - %s') % yk_name(s.yokai(sl)['species']))
        win.transient(root)
        win.grab_set()
        win.resizable(False, False)
        BUD = Save.BONUS_BUDGET
        # (nom, poids dans le budget, valeur max de la barre, explication de l'effet en jeu)
        rows = ((T('PV'), 0.5, 2 * BUD, T('+2 PV par cran')),
                (T('Force'), 1, BUD, T('+1 Force par cran')),
                (T('Esprit'), 1, BUD, T('+1 Esprit par cran')),
                (T('Défense'), 1, BUD, T('+1 Défense par cran')),
                (T('Vitesse'), 1, BUD, T('+1 Vitesse par cran')))
        ttk.Label(win, text=T('Répartis les points de bonus de ce Yo-kai'), font=('', 11, 'bold')).grid(row=0, column=0, columnspan=4, padx=10, pady=(10, 0), sticky='w')
        ttk.Label(win, text=T("Chaque Yo-kai a %d points à distribuer (les PV coûtent 2 fois moins : 1 point = 2 crans de PV).\n"
                            "Si on dépasse, le jeu recalcule tout : la fenêtre t'empêche donc de dépasser. "
                            "Les PV actuels se règlent avec « Niveau / PV… ».") % BUD,
                  wraplength=560, justify='left', foreground='#444').grid(row=1, column=0, columnspan=4, padx=10, pady=(2, 8), sticky='w')
        ivars = [tk.IntVar(value=v) for v in orig]
        lock = {'busy': False}
        used_txt = tk.StringVar()
        cost_txts = [tk.StringVar() for _ in rows]

        def cost_of(vals):
            return Save.bonus_cost(vals)

        def update(i=None, *_):
            if lock['busy']:
                return
            lock['busy'] = True
            try:
                vals = []
                for v in ivars:
                    try:
                        vals.append(max(0, int(v.get())))
                    except (tk.TclError, ValueError):
                        vals.append(0)
                if i is not None:      # on plafonne la valeur qu'on vient de changer pour rester dans le budget
                    others = sum(vals[k] * rows[k][1] for k in range(5) if k != i)
                    room = max(0, BUD - others)
                    mx = int(room / rows[i][1] + 1e-9)
                    if vals[i] > mx:
                        vals[i] = mx
                        ivars[i].set(mx)
                    if vals[i] > 255:
                        vals[i] = 255
                        ivars[i].set(255)
                total = cost_of(vals)
                bar['value'] = total
                left = BUD - total
                used_txt.set(T('Points utilisés : %g / %d      Restants : %g') % (total, BUD, left))
                lbl_used.configure(foreground='#0a6b0a' if left == 0 else '#222')
                for k, (nm, w, mx, eff) in enumerate(rows):
                    cost_txts[k].set(T('coûte %g pt%s   (%s)') % (vals[k] * w, 's' if vals[k] * w > 1 else '', eff))
            finally:
                lock['busy'] = False

        bar = ttk.Progressbar(win, maximum=BUD, length=560)
        bar.grid(row=2, column=0, columnspan=4, padx=10, pady=(0, 2), sticky='we')
        lbl_used = ttk.Label(win, textvariable=used_txt, font=('', 10, 'bold'))
        lbl_used.grid(row=3, column=0, columnspan=4, padx=10, pady=(0, 8), sticky='w')

        for k, (nm, w, mx, eff) in enumerate(rows):
            ttk.Label(win, text=nm, width=9, font=('', 10, 'bold')).grid(row=4 + k, column=0, sticky='w', padx=(10, 4), pady=3)
            sc = tk.Scale(win, from_=0, to=mx, orient='horizontal', variable=ivars[k], length=260, showvalue=False,
                          command=lambda _v, k=k: update(k))
            sc.grid(row=4 + k, column=1, padx=4)
            ttk.Spinbox(win, from_=0, to=mx, textvariable=ivars[k], width=5, command=lambda k=k: update(k)).grid(row=4 + k, column=2, padx=4)
            ivars[k].trace_add('write', lambda *_a, k=k: update(k))
            ttk.Label(win, textvariable=cost_txts[k], foreground='#555').grid(row=4 + k, column=3, sticky='w', padx=6)

        def setall(vals):
            lock['busy'] = True
            for v, x in zip(ivars, vals):
                v.set(x)
            lock['busy'] = False
            update()

        ttk.Label(win, text=T('Répartitions rapides :')).grid(row=9, column=0, columnspan=4, sticky='w', padx=10, pady=(10, 2))
        pb = ttk.Frame(win)
        pb.grid(row=10, column=0, columnspan=4, padx=10, sticky='w')
        quick = ((T('Équilibré'), [16, 8, 8, 8, 8]), (T('Tout en PV'), [BUD * 2, 0, 0, 0, 0]), (T('Tout en Force'), [0, BUD, 0, 0, 0]),
                 (T('Tout en Esprit'), [0, 0, BUD, 0, 0]), (T('Tout en Défense'), [0, 0, 0, BUD, 0]), (T('Tout en Vitesse'), [0, 0, 0, 0, BUD]))
        for lab, vals in quick:
            ttk.Button(pb, text=lab, command=lambda vals=vals: setall(vals)).pack(side='left', padx=2)
        ttk.Button(pb, text=T('Annuler'), command=lambda: setall(orig)).pack(side='left', padx=(12, 2))
        update()

        def apply():
            try:
                c = [int(v.get()) for v in ivars]
            except (tk.TclError, ValueError):
                messagebox.showerror(T('Statistiques'), T('Entre des nombres entiers.'))
                return
            try:
                s.set_bonus(sl, c)
            except ValueError as e:
                messagebox.showerror(T('Statistiques'), str(e))
                return
            win.destroy()
            refresh_yk()
        bf = ttk.Frame(win)
        bf.grid(row=11, column=0, columnspan=4, pady=12)
        ttk.Button(bf, text=T('Appliquer'), command=apply).pack(side='left', padx=6)
        ttk.Button(bf, text=T('Fermer'), command=win.destroy).pack(side='left', padx=6)

    def yk_moves():
        s, sl = state['save'], cur_slot(tv_y)
        if s is None or sl is None:
            return
        cur = s.get_moves(sl)
        win = tk.Toplevel(root)
        win.title(T('Niveaux des attaques - %s') % yk_name(s.yokai(sl)['species']))
        win.transient(root)
        win.grab_set()
        ttk.Label(win, text=T("Niveau de l'attaque, de la technique et de l'âme suprême (les étoiles de l'écran 2/2 des statistiques).\n"
                            "Vérifié en jeu : le niveau 1 -> 2 de l'attaque change sa puissance (20x3 -> 22x3). Dans le jeu on observe des niveaux de 1 à 6.\n"
                            "Compteur : utilisations restantes avant le niveau suivant (laisse-le tel quel si tu hésites)."), wraplength=520).grid(row=0, column=0, columnspan=3, padx=8, pady=8)
        ttk.Label(win, text=T('Niveau')).grid(row=1, column=1)
        ttk.Label(win, text=T('Compteur')).grid(row=1, column=2)
        lv_vars, ct_vars = [], []
        for i, name in enumerate(Save.MOVES):
            ttk.Label(win, text=name).grid(row=2 + i, column=0, sticky='w', padx=8, pady=3)
            a = tk.StringVar(value=str(cur[i][0]))
            b = tk.StringVar(value=str(cur[i][1]))
            ttk.Entry(win, textvariable=a, width=6).grid(row=2 + i, column=1, padx=4)
            ttk.Entry(win, textvariable=b, width=8).grid(row=2 + i, column=2, padx=4)
            lv_vars.append(a)
            ct_vars.append(b)

        def apply():
            try:
                s.set_moves(sl, [(int(a.get()), int(b.get())) for a, b in zip(lv_vars, ct_vars)])
            except ValueError as e:
                messagebox.showerror(T('Attaques'), str(e) if 'attendus' in str(e) else T('Entre des nombres entiers.'))
                return
            win.destroy()
            refresh_yk()
        ttk.Button(win, text=T('Appliquer'), command=apply).grid(row=6, column=0, columnspan=3, pady=10)

    def yk_raw():
        s, sl = state['save'], cur_slot(tv_y)
        if s is None or sl is None:
            return
        r = s.yokai_raw(sl)
        win = tk.Toplevel(root)
        win.title(T('Valeurs brutes - %s (avancé)') % yk_name(s.yokai(sl)['species']))
        win.transient(root)
        win.grab_set()
        ttk.Label(win, text=T("Rôle de la plupart de ces valeurs non confirmé : modifie-les seulement pour tester, sur une copie.\n"
                            "Connus : w12 = expérience, w13 = PV (16 bits bas), w18 = niveau (octet haut). L'ordre (w19) et le lien (w22) sont verrouillés."),
                  foreground='#a00', wraplength=520).grid(row=0, column=0, columnspan=4, padx=6, pady=6)
        known = {0: T('espèce (hash)'), 9: T('w9 (rôle incertain)'), 10: T('w10 (rôle incertain)'), 11: T('w11 (rôle incertain)'),
                 12: T('expérience'), 13: T('PV (bas) / état (haut)'), 14: 'marqueur', 18: T('niveau (octet haut)'), 19: T('ordre (verrouillé)'),
                 20: T('tribu / attitude'), 21: 'compteurs', 22: T('lien (verrouillé)')}
        ents = []
        for j in range(23):
            c, rr = (j // 12) * 2, j % 12 + 1
            ttk.Label(win, text='w%d %s' % (j, ('- ' + known[j]) if j in known else '')).grid(row=rr, column=c, sticky='w', padx=4)
            var = tk.StringVar(value='%08x' % struct.unpack_from('<I', r, j * 4)[0])
            e = ttk.Entry(win, textvariable=var, width=10, state='disabled' if j in (19, 22) else 'normal')
            e.grid(row=rr, column=c + 1, padx=4, pady=1)
            ents.append(var)

        def apply():
            try:
                words = [int(v.get(), 16) for v in ents]
                if words[0] == 0:
                    raise ValueError(T("L'espèce ne peut pas être nulle."))
            except ValueError as e:
                messagebox.showerror(T('Valeurs brutes'), str(e) if 'espèce' in str(e) else T('Valeur hexadécimale invalide.'))
                return
            s.set_yokai_words(sl, words)
            win.destroy()
            refresh_yk()
        ttk.Button(win, text=T('Appliquer'), command=apply).grid(row=14, column=0, columnspan=4, pady=8)

    def yk_medal_all():
        s = state['save']
        if s is None:
            return
        n = 0
        for y in s.yokai_list():
            if s.medal_registered(y['species']) is False:
                s.register_medallium(y['species'])
                n += 1
        status.set(T('%d Yo-kai inscrit(s) au Médaillium.') % n)
        refresh_yk()

    def yk_version():
        s, sl = state['save'], cur_slot(tv_y)
        if s is None or sl is None:
            return
        cur = s.get_version(sl)
        s.set_version(sl, 'FB' if cur == 'EF' else 'EF')
        status.set(T('Version de %s : %s -> %s (icône EF = Esprits farceurs, FB = Fantômes bouffis).') % (yk_name(s.yokai(sl)['species']), cur, s.get_version(sl)))
        refresh_yk()

    def yk_create():
        s = state['save']
        if s is None:
            return
        opts = sorted((n + '   [0x%08x]' % h, h) for h, n in yokai_db.items() if h in OBTENABLES and allowed(h))
        h = pick(T('Ajouter un Yo-kai'), opts)
        if h is None:
            return
        lv = ask_int(T('Niveau'), T('Niveau du nouveau Yo-kai (1-99) :'), 1, 1, 99)
        if lv is None:
            return
        try:
            slot = s.create_yokai(h, lv)
            status.set(T('%s ajouté (emplacement %d). Réglages possibles : Statistiques, Personnalité, Version EF/FB.') % (yk_name(h), slot))
        except Exception as e:
            messagebox.showerror(T('Ajout'), str(e))
        refresh_yk()

    def yk_person():
        s, sl = state['save'], cur_slot(tv_y)
        if s is None or sl is None:
            return
        t1, t2 = s.get_personality(sl)
        win = tk.Toplevel(root)
        win.title(T('Personnalité - %s') % yk_name(s.yokai(sl)['species']))
        win.transient(root)
        win.grab_set()
        l1 = ['%d - %s' % (k, Save.TRAITS1[k]) for k in range(1, 6)] + ['0 - %s' % Save.TRAITS1[0]]
        l2 = ['%d - %s' % (k, v) for k, v in Save.TRAITS2.items()]
        v1 = tk.StringVar(value='%d - %s' % (t1, Save.TRAITS1.get(t1, '?')))
        v2 = tk.StringVar(value='%d - %s' % (t2, Save.TRAITS2.get(t2, '?')))
        ttk.Label(win, text=T('1er mot (Ferme, Détendu, Frivole, Distrait, Maladroit)')).grid(row=0, column=0, padx=8, pady=(8, 0), sticky='w')
        ttk.Combobox(win, textvariable=v1, values=l1, state='readonly', width=30).grid(row=1, column=0, padx=8, sticky='w')
        ttk.Label(win, text=T('2e mot (comme les objets « Rend le Yo-kai … »)')).grid(row=2, column=0, padx=8, pady=(8, 0), sticky='w')
        ttk.Combobox(win, textvariable=v2, values=l2, state='readonly', width=30).grid(row=3, column=0, padx=8, sticky='w')

        def apply():
            try:
                s.set_personality(sl, int(v1.get().split(' - ')[0]), int(v2.get().split(' - ')[0]))
            except (ValueError, IndexError) as e:
                messagebox.showerror(T('Personnalité'), str(e))
                return
            win.destroy()
            refresh_yk()
        ttk.Button(win, text=T('Appliquer'), command=apply).grid(row=4, column=0, pady=10)

    for line in (
            ((T('Ajouter…'), yk_create),
             (T('Niveau / PV…'), yk_edit),
             (T('Statistiques…'), yk_stats),
             (T('Attaques…'), yk_moves),
             (T('Personnalité…'), yk_person),
             (T('Version EF/FB'), yk_version),
             (T('Supprimer'), yk_delete)),
            ((T('Inscrire tous au Médaillium'), yk_medal_all),
             (T('Exporter (.yk2)'), yk_export),
             (T('Importer (.yk2)'), yk_import),
             (T('Espèce… (expérimental)'), yk_species),
             (T('Valeurs brutes…'), yk_raw))):
        fr = ttk.Frame(by)
        fr.pack(fill='x', pady=(4, 0))
        for text, cmd in line:
            ttk.Button(fr, text=text, command=cmd).pack(side='left', padx=(0, 6))

    # ----- onglet Journal (head.yw)
    tab_h = ttk.Frame(nb, padding=8)
    nb.add(tab_h, text=T('Journal (head.yw)'))
    ttk.Label(tab_h, text=T("Résumé affiché à l'écran de choix de sauvegarde : les 6 Yo-kai de l'équipe.\n"
                          "Le jeu le réécrit à chaque sauvegarde en jeu ; ici tu peux le mettre à jour sans sauvegarder."),
              wraplength=640).grid(row=0, column=0, columnspan=3, sticky='w', pady=(0, 6))
    ttk.Label(tab_h, text=T('Fichier head.yw :')).grid(row=1, column=0, sticky='w')
    ttk.Entry(tab_h, textvariable=vars_['head'], width=64).grid(row=1, column=1, sticky='we')
    ttk.Button(tab_h, text=T('Parcourir…'), command=lambda: browse('head')).grid(row=1, column=2, padx=4)
    head_state = {'h': None, 'combos': [], 'vars': [], 'labels': {}}
    _sp2base, _basename = load_base()

    def base_label(b):
        return T('(vide)') if b == 0 else '%s  [0x%08x]' % (_basename.get(b, '?'), b)

    def head_options():
        opts = {0: base_label(0)}
        s = state['save']
        if s:
            for y in s.yokai_list():
                b = _sp2base.get(y['species'])
                if b:
                    opts[b] = base_label(b)
        h = head_state['h']
        if h:
            for b in h.team():
                opts.setdefault(b, base_label(b))
        return opts

    def head_refresh():
        h = head_state['h']
        opts = head_options()
        head_state['labels'] = {v: k for k, v in opts.items()}
        for i, cb in enumerate(head_state['combos']):
            cb['values'] = list(opts.values())
            head_state['vars'][i].set(opts.get(h.team()[i], base_label(0)) if h else base_label(0))

    def head_load():
        path = vars_['head'].get()
        if not path:
            save_p = vars_['save'].get()
            cand = os.path.join(os.path.dirname(save_p), 'head.yw') if save_p else ''
            path = cand if cand and os.path.isfile(cand) else filedialog.askopenfilename(filetypes=[('head.yw', '*.yw'), (T('Tous'), '*')])
            if not path:
                return
            vars_['head'].set(path)
        try:
            head_state['h'] = HeadFile(path)
        except Exception as e:
            messagebox.showerror('head.yw', str(e))
            return
        persist()
        head_refresh()
        status.set(T('head.yw chargé : ') + path)

    def head_apply_ui():
        h = head_state['h']
        if not h:
            return False
        ids = [head_state['labels'].get(v.get(), 0) for v in head_state['vars']]
        h.set_team(ids)
        return True

    def head_sync():
        h, s = head_state['h'], state['save']
        if not h or not s:
            messagebox.showinfo(T('Journal'), T("Charge d'abord la sauvegarde ET le head.yw."))
            return
        h.sync_with_box([y['species'] for y in s.yokai_list()])
        head_refresh()
        status.set(T('Équipe du journal synchronisée avec la boîte (6 Yo-kai maximum).'))

    def head_save():
        if not head_apply_ui():
            messagebox.showinfo(T('Journal'), T("Charge d'abord un head.yw."))
            return
        try:
            out = head_state['h'].save()
            status.set(T('Enregistré : %s (sauvegarde de secours créée à côté).') % out)
        except Exception as e:
            messagebox.showerror('head.yw', str(e))

    for i in range(HEAD_SLOTS):
        ttk.Label(tab_h, text=T('Place %d %s') % (i + 1, T('(devant)') if i < 3 else T('(derrière)'))).grid(row=3 + i, column=0, sticky='w', pady=2)
        v = tk.StringVar(value=base_label(0))
        cb = ttk.Combobox(tab_h, textvariable=v, state='readonly', width=48)
        cb.grid(row=3 + i, column=1, sticky='w')
        head_state['vars'].append(v)
        head_state['combos'].append(cb)
    hb = ttk.Frame(tab_h)
    hb.grid(row=10, column=0, columnspan=3, sticky='w', pady=10)
    ttk.Button(hb, text=T('Charger head.yw'), command=head_load).pack(side='left')
    ttk.Button(hb, text=T('Synchroniser avec la boîte'), command=head_sync).pack(side='left', padx=6)
    ttk.Button(hb, text=T('Enregistrer head.yw'), command=head_save).pack(side='left')

    # ----- ouvrir / enregistrer / lancer
    def do_open():
        path = vars_['save'].get()
        if not path:
            path = filedialog.askopenfilename(filetypes=[(T('Sauvegarde'), '*.yw'), (T('Tous'), '*')])
            if not path:
                return
            vars_['save'].set(path)
        w3 = os.path.isfile(path) and is_yw3(path)
        if w3 is True:
            from yw3gui import open_window as open3
            persist()
            open3(path, root, vars_['lang'].get() or 'fr', on_launch=do_launch, game=vars_['game3'].get() or 'west',
                  on_game=lambda g: (vars_['game3'].set(g), persist()))
            status.set(T('Yo-kai Watch 3 détecté : ouvert dans sa propre fenêtre.'))
            return
        if w3:
            messagebox.showerror(T('Ouverture'), w3)
            return
        if is_yw1(path):                        # Yo-kai Watch 1 : fenêtre dédiée
            from yw1gui import open_window
            persist()
            open_window(path, root, vars_['lang'].get() or 'fr', on_launch=do_launch)
            status.set(T('Yo-kai Watch 1 détecté : ouvert dans sa propre fenêtre.'))
            return
        try:
            state['save'] = Save(path)
        except Exception as e:
            messagebox.showerror(T('Ouverture'), str(e))
            return
        s = state['save']
        g = guess_game(s) or (vars_['game'].get() if vars_['game'].get() in ('bs', 'fs') else 'bs')
        if g != vars_['game'].get():   # jeu déduit du fichier
            vars_['game'].set(g)
            game_disp.set(GAMES[vars_['game'].get()])
        persist()
        money_var.set(euros(s.get_money()))
        refresh_inv()
        refresh_eq()
        refresh_key()
        refresh_yk()
        status.set(T('Sauvegarde chargée : ') + path)

    def do_save():
        s = state['save']
        if not s:
            return
        try:
            apply_money()
            out = s.save()
            status.set(T('Enregistré : %s (sauvegarde de secours créée à côté).') % out)
        except Exception as e:
            messagebox.showerror(T('Enregistrement'), str(e))

    def do_launch():
        persist()
        try:
            launch_emulator(vars_['emu'].get(), vars_['rom'].get())
            status.set(T("Émulateur lancé."))
        except Exception as e:
            messagebox.showerror(T('Émulateur'), str(e))

    ttk.Button(btns, text=T('Ouvrir'), command=do_open).pack(side='left')
    ttk.Button(btns, text=T('Enregistrer'), command=do_save).pack(side='left', padx=6)
    ttk.Button(btns, text=T("Lancer l'émulateur"), command=do_launch).pack(side='left')

    def lang_changed(*_):
        code = {lab: c for c, lab in langs}.get(lang_disp.get(), 'fr')
        vars_['lang'].set(code)
        set_language(code)
        a_, b_ = load_db()
        items_db.clear()
        items_db.update(a_)
        yokai_db.clear()
        yokai_db.update(b_)
        _basename.clear()
        _basename.update(load_base()[1])
        persist()
        refresh_inv()
        refresh_eq()
        refresh_key()
        refresh_yk()
        head_refresh()
        status.set(T('Langue des noms : %s') % lang_disp.get())
    lang_cb.bind('<<ComboboxSelected>>', lang_changed)

    root.mainloop()
    return state.get('restart', False)


if __name__ == '__main__':
    try:
        while run_gui():        # relancé quand on change la langue de l'application
            pass
    except ImportError as e:
        sys.exit("Module manquant : %s\nInstalle-le avec : python -m pip install cryptography" % e)
