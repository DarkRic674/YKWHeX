#!/usr/bin/env python3
"""Fenêtre d'édition des sauvegardes de Yo-kai Watch 1 (game1.yw).
Ouverte automatiquement par ykwhex.py, ou seule : python yw1gui.py [game1.yw]"""
import sys

from yw1save import Save1, STATS, available_langs, load_lang

import ywtheme
from ywi18n import T, TDict, set_ui, system_lang
from ywkey import WARN_ADD, WARN_DEL, options as key_options

CATS = TDict({'food': 'Nourriture', 'item': 'Objets', 'bug': 'Insectes / poissons'})


def open_window(path=None, root=None, lang='fr', on_launch=None):
    import tkinter as tk
    from tkinter import filedialog, font as tkfont, messagebox, simpledialog, ttk

    win = tk.Toplevel(root) if root else tk.Tk()
    win.title('YKWHex - Yo-kai Watch 1')
    win.geometry('1040x720')
    win.minsize(820, 520)
    ywtheme.window(win, 'YO-KAI WATCH 1', T('Éditeur de sauvegarde'))
    langs = {c: load_lang(c).get('label', c) for c in available_langs()}
    if lang not in langs:
        lang = {'esus': 'es', 'frca': 'fr'}.get(lang, 'en')      # langue sans noms pour ce jeu : anglais
    st = {'s': None, 'lang': lang, 'dirty': False}
    status = tk.StringVar(value=T("Ouvre un game1.yw de Yo-kai Watch 1 (de préférence une COPIE)."))
    money = tk.StringVar()

    bar = ttk.Frame(win, padding=10, style='Card.TFrame')
    bar.pack(fill='x', padx=12, pady=(12, 4))
    nb = ttk.Notebook(win)
    nb.pack(fill='both', expand=True, padx=12)
    ttk.Label(win, textvariable=status, style='Status.TLabel', anchor='w').pack(side='bottom', fill='x', pady=(10, 0), before=nb)

    def guard(title, fn):
        """Exécute fn ; affiche l'erreur au lieu de planter. Renvoie True si tout va bien."""
        try:
            fn()
            return True
        except Exception as e:
            messagebox.showerror(title, str(e), parent=win)
            return False

    def changed(msg):
        st['dirty'] = True
        refresh()
        status.set(msg + T(' (pense à enregistrer).'))

    def table(parent, cols):
        fr = ttk.Frame(parent)
        fr.pack(fill='both', expand=True)
        head = tkfont.Font(root=win, font=ttk.Style(win).lookup('Treeview.Heading', 'font'))
        tv = ywtheme.stripes(ttk.Treeview(fr, columns=[c[0] for c in cols], show='headings', height=6))
        for c, t, w, anc in cols:
            tv.heading(c, text=t)
            w = max(w, head.measure(t) + 18)                 # titre entier visible dans toutes les langues
            tv.column(c, width=w, minwidth=w if c != 'nom' else 90, anchor=anc)
        sb = ttk.Scrollbar(fr, command=tv.yview)
        tv.configure(yscrollcommand=sb.set)
        sb.pack(side='right', fill='y')
        tv.pack(side='left', fill='both', expand=True)
        return tv

    def sel(tv, what):
        if not st['s']:
            return None
        x = tv.selection()
        if not x:
            messagebox.showinfo(T('Sélection'), T("Choisis d'abord %s dans la liste.") % what, parent=win)
            return None
        return int(x[0])

    def pick(title, options):
        w = tk.Toplevel(win)
        w.title(title)
        w.geometry('420x480')
        w.transient(win)
        q, shown, res = tk.StringVar(), [], [None]
        e = ttk.Entry(w, textvariable=q)
        e.pack(fill='x', padx=6, pady=6)
        e.focus_set()
        ttk.Button(w, text=T('Choisir'), command=lambda: ok()).pack(side='bottom', pady=6)
        lb = tk.Listbox(w)
        lb.pack(fill='both', expand=True, padx=6)

        def fill(*_):
            lb.delete(0, 'end')
            shown.clear()
            for lab, v in options:
                if q.get().lower() in lab.lower():
                    shown.append(v)
                    lb.insert('end', lab)

        def ok(*_):
            if lb.curselection():
                res[0] = shown[lb.curselection()[0]]
                w.destroy()
        q.trace_add('write', fill)
        fill()
        lb.bind('<Double-Button-1>', ok)
        w.grab_set()
        win.wait_window(w)
        return res[0]

    # ----- Yo-kai
    ty = ttk.Frame(nb, padding=6)
    nb.add(ty, text=T('Yo-kai'))
    tvy = table(ty, [('nom', T('Yo-kai'), 130, 'w'), ('niv', T('Niveau'), 75, 'center'), ('pv', T('PV actuels'), 95, 'center'), ('pers', T('Personnalité'), 150, 'w'),
                     ('att', T('Atq / Tech / Âme'), 140, 'center'), ('iv', T('Naissance (PV FOR ESP DÉF VIT)'), 225, 'center'),
                     ('med', T('Médaillium'), 100, 'center')])

    def yk_edit(*_):
        sl = sel(tvy, T('un Yo-kai'))
        if sl is None:
            return
        s = st['s']
        y = next(v for v in s.yokai_list() if v['slot'] == sl)
        w = tk.Toplevel(win)
        w.title(T('Modifier %s') % y['name'])
        w.transient(win)
        f = ttk.Frame(w, padding=12)
        f.pack(fill='both', expand=True)
        V = {}

        def spin(r, c, key, val, lo, hi):
            V[key] = tk.StringVar(value=str(val))
            ttk.Spinbox(f, textvariable=V[key], from_=lo, to=hi, width=8).grid(row=r, column=c, padx=4, pady=3)

        for r, (k, lab, v, lo, hi) in enumerate([('level', T('Niveau (1-99)'), y['level'], 1, 99), ('xp', T('XP dans le niveau'), y['xp'], 0, 9999999),
                                                 ('hp', T('PV actuels (1-999)'), y['hp'], 1, 999)]):
            ttk.Label(f, text=lab).grid(row=r, column=0, sticky='w')
            spin(r, 1, k, v, lo, hi)
        words = s.personalities()
        cur = s.personality(sl)
        pers = tk.StringVar(value=cur if cur in words else '')
        first, fi = s.first_words(sl)
        p1 = tk.StringVar(value=first[fi] if fi < len(first) else '')
        ttk.Label(f, text=T('Personnalité')).grid(row=0, column=2, sticky='e', padx=4)
        ttk.Combobox(f, textvariable=p1, values=first, state='readonly', width=12).grid(row=0, column=3, columnspan=2, sticky='w')
        ttk.Label(f, text=T('Le 1er mot dépend de l’espèce : il peut seulement devenir plus sérieux.'), foreground='#555').grid(row=1, column=2, columnspan=5, sticky='w', padx=4)
        ttk.Combobox(f, textvariable=pers, values=words, state='readonly', width=14).grid(row=0, column=5, columnspan=2, sticky='w')
        ttk.Label(f, text=T("Niveaux d'attaque (1-9)")).grid(row=4, column=0, sticky='w')
        for c, (k, lab) in enumerate((('atk', T('Attaque')), ('tech', T('Technique')), ('soul', T('Âmultime')))):
            ttk.Label(f, text=lab).grid(row=3, column=c + 1, pady=(10, 0))
            spin(4, c + 1, k, y[k][0], 1, 9)
        for c, n in enumerate(STATS):
            ttk.Label(f, text=n).grid(row=5, column=c + 1, pady=(10, 0))
        ttk.Label(f, text=T('Valeurs de naissance (0-10)')).grid(row=6, column=0, sticky='w')
        ttk.Label(f, text=T('Points de bonus (0-100)')).grid(row=7, column=0, sticky='w')
        for c in range(5):
            spin(6, c + 1, 'iv%d' % c, s.get_iv(sl)[c], 0, 10)
            spin(7, c + 1, 'ex%d' % c, s.get_extra(sl)[c], 0, 100)
        total = tk.StringVar()
        ttk.Label(f, textvariable=total).grid(row=8, column=0, columnspan=6, sticky='w', pady=(8, 0))
        ttk.Label(f, foreground='#555', justify='left', text=(
            T("Dans le jeu, les valeurs de naissance font toujours 10 au total.\n"
            "Au niveau 99, un point vaut environ +5 de stat (+10 pour les PV) sur les deux lignes."))
            ).grid(row=9, column=0, columnspan=6, sticky='w', pady=4)

        def upd(*_):
            try:
                total.set(T('Total des valeurs de naissance : %d') % sum(int(V['iv%d' % c].get()) for c in range(5)))
            except ValueError:
                total.set(T('Total des valeurs de naissance : -'))
        for c in range(5):
            V['iv%d' % c].trace_add('write', upd)
        upd()

        def setrow(pref, val):
            for c in range(5):
                V['%s%d' % (pref, c)].set(str(val))

        def apply():
            before = bytes(s.p)
            try:
                n = {}
                for k, v in V.items():
                    try:
                        n[k] = int(v.get())
                    except ValueError:
                        raise ValueError(T('« %s » n’est pas un nombre.') % v.get())
                if n['level'] != y['level']:
                    s.set_level(sl, n['level'], reset_xp=n['xp'] == y['xp'])
                if n['xp'] != y['xp']:
                    s.set_xp(sl, n['xp'])
                if n['hp'] != y['hp']:
                    if not 1 <= n['hp'] <= 999:
                        raise ValueError(T('PV hors limites (1-999)'))
                    s.set_hp(sl, n['hp'])
                s.set_levels(sl, **{k: n[k] for k in ('atk', 'tech', 'soul') if n[k] != y[k][0]})
                if p1.get() and first.index(p1.get()) != fi:
                    s.set_first_word(sl, first.index(p1.get()))
                if pers.get() and pers.get() != cur:
                    s.set_personality(sl, words.index(pers.get()) + 1)
                iv, ex = [n['iv%d' % c] for c in range(5)], [n['ex%d' % c] for c in range(5)]
                if iv != s.get_iv(sl):       # inchangé = on n'y touche pas, même hors limites
                    s.set_iv(sl, iv)
                if ex != s.get_extra(sl):
                    s.set_extra(sl, ex)
            except Exception as e:
                s.p[:] = before              # tout ou rien
                messagebox.showerror(T('Modifier'), str(e), parent=w)
                return
            w.destroy()
            if bytes(s.p) != before:
                changed(T('%s modifié') % y['name'])
        b = ttk.Frame(f)
        b.grid(row=10, column=0, columnspan=6, pady=(12, 0), sticky='we')
        ttk.Button(b, text=T('Naissance au maximum'), command=lambda: setrow('iv', 10)).pack(side='left')
        ttk.Button(b, text=T('Bonus à 0'), command=lambda: setrow('ex', 0)).pack(side='left', padx=6)
        ttk.Button(b, text=T('Appliquer'), command=apply).pack(side='right')
        ttk.Button(b, text=T('Annuler'), command=w.destroy).pack(side='right', padx=6)
        w.grab_set()

    def yk_add():
        s = st['s']
        if not s:
            return
        sp = pick(T('Ajouter un Yo-kai'), [(n, k) for k, n in s.species_list()])
        if sp is None:
            return
        lv = simpledialog.askinteger(T('Niveau'), T('Niveau (1-99) :'), initialvalue=1, minvalue=1, maxvalue=99, parent=win)
        if lv and guard(T('Ajout'), lambda: s.add_yokai(sp, lv)):
            changed(T('%s ajouté') % s.yokai_name(sp))

    def yk_del():
        sl = sel(tvy, T('un Yo-kai'))
        if sl is None:
            return
        s = st['s']
        name = s.yokai_name(s.word(sl, 0))
        sp = s.word(sl, 0)
        if messagebox.askyesno(T('Supprimer'), T('Supprimer %s de la boîte ?') % name, parent=win) and guard(T('Suppression'), lambda: s.delete_yokai(sl)):
            if s.in_medallium(sp) and not any(y['species'] == sp for y in s.yokai_list()) and \
                    messagebox.askyesno(T('Médaillium'), T('Retirer aussi %s du Médaillium ?\n(Le jeu, lui, garde les Yo-kai déjà obtenus.)') % name, parent=win):
                s.unregister_medallium(sp)
            changed(T('%s supprimé') % name)

    def yk_medal():
        s = st['s']
        if not s:
            return
        new = [y for y in s.yokai_list() if not s.in_medallium(y['species'])]
        for y in new:
            s.register_medallium(y['species'])
        if new:
            changed(T('%d Yo-kai inscrit(s) au Médaillium') % len(new))
        else:
            status.set(T('Tous les Yo-kai de la boîte sont déjà au Médaillium.'))
    tvy.bind('<Double-1>', lambda e: yk_edit() if tvy.identify_row(e.y) else None)
    by = ttk.Frame(ty)
    by.pack(fill='x', pady=(6, 0))
    for t, c in ((T('Modifier…'), yk_edit), (T('Ajouter…'), yk_add), (T('Supprimer'), yk_del), (T('Inscrire la boîte au Médaillium'), yk_medal)):
        ttk.Button(by, text=t, command=c).pack(side='left', padx=(0, 6))

    # ----- objets
    ti = ttk.Frame(nb, padding=6)
    nb.add(ti, text=T('Inventaire'))
    tvi = table(ti, [('nom', T('Objet'), 380, 'w'), ('cat', T('Catégorie'), 180, 'w'), ('qte', T('Quantité'), 90, 'center')])

    def it_qty(*_):
        sl = sel(tvi, T('un objet'))
        if sl is None:
            return
        s = st['s']
        v = simpledialog.askinteger(T('Quantité'), T('Nouvelle quantité (1-99) :'), initialvalue=s.consumables()[sl]['count'], minvalue=1, maxvalue=99, parent=win)
        if v and guard(T('Quantité'), lambda: s.set_cons_count(sl, v)):
            changed(T('Quantité modifiée'))

    def it_add():
        s = st['s']
        if not s:
            return
        have = {e['key'] for e in s.consumables()}
        opts = sorted(('%s   (%s)' % (v['n'], CATS[v['c']]), k) for k, v in s.items.items() if v['c'] in CATS and k not in have and v['n'] != '?')
        key = pick(T('Ajouter un objet'), opts)
        if key is None:
            return
        v = simpledialog.askinteger(T('Quantité'), T('Quantité (1-99) :'), initialvalue=1, minvalue=1, maxvalue=99, parent=win)
        if v and guard(T('Ajout'), lambda: s.add_cons(key, v)):
            changed(T('%s ajouté') % s.item_name(key))

    def it_del():
        sl = sel(tvi, T('un objet'))
        if sl is None:
            return
        s = st['s']
        name = s.item_name(next(e['key'] for e in s.consumables() if e['slot'] == sl))
        if messagebox.askyesno(T('Supprimer'), T("Supprimer %s de l'inventaire ?") % name, parent=win) and guard(T('Suppression'), lambda: s.remove_cons(sl)):
            changed(T('%s supprimé') % name)
    tvi.bind('<Double-1>', lambda e: it_qty() if tvi.identify_row(e.y) else None)
    bi = ttk.Frame(ti)
    bi.pack(fill='x', pady=(6, 0))
    ttk.Button(bi, text=T('Quantité…'), command=it_qty).pack(side='left', padx=(0, 6))
    ttk.Button(bi, text=T('Ajouter…'), command=it_add).pack(side='left')
    ttk.Button(bi, text=T('Supprimer'), command=it_del).pack(side='left', padx=6)

    # ----- équipements
    te = ttk.Frame(nb, padding=6)
    nb.add(te, text=T('Équipements'))
    tve = table(te, [('nom', T('Équipement'), 460, 'w'), ('qte', T('Quantité'), 90, 'center')])

    def eq_add():
        s = st['s']
        if not s:
            return
        have = {e['key'] for e in s.equipment()}
        key = pick(T('Ajouter un équipement'), sorted((v['n'], k) for k, v in s.items.items() if v['c'] == 'equip' and k not in have and v['n'] != '?'))
        if key is not None and guard(T('Ajout'), lambda: s.add_equip(key)):
            changed(T('%s ajouté') % s.item_name(key))

    def eq_del():
        sl = sel(tve, T('un équipement'))
        if sl is None:
            return
        s = st['s']
        name = s.item_name(s.equipment()[sl]['key'])
        if messagebox.askyesno(T('Supprimer'), T("Supprimer %s ?\nRetire-le d'abord dans le jeu si un Yo-kai le porte.") % name, parent=win) and guard(T('Suppression'), lambda: s.remove_equip(sl)):
            changed(T('%s supprimé') % name)
    be = ttk.Frame(te)
    be.pack(fill='x', pady=(6, 0))
    ttk.Button(be, text=T('Ajouter…'), command=eq_add).pack(side='left')
    ttk.Button(be, text=T('Supprimer'), command=eq_del).pack(side='left', padx=6)

    # ----- objets importants
    tk_ = ttk.Frame(nb, padding=6)
    nb.add(tk_, text=T('Objets importants'))
    tvk = table(tk_, [('nom', T('Objet'), 460, 'w'), ('cle', T('Code'), 120, 'center')])

    def key_add():
        s = st['s']
        if not s:
            return
        have = {e['key'] for e in s.key_items()}
        key = pick(T('Ajouter un objet important'), key_options([(v['n'], k) for k, v in s.items.items() if v['c'] == 'key' and k not in have]))
        if key is not None and messagebox.askyesno(T('Objet important'), T(WARN_ADD) % s.item_name(key), parent=win) and guard(T('Ajout'), lambda: s.add_key_item(key)):
            changed(T('%s ajouté') % s.item_name(key))

    def key_del():
        sl = sel(tvk, T('un objet'))
        if sl is None:
            return
        s = st['s']
        name = s.item_name(next(e['key'] for e in s.key_items() if e['slot'] == sl))
        if messagebox.askyesno(T('Objet important'), T(WARN_DEL) % name, icon='warning', parent=win) and guard(T('Suppression'), lambda: s.remove_key_item(sl)):
            changed(T('%s supprimé') % name)
    bk = ttk.Frame(tk_)
    bk.pack(fill='x', pady=(6, 0))
    ttk.Button(bk, text=T('Ajouter…'), command=key_add).pack(side='left')
    ttk.Button(bk, text=T('Supprimer'), command=key_del).pack(side='left', padx=6)

    # ----- barre
    def refresh():
        s = st['s']
        tvy.delete(*tvy.get_children())
        tvi.delete(*tvi.get_children())
        tve.delete(*tve.get_children())
        tvk.delete(*tvk.get_children())
        if not s:
            return
        for y in s.yokai_list():
            k = y['slot']
            tvy.insert('', 'end', iid=str(k), values=(y['name'], y['level'], y['hp'], s.full_personality(k), '%d / %d / %d' % (y['atk'][0], y['tech'][0], y['soul'][0]),
                                                      '  '.join(map(str, s.get_iv(k))), T('oui') if s.in_medallium(y['species']) else T('non')))
        for e in s.key_items():
            tvk.insert('', 'end', iid=str(e['slot']), values=(s.item_name(e['key']), '0x%08x' % e['key']))
        for e in s.equipment():
            tve.insert('', 'end', iid=str(e['slot']), values=(s.item_name(e['key']), e['count']))
        for e in s.consumables():
            tvi.insert('', 'end', iid=str(e['slot']), values=(s.item_name(e['key']), CATS.get(s.items.get(e['key'], {}).get('c'), '?'), e['count']))

    def load(p):
        def go():
            s = Save1(p, st['lang'])
            st.update(s=s, dirty=False)
            m = s.get_money()
            money.set('%d,%02d' % (m // 100, m % 100))
            refresh()
            status.set(T('Sauvegarde chargée : ') + p)
        guard(T('Ouverture'), go)

    def leave_ok():
        return not st['dirty'] or messagebox.askyesno(T('Modifications'), T('Des modifications ne sont pas enregistrées. Continuer sans enregistrer ?'), parent=win)

    def do_open():
        if leave_ok():
            p = filedialog.askopenfilename(parent=win, filetypes=[(T('Sauvegarde'), '*.yw'), (T('Tous'), '*')])
            if p:
                load(p)

    def do_save():
        s = st['s']
        if not s:
            return

        def go():
            try:
                v = int(round(float(money.get().replace('€', '').replace(' ', '').replace(',', '.')) * 100))
            except ValueError:
                raise ValueError(T('Argent : « %s » n’est pas un montant.') % money.get())
            s.set_money(v)
            s.save()
            st['dirty'] = False
            status.set(T('Enregistré : %s (copie de secours .bak créée à côté).') % s.path)
        guard(T('Enregistrement'), go)

    def do_lang(*_):
        st['lang'] = {v: k for k, v in langs.items()}[lv.get()]
        if st['s']:
            st['s'].set_lang(st['lang'])
            refresh()

    ttk.Button(bar, text=T('Ouvrir…'), command=do_open).pack(side='left')
    ttk.Button(bar, text=T('Enregistrer'), command=do_save).pack(side='left', padx=6)
    if on_launch:
        ttk.Button(bar, text=T("Lancer l'émulateur"), command=on_launch).pack(side='left')
    ttk.Label(bar, text=T('Argent (€) :')).pack(side='left', padx=(18, 4))
    ttk.Entry(bar, textvariable=money, width=12).pack(side='left')
    lv = tk.StringVar(value=langs.get(st['lang'], ''))
    cb = ttk.Combobox(bar, textvariable=lv, values=list(langs.values()), state='readonly', width=18)
    cb.pack(side='right')
    cb.bind('<<ComboboxSelected>>', do_lang)
    ttk.Label(bar, text=T('Langue des noms :')).pack(side='right', padx=4)
    win.protocol('WM_DELETE_WINDOW', lambda: leave_ok() and win.destroy())
    if path:
        load(path)
    win._api = {'st': st, 'edit': yk_edit, 'tvy': tvy, 'tvi': tvi, 'tve': tve, 'nb': nb, 'save': do_save, 'money': money, 'load': load}   # pour les tests
    return win


if __name__ == '__main__':
    set_ui(system_lang())
    open_window(sys.argv[1] if len(sys.argv) > 1 else None).mainloop()
