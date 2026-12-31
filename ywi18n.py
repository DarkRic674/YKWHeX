"""Langue de l'interface. Les textes sont écrits en français dans le code ; T() renvoie leur traduction (lang_ui.json)."""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
UI_LANGS = [('fr', 'Français'), ('en', 'English'), ('ja', '日本語'), ('es', 'Español'), ('it', 'Italiano'),
            ('de', 'Deutsch'), ('nl', 'Nederlands'), ('ru', 'Русский')]
_state = {'lang': 'fr', 'table': None, 'back': {}}

# messages techniques rares : une seule traduction par famille
FAMILIES = [
    ('Structure de la sauvegarde non reconnue', r'introuvable|non reconnue|inattendue|Fichier illisible|trop court|CRC32|AES-CCM|(head\.yw|Fichier Yo-kai|Enregistrement de Yo-kai) invalide|modèle dans|Boîte des Yo-kai hors'),
    ('Valeur hors limites', r'hors limites|attendu|Il faut 5 valeurs|Personnalité (invalide|inconnue)|Version inconnue|Espèce inconnue|Emplacement'),
    ("Cette sauvegarde est rangée d'une façon non gérée.", r"d'une façon|a des trous"),
    ('Liste pleine', r'plein|vide ou|Plus de numéro'),
    ('Cet objet est déjà présent.', r'équipement est déjà présent'),
    ('Impossible de supprimer le dernier Yo-kai', r'dernier Yo-kai'),
]


def system_lang():
    """Langue de l'ordinateur si l'interface existe dans cette langue, sinon l'anglais."""
    code = ''
    if sys.platform == 'win32':
        try:
            import ctypes
            code = {0x0C: 'fr', 0x09: 'en', 0x11: 'ja', 0x0A: 'es', 0x10: 'it', 0x07: 'de', 0x13: 'nl', 0x19: 'ru'}.get(
                ctypes.windll.kernel32.GetUserDefaultUILanguage() & 0x3FF, 'en')
        except Exception:
            pass
    code = code or (os.environ.get('LC_ALL') or os.environ.get('LANG') or 'fr')[:2].lower()
    return code if code in dict(UI_LANGS) else 'en'


def set_ui(lang):
    if _state['table'] is None:
        with open(os.path.join(ROOT, 'lang_ui.json'), encoding='utf-8') as f:
            _state['table'] = json.load(f)
    _state['lang'] = lang if lang in dict(UI_LANGS) else 'en'
    _state['back'] = {}
    return _state['lang']


def ui():
    return _state['lang']


def T(text):
    lang = _state['lang']
    if lang == 'fr' or not text:
        return text
    entry = _state['table'].get(text.replace('Médallium', 'Médaillium'))
    if entry is None:
        for name, pattern in FAMILIES:
            if re.search(pattern, text):
                args = re.findall(r'%[.\d]*[a-z]', text)       # garde les mêmes arguments que le message d'origine
                rng = re.search(r'\(\d[\d\s]*-\s*\d[\d\s]*\)', text)
                return (_state['table'][name][lang] + (' ' + rng.group(0) if rng else '') + (' (%s)' % ', '.join(args) if args else ''))
        return text
    out = entry[lang]
    _state['back'][out] = text
    return out


def source(text):
    """Texte français d'origine d'un texte déjà traduit (sert à choisir la couleur des boutons)."""
    return _state['back'].get(text, text)


class TDict(dict):
    """Dictionnaire dont les valeurs sont traduites à la lecture."""
    def __getitem__(self, k): return T(dict.__getitem__(self, k))
    def get(self, k, d=None): return self[k] if k in self else d
    def values(self): return [self[k] for k in self]
    def items(self): return [(k, self[k]) for k in self]


class TList(tuple):
    """Suite de textes traduits à la lecture."""
    def __getitem__(self, i): return T(tuple.__getitem__(self, i))
    def __iter__(self): return (T(x) for x in tuple.__iter__(self))
