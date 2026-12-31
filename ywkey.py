"""Objets importants : même bloc dans Yo-kai Watch 1, 2 et 3 (type 6 de la section 3, juste après les équipements).

Une ligne = 8 octets : indice u16 (0x2000 + n), numéro de série u16, objet u32. Pas de quantité.
"""
import struct

from ywi18n import T


class KeyItems:
    def _key_block(self):
        size = struct.unpack_from('<I', self.p, self.equip_off - 4)[0] >> 8       # taille du bloc des équipements
        h = self.equip_off + size + 4
        magic, info = struct.unpack_from('<H2xI', self.p, h)
        if magic != 0xFFFE or info & 0xFF != 6:
            raise ValueError(T('Liste des objets importants introuvable'))
        return h + 8, (info >> 8) // 8

    def key_items(self):
        off, cap = self._key_block()
        rows = [struct.unpack_from('<HHI', self.p, off + 8 * i) for i in range(cap)]
        return [{'slot': i, 'idx': a, 'serial': b, 'key': k} for i, (a, b, k) in enumerate(rows) if k]

    def _key_rows(self, rows):
        off, cap = self._key_block()
        data = b''.join(struct.pack('<HHI', e['idx'], e['serial'], e['key']) for e in rows)
        self.p[off:off + 8 * cap] = data + bytes(8 * cap - len(data))

    def add_key_item(self, key):
        rows, cap = self.key_items(), self._key_block()[1]
        if any(e['key'] == key for e in rows):
            raise ValueError(T('Cet objet est déjà présent.'))
        used = {e['idx'] & 0xFFF for e in rows}
        n = max(used, default=-1) + 1
        if n >= cap:
            n = next((i for i in range(cap) if i not in used), None)
        if n is None:
            raise ValueError(T('Liste des objets importants pleine'))
        rows.append({'idx': 0x2000 + n, 'serial': (max((e['serial'] for e in rows), default=0) + 1) & 0xFFFF, 'key': key})
        self._key_rows(rows)

    def remove_key_item(self, slot):
        rows = self.key_items()
        if not any(e['slot'] == slot for e in rows):
            raise ValueError(T('Emplacement invalide'))
        self._key_rows([e for e in rows if e['slot'] != slot])


WARN_ADD = ("Certains objets importants sont liés à l'histoire ou à une quête.\n"
            "En ajouter un ne fait pas avancer la quête, et peut la perturber.\n\nAjouter %s ?")
WARN_DEL = ("Supprimer un objet important peut bloquer l'histoire ou une quête.\n\nSupprimer %s ?")


def options(pairs):
    """[(nom, clé)] triés ; le code est ajouté quand plusieurs objets ont le même nom."""
    pairs = [(n, k) for n, k in pairs if n and n != '?' and not n.startswith('Important Item')]
    names = [n for n, _ in pairs]
    return sorted((n if names.count(n) == 1 else '%s   [0x%08x]' % (n, k), k) for n, k in pairs)
