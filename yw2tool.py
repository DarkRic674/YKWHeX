#!/usr/bin/env python3
"""Outil en ligne de commande (version de test) - utilise la même logique que ykwhex.py.

  python yw2tool.py info  game1.yw
  python yw2tool.py money game1.yw 99999 -o game1_modif.yw       (centimes d'euro)
  python yw2tool.py item  game1.yw 0x6b85c07a 99 -o game1_modif.yw
TOUJOURS travailler sur une copie.
"""
import argparse, sys
from ykwhex import Save, euros, load_db


def main():
    items, yokai = load_db()
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd', required=True)
    a = sub.add_parser('info'); a.add_argument('save')
    b = sub.add_parser('money'); b.add_argument('save'); b.add_argument('cents', type=int); b.add_argument('-o', required=True)
    c = sub.add_parser('item'); c.add_argument('save'); c.add_argument('key'); c.add_argument('count', type=int); c.add_argument('-o', required=True)
    args = ap.parse_args()
    s = Save(args.save)
    if args.cmd == 'info':
        print('Argent :', euros(s.get_money()), '€')
        print('Consommables (%d) :' % len(s.consumables()))
        for e in s.consumables():
            print('  0x%08x  x%-3d %s' % (e['key'], e['count'], items.get(e['key'], {}).get('n', '?')))
        print('Yo-kai :', ', '.join('%s niv.%d' % (yokai.get(y['species'], '?'), y['level']) for y in s.yokai_list()))
        return
    if args.cmd == 'money':
        s.set_money(args.cents)
    else:
        key = int(args.key, 0)
        for e in s.consumables():
            if e['key'] == key:
                s.set_cons_count(e['slot'], args.count)
                break
        else:
            sys.exit("Objet absent de l'inventaire (utilise ykwhex.py pour en ajouter)")
    s.path = args.o
    s.save(args.o)
    print('Écrit :', args.o)

if __name__ == '__main__':
    main()
