"""Habillage de l'éditeur : couleurs, boutons, onglets, bandeau et icône. Aucun effet sur les sauvegardes."""
import os
import sys
import tkinter as tk
from tkinter import font as tkfont
from tkinter import ttk

from ywi18n import source

DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'theme')
CARD, BLUE, NAVY, YELLOW, WHITE = '#f3f7ff', '#3f6fe0', '#16244f', '#ffe14a', '#ffffff'
STRIPE, LINE = '#e6eeff', '#9db4ea'

# couleur d'un bouton d'après son texte ; tout le reste est violet
ORANGE = ('Enregistrer', 'Appliquer', 'Choisir', 'Synchroniser')
RED = ('Supprimer',)
BLUE_BTN = ('Ouvrir', 'Parcourir', 'Lancer', 'Charger')


def button_style(text):
    text = source(str(text))
    for names, style in ((ORANGE, 'Orange.TButton'), (RED, 'Rouge.TButton'), (BLUE_BTN, 'Bleu.TButton')):
        if text.startswith(names):
            return style
    return 'TButton'


def _img(app, name):
    if name not in app._yw_img:
        app._yw_img[name] = tk.PhotoImage(master=app, file=os.path.join(DIR, name + '.png'))
    return app._yw_img[name]


def apply(win):
    """Prépare le thème une seule fois par application. Renvoie la fenêtre racine."""
    app = win._root()
    if hasattr(app, '_yw_img'):
        return app
    app._yw_img = {}
    fams = {f.lower() for f in tkfont.families(app)}
    body = next((f for f in ('Segoe UI', 'Noto Sans', 'DejaVu Sans') if f.lower() in fams), 'TkDefaultFont')
    app._yw_title = next((f for f in ('Arial Rounded MT Bold', 'Trebuchet MS', 'Verdana', body) if f.lower() in fams), body)
    if body != 'TkDefaultFont':
        for n in ('TkDefaultFont', 'TkTextFont', 'TkMenuFont', 'TkHeadingFont'):
            tkfont.nametofont(n, root=app).configure(family=body, size=10)
    bold = (body, 10, 'bold')
    _icon(app)

    st = ttk.Style(app)
    st.theme_use('clam')
    st.configure('.', background=CARD, foreground=NAVY, bordercolor=LINE, lightcolor=CARD, darkcolor=CARD,
                 troughcolor='#d5e0fb', focuscolor=CARD, selectbackground=BLUE, selectforeground=WHITE)
    st.configure('Card.TFrame', background=CARD, bordercolor=NAVY, borderwidth=2, relief='solid')
    st.configure('Bar.TFrame', background=BLUE)
    st.configure('Status.TLabel', background=NAVY, foreground=WHITE, padding=(12, 5))

    for prefix, col in (('', 'violet'), ('Orange.', 'orange'), ('Rouge.', 'rouge'), ('Bleu.', 'bleu')):
        el = 'yw_%s' % col
        st.element_create(el, 'image', _img(app, 'b_' + col), ('disabled', _img(app, 'b_off')), ('pressed', _img(app, 'b_%s_p' % col)),
                          ('active', _img(app, 'b_%s_h' % col)), border=(16, 13), padding=(4, 3), sticky='nsew')
        st.layout(prefix + 'TButton', [(el, {'sticky': 'nsew', 'children': [('Button.padding', {'sticky': 'nsew', 'children': [('Button.label', {'sticky': 'nsew'})]})]})])
        st.configure(prefix + 'TButton', foreground=WHITE, font=bold, padding=(9, 2), anchor='center', background=CARD, width=0)
        st.configure('Bar.' + prefix + 'TButton', background=BLUE)
        st.map(prefix + 'TButton', foreground=[('disabled', '#7b8299')], background=[])

    st.element_create('yw_tab', 'image', _img(app, 't_off'), ('selected', _img(app, 't_on')), ('active', _img(app, 't_h')),
                      border=(14, 13, 14, 4), padding=(4, 3), sticky='nsew')
    st.layout('TNotebook.Tab', [('yw_tab', {'sticky': 'nsew', 'children': [('Notebook.padding', {'sticky': 'nsew', 'children': [('Notebook.label', {'sticky': ''})]})]})])
    st.configure('TNotebook', background=BLUE, bordercolor=NAVY, lightcolor=CARD, darkcolor=CARD, tabmargins=(8, 6, 8, 0))
    st.configure('TNotebook.Tab', font=bold, foreground=WHITE, padding=(9, 3), background=BLUE)
    st.map('TNotebook.Tab', foreground=[('selected', NAVY), ('active', NAVY)], background=[], padding=[], expand=[])

    st.configure('Treeview', background=WHITE, fieldbackground=WHITE, foreground=NAVY, rowheight=27, bordercolor=LINE)
    st.map('Treeview', background=[('selected', YELLOW)], foreground=[('selected', NAVY)])
    st.configure('Treeview.Heading', background='#ffc933', foreground='#3a2600', font=bold, relief='flat', padding=(6, 5),
                 bordercolor='#d99a00', lightcolor='#ffe28a', darkcolor='#ffc933')
    st.map('Treeview.Heading', background=[('active', '#ffd95f')])
    for w in ('TEntry', 'TCombobox', 'TSpinbox'):
        st.configure(w, fieldbackground=WHITE, foreground=NAVY, bordercolor=LINE, lightcolor=WHITE, darkcolor=WHITE, padding=4,
                     background='#a987ec', arrowcolor=NAVY, insertcolor=NAVY)
        st.map(w, bordercolor=[('focus', '#f58410')], fieldbackground=[('disabled', '#e3e7f2'), ('readonly', WHITE)],
               foreground=[('disabled', '#7b8299'), ('readonly', NAVY)], selectbackground=[('readonly', WHITE)], selectforeground=[('readonly', NAVY)])
    for o in ('Vertical', 'Horizontal'):
        st.configure(o + '.TScale', background='#a987ec', troughcolor='#d5e0fb', bordercolor=LINE, lightcolor='#c9b2f6', darkcolor='#8450d6')
        st.configure(o + '.TProgressbar', background='#f58410', troughcolor='#d5e0fb', bordercolor=LINE, lightcolor='#ffb648', darkcolor='#f58410')
        st.configure(o + '.TScrollbar', background='#a987ec', bordercolor='#d5e0fb', arrowcolor=NAVY, lightcolor='#c9b2f6', darkcolor='#8450d6')
        st.map(o + '.TScrollbar', background=[('disabled', '#d5e0fb'), ('active', '#bfa2f5')])

    for k, v in (('*Toplevel.background', CARD), ('*Listbox.background', WHITE), ('*Listbox.foreground', NAVY), ('*Listbox.selectBackground', YELLOW),
                 ('*Listbox.selectForeground', NAVY), ('*Listbox.highlightThickness', 1), ('*Listbox.highlightBackground', LINE),
                 ('*Listbox.highlightColor', '#f58410'), ('*Listbox.relief', 'flat'), ('*Listbox.borderWidth', 0), ('*Listbox.activeStyle', 'none'),
                 ('*Listbox.font', 'TkDefaultFont'), ('*Scale.background', '#a987ec'), ('*Scale.activeBackground', '#bfa2f5'),
                 ('*Scale.troughColor', '#d5e0fb'), ('*Scale.highlightThickness', 0)):
        app.option_add(k, v)

    def colour(e):
        try:
            if str(e.widget.cget('style')) == '':
                bar = 'Bar.' if str(e.widget.master.cget('style')) == 'Bar.TFrame' else ''      # coins de la couleur du fond
                e.widget.configure(style=bar + button_style(e.widget.cget('text')))
        except (tk.TclError, AttributeError):
            pass
    app.bind_class('TButton', '<Map>', colour, add='+')
    return app


def _icon(app):
    try:
        app.iconphoto(True, _img(app, 'icon'), _img(app, 'icon_64'))
        if sys.platform == 'win32':
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID('YKWHex.SaveEditor')   # icône propre dans la barre des tâches
            app.iconbitmap(default=os.path.join(DIR, 'icon.ico'))
    except Exception:
        pass                                    # l'icône n'est jamais bloquante


def window(win, title, subtitle=''):
    """Fond étoilé et bandeau de titre. À appeler avant de créer le reste de la fenêtre."""
    app = apply(win)
    win.configure(background=BLUE)
    back = tk.Label(win, image=_img(app, 'fond'), borderwidth=0, background=BLUE, anchor='nw')
    back.place(x=0, y=0, relwidth=1, relheight=1)
    c = tk.Canvas(win, height=76, highlightthickness=0, borderwidth=0, background='#d9303a')
    c.pack(fill='x')
    c.create_image(0, 0, image=_img(app, 'header'), anchor='nw')
    c.create_image(46, 37, image=_img(app, 'icon_64'))
    f = tkfont.Font(root=app, family=app._yw_title, size=17, weight='bold')
    w = f.measure(title) + 52
    im = _img(app, 'titre')                     # pastille jaune étirée au texte : bord gauche, milieu, bord droit
    mid = tk.PhotoImage(master=app)
    app.tk.call(mid, 'copy', im, '-from', 25, 0, 26, 48, '-to', 0, 0, max(w - 50, 1), 48)
    left, right = tk.PhotoImage(master=app), tk.PhotoImage(master=app)
    app.tk.call(left, 'copy', im, '-from', 0, 0, 25, 48)
    app.tk.call(right, 'copy', im, '-from', 35, 0, 60, 48)
    c._keep = (mid, left, right)
    c.create_image(92, 14, image=left, anchor='nw')
    c.create_image(117, 14, image=mid, anchor='nw')
    c.create_image(92 + w - 25, 14, image=right, anchor='nw')
    c.create_text(92 + w // 2, 38, text=title, font=f, fill='#3a2600')
    sub = c.create_text(0, 38, text=subtitle, font=(app._yw_title, 12, 'bold'), fill=WHITE, anchor='e')
    c.bind('<Configure>', lambda e: c.coords(sub, e.width - 20, 38))
    line = tk.Frame(win, height=4, background=NAVY)
    line.pack(fill='x')
    win._subtitle = lambda s: c.itemconfigure(sub, text=s)


def stripes(tv, scrollbar=False):
    """Une ligne sur deux teintée ; barre de défilement facultative."""
    if scrollbar:
        sb = ttk.Scrollbar(tv, command=tv.yview)
        tv.configure(yscrollcommand=sb.set)
        sb.place(relx=1, rely=0, relheight=1, anchor='ne')
    tv.tag_configure('raye', background=STRIPE)
    raw = tv.insert

    def insert(parent, index, iid=None, **kw):
        if len(tv.get_children(parent)) % 2:
            kw['tags'] = tuple(kw.get('tags', ())) + ('raye',)
        return raw(parent, index, iid, **kw)
    tv.insert = insert
    return tv
