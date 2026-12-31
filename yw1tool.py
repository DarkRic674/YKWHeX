#!/usr/bin/env python3
"""Outil en ligne de commande pour les sauvegardes de Yo-kai Watch 1 (version de test).

  python yw1tool.py info  game1.yw [--lang fr]
  python yw1tool.py edit  game1.yw -o copie.yw [--money N] [--item NOM_OU_CLE=QTE ...]
                          [--levels EMPLACEMENT=ATQ,TECH,AME ...] [--add-yokai NOM[,NIVEAU] ...] [--level EMPLACEMENT=N ...] [--xp EMPLACEMENT=N ...] [--hp EMPLACEMENT=N ...]
Toujours travailler sur une copie ; avec -o le fichier d'origine n'est pas modifié.
"""
import argparse
import sys

from yw1save import Save1, SaveError, available_langs


def find_item(s, txt):
    try:
        return int(txt, 16) if txt.lower().startswith('0x') else int(txt)
    except ValueError:
        pass
    hits = [k for k, v in s.items.items() if v['n'].lower() == txt.lower()]
    if not hits:
        hits = [k for k, v in s.items.items() if txt.lower() in v['n'].lower()]
    if len(hits) != 1:
        sys.exit("Objet « %s » : %d résultat(s). Précise le nom ou donne la clé (0x...)." % (txt, len(hits)))
    return hits[0]


def info(s):
    print("Argent : %d   Yo-kai : %d (compteur de la sauvegarde : %d)" % (s.get_money(), len(s.yokai_list()), s.yokai_count()))
    print("\nYo-kai :")
    for y in s.yokai_list():
        print("  [%3d] %-18s niv %2d  perso %-10s attaque %d  technique %d  âme %d   XP %d   PV %d (%d %%)   espèce 0x%08x" % (
            y['slot'], y['name'], y['level'], s.personality(y['slot']), y['atk'][0], y['tech'][0], y['soul'][0], y['xp'], y['hp'], y['hp_pct'], y['species']))
        print("        naissance %s   bonus %s   Médaillium : %s" % (s.get_iv(y['slot']), s.get_extra(y['slot']), 'oui' if s.in_medallium(y['species']) else 'non'))
    print("\nObjets :")
    for e in s.consumables():
        print("  [%3d] %-24s x%d   clé 0x%08x" % (e['slot'], s.item_name(e['key']), e['count'], e['key']))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['info', 'edit'])
    ap.add_argument('save')
    ap.add_argument('-o', '--out')
    ap.add_argument('--lang', default='fr', help='langues : ' + ', '.join(available_langs()))
    ap.add_argument('--money', type=int)
    ap.add_argument('--item', action='append', default=[])
    ap.add_argument('--levels', action='append', default=[])
    ap.add_argument('--add-yokai', action='append', default=[])
    ap.add_argument('--list-yokai', action='store_true', help='liste les Yo-kai ajoutables')
    ap.add_argument('--del-yokai', type=int, action='append', default=[], help='emplacement à supprimer')
    ap.add_argument('--iv', action='append', default=[], help='SLOT=PV,FOR,ESP,DEF,VIT (0-10)')
    ap.add_argument('--bonus', action='append', default=[], help='SLOT=PV,FOR,ESP,DEF,VIT (0-100)')
    ap.add_argument('--level', action='append', default=[])
    ap.add_argument('--xp', action='append', default=[])
    ap.add_argument('--hp', action='append', default=[])
    a = ap.parse_args()
    try:
        s = Save1(a.save, a.lang)
    except SaveError as e:
        sys.exit("Erreur : %s" % e)
    if a.list_yokai:
        for k, n in s.species_list():
            print('0x%08x  %s' % (k, n))
        return
    if a.cmd == 'info':
        return info(s)
    if not a.out:
        sys.exit("Indique le fichier de sortie avec -o (ne modifie pas l'original).")
    if a.money is not None:
        s.set_money(a.money)
    for it in a.item:
        name, q = it.rsplit('=', 1)
        key = find_item(s, name)
        lst = {e['key']: e for e in s.consumables()}
        if key in lst:
            s.set_cons_count(lst[key]['slot'], int(q))
        else:
            s.add_cons(key, int(q))
        print("objet %s -> %s" % (s.item_name(key), q))
    for l in a.levels:
        slot, v = l.split('=')
        atk, tech, soul = (int(x) for x in v.split(','))
        s.set_levels(int(slot), atk, tech, soul)
    for l in a.add_yokai:
        nom, _, niv = l.partition(',')
        sp = s.find_species(nom)
        slot = s.add_yokai(sp, int(niv) if niv else 1)
        print('Ajouté : %s (niveau %s) à l\'emplacement %d' % (s.yokai_name(sp), niv or 1, slot))
    for l, fn in [(x, s.set_iv) for x in a.iv] + [(x, s.set_extra) for x in a.bonus]:
        slot, v = l.split('=')
        fn(int(slot), v.split(','))
    for l in a.level:
        slot, v = l.split('=')
        s.set_level(int(slot), int(v))
    for l in a.xp:
        slot, v = l.split('=')
        s.set_xp(int(slot), int(v))
    for l in a.hp:
        slot, v = l.split('=')
        s.set_hp(int(slot), int(v))
    for sl in sorted(a.del_yokai, reverse=True):
        s.delete_yokai(sl)
    s.save(a.out, backup=False)
    print("écrit :", a.out)


if __name__ == '__main__':
    main()
