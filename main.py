"""Chord Lens — offline guitar voicing explorer (Python + Tkinter)."""
import tkinter as tk
from tkinter import ttk
from voicings import NOTES, QUALITIES, TUNING, STRINGS, chord_tones, find_voicings

BG = '#101820'
PANEL = '#182530'
CARD = '#20313e'
FG = '#edf3f5'
MUTED = '#a1b5c2'
ACCENT = '#42d9a3'
BLUE = '#6aa7e8'
LINE = '#3d5260'
FONT = 'TkDefaultFont'

class ChordLens(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title('Chord Lens | Guitar Voicing Explorer')
        self.geometry('1120x830')
        self.minsize(940, 740)
        self.configure(bg=BG)
        self.root_note = tk.StringVar(value='B')
        self.quality = tk.StringVar(value='m7')
        self.span = tk.StringVar(value='3')
        self.root_bass = tk.BooleanVar(value=True)
        self.position = tk.StringVar(value='All positions')
        self.results = ()
        self.selected = None
        self.setup_style()
        self.build()
        self.refresh()

    def setup_style(self):
        s = ttk.Style(self)
        s.theme_use('clam')
        s.configure('TCombobox', fieldbackground=CARD, background=CARD,
                    foreground=FG, arrowcolor=ACCENT, bordercolor=LINE, padding=6)
        s.map('TCombobox', fieldbackground=[('readonly', CARD)], foreground=[('readonly', FG)])
        self.option_add('*TCombobox*Listbox.background', CARD)
        self.option_add('*TCombobox*Listbox.foreground', FG)
        s.configure('Treeview', background=PANEL, fieldbackground=PANEL, foreground=FG,
                    rowheight=29, borderwidth=0, font=(FONT, 10))
        s.configure('Treeview.Heading', background=CARD, foreground=MUTED,
                    relief='flat', font=(FONT, 10, 'bold'), padding=5)
        s.map('Treeview', background=[('selected', '#235747')], foreground=[('selected', FG)])
        s.configure('Vertical.TScrollbar', background=CARD, troughcolor=PANEL, arrowcolor=MUTED)

    def label(self, parent, text, size=11, color=FG, bold=False, bg=None, **kw):
        return tk.Label(parent, text=text, fg=color, bg=bg or parent.cget('bg'),
                        font=(FONT, size, 'bold' if bold else 'normal'), **kw)

    def build(self):
        header = tk.Frame(self, bg=BG)
        header.pack(fill='x', padx=24, pady=(17, 13))
        self.label(header, 'CHORD LENS', 24, ACCENT, True).pack(side='left')
        self.label(header, 'GUITAR VOICING EXPLORER   /   STANDARD TUNING', 10, MUTED).pack(side='right', pady=8)
        controls = tk.Frame(self, bg=PANEL, padx=14, pady=11)
        controls.pack(fill='x', padx=24)
        for label, var, values, width in [
            ('ROOT', self.root_note, NOTES, 5),
            ('CHORD TYPE', self.quality, tuple(QUALITIES), 11),
            ('MAX FRET SPAN', self.span, ('2', '3', '4'), 5),
            ('POSITION FILTER', self.position, ('All positions', 'Open / 1–4', '5–8', '9–12'), 16)]:
            frame = tk.Frame(controls, bg=PANEL)
            frame.pack(side='left', padx=(0, 18))
            self.label(frame, label, 9, MUTED, True).pack(anchor='w')
            combo = ttk.Combobox(frame, textvariable=var, values=values, width=width, state='readonly')
            combo.pack(pady=(4, 0))
            combo.bind('<<ComboboxSelected>>', lambda e: self.refresh())
        tk.Checkbutton(controls, text='Root in bass', variable=self.root_bass, command=self.refresh,
                       bg=PANEL, fg=FG, activebackground=PANEL, activeforeground=FG,
                       selectcolor=CARD, font=(FONT, 11), highlightthickness=0).pack(side='left', padx=2, pady=(15, 0))
        tk.Button(controls, text='EXPLORE', command=self.refresh, bg=ACCENT, fg=BG,
                  activebackground='#7ceac2', relief='flat', font=(FONT, 11, 'bold'),
                  padx=13, pady=6, cursor='hand2').pack(side='right', pady=(13, 0))
        summary = tk.Frame(self, bg=BG)
        summary.pack(fill='x', padx=24, pady=(12, 8))
        self.chord_title = self.label(summary, '', 20, FG, True)
        self.chord_title.pack(side='left', padx=(0, 20))
        self.tones_frame = tk.Frame(summary, bg=BG)
        self.tones_frame.pack(side='left')
        self.label(summary, '● Other chord tones', 10, BLUE).pack(side='right')
        self.label(summary, '● Root', 10, ACCENT).pack(side='right', padx=12)
        board = tk.Frame(self, bg=PANEL, padx=12, pady=9)
        board.pack(fill='x', padx=24)
        self.label(board, '01  /  FRETBOARD MAP', 10, MUTED, True).pack(anchor='w')
        self.board = tk.Canvas(board, height=168, bg=PANEL, highlightthickness=0)
        self.board.pack(fill='x')
        self.board.bind('<Configure>', lambda e: self.draw_board())
        self.status = self.label(self, 'Offline • Standard tuning E A D G B E • Frets 0–12', 9, MUTED)
        self.status.pack(side='bottom', anchor='w', padx=24, pady=(0, 8))
        bottom = tk.Frame(self, bg=BG)
        bottom.pack(fill='both', expand=True, padx=24, pady=(12, 12))
        left = tk.Frame(bottom, bg=PANEL, padx=12, pady=9)
        left.pack(side='left', fill='both', expand=True, padx=(0, 12))
        self.result_title = self.label(left, '02  /  VOICINGS', 10, MUTED, True)
        self.result_title.pack(anchor='w', pady=(0, 7))
        treeframe = tk.Frame(left, bg=PANEL)
        treeframe.pack(fill='both', expand=True)
        columns = ('tab', 'bass', 'span', 'score')
        self.tree = ttk.Treeview(treeframe, columns=columns, show='headings', selectmode='browse')
        for col, title, width in zip(columns, ('Frets (6 → 1)', 'Bass', 'Span', 'Score ↓'), (180, 65, 55, 65)):
            self.tree.heading(col, text=title)
            self.tree.column(col, width=width, minwidth=50, anchor='center', stretch=(col == 'tab'))
        scroll = ttk.Scrollbar(treeframe, orient='vertical', command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll.set)
        self.tree.pack(side='left', fill='both', expand=True)
        scroll.pack(side='right', fill='y')
        self.tree.bind('<<TreeviewSelect>>', self.on_select)
        self.label(left, 'Lower score = simpler estimated fingering. x = mute, 0 = open.', 9, MUTED).pack(anchor='w', pady=(6, 0))
        right = tk.Frame(bottom, bg=PANEL, padx=12, pady=9, width=350)
        right.pack(side='right', fill='both')
        right.pack_propagate(False)
        self.label(right, '03  /  SELECTED SHAPE', 10, MUTED, True).pack(anchor='w')
        self.shape = tk.Canvas(right, bg=PANEL, highlightthickness=0, height=145)
        self.shape.bind('<Configure>', lambda e: self.draw_shape())
        self.shape_info = self.label(right, '', 10, FG, True, wraplength=320)
        tk.Button(right, text='COPY TAB', command=self.copy_tab, bg=CARD, fg=ACCENT,
                  activebackground=LINE, activeforeground=FG, relief='flat', cursor='hand2',
                  font=(FONT, 10, 'bold'), padx=10, pady=5).pack(side='bottom', fill='x')
        self.shape_info.pack(side='bottom', pady=(2, 5))
        self.shape.pack(fill='both', expand=True)

    def refresh(self):
        root, quality = self.root_note.get(), self.quality.get()
        self.tones = chord_tones(root, quality)
        self.chord_title.config(text=root + QUALITIES[quality][0])
        for child in self.tones_frame.winfo_children():
            child.destroy()
        for index, (_, interval, note) in enumerate(self.tones):
            chip = tk.Frame(self.tones_frame, bg=CARD, padx=10, pady=3)
            chip.pack(side='left', padx=(0, 6))
            self.label(chip, note, 13, ACCENT if index == 0 else FG, True).pack()
            self.label(chip, interval, 9, MUTED).pack()
        all_results = find_voicings(root, quality, max_span=int(self.span.get()), root_bass=self.root_bass.get())
        ranges = {'Open / 1–4': (0, 4), '5–8': (5, 8), '9–12': (9, 12)}
        region = ranges.get(self.position.get())
        self.results = tuple(v for v in all_results if region is None or region[0] <= v.position <= region[1])
        self.tree.delete(*self.tree.get_children())
        self.result_title.config(text=f'02  /  VOICINGS     {len(self.results)} MATCHES')
        names = {pc: name for pc, _, name in self.tones}
        for i, v in enumerate(self.results):
            self.tree.insert('', 'end', iid=str(i), values=(v.tab, names[v.bass], v.span, v.score))
        self.selected = self.results[0] if self.results else None
        if self.results:
            self.tree.selection_set('0')
            self.tree.focus('0')
        self.draw_board()
        self.draw_shape()
        self.status.config(text='Offline • Standard tuning E A D G B E • Frets 0–12')

    def on_select(self, event=None):
        selection = self.tree.selection()
        if selection and int(selection[0]) < len(self.results):
            self.selected = self.results[int(selection[0])]
            self.draw_shape()

    def draw_board(self):
        if not hasattr(self, 'tones'):
            return
        c = self.board
        c.delete('all')
        w = max(c.winfo_width(), 850)
        step = (w - 68) / 13
        x0 = 42
        y0, dy = 31, 24
        names = {pc: name for pc, _, name in self.tones}
        root_pc = self.tones[0][0]
        for f in range(13):
            x = x0 + f * step
            c.create_text(x, 11, text=str(f), fill=MUTED, font=(FONT, 9))
            if f:
                c.create_line(x - step/2, y0, x - step/2, y0+5*dy, fill=LINE, width=3 if f == 1 else 1)
        for row, (base, string) in enumerate(zip(reversed(TUNING), reversed(STRINGS))):
            y = y0 + row * dy
            c.create_text(12, y, text=string, fill=MUTED, font=(FONT, 10, 'bold'))
            c.create_line(x0, y, x0 + 12*step + step/2, y, fill=LINE, width=1+row//2)
            for f in range(13):
                pc = (base + f) % 12
                if pc in names:
                    x = x0 + f * step
                    color = ACCENT if pc == root_pc else BLUE
                    c.create_oval(x-10, y-10, x+10, y+10, fill=color, outline='')
                    c.create_text(x, y, text=names[pc], fill=BG, font=(FONT, 8, 'bold'))

    def draw_shape(self):
        c = self.shape
        c.delete('all')
        w = max(c.winfo_width(), 310)
        h = max(c.winfo_height(), 135)
        v = self.selected
        if not v:
            c.create_text(w/2, h/2, text='No matching shape.\nTry a wider span or allow inversions.', fill=MUTED, font=(FONT, 11), justify='center')
            self.shape_info.config(text='No result')
            return
        start = 1 if v.position <= 1 else v.position
        rows = max(4, max(v.frets)-start+1)
        x0, x1 = 62, w-35
        dx = (x1-x0)/5
        top, bottom = 37, h-22
        dy = (bottom-top)/rows
        names = {pc: name for pc, _, name in self.tones}
        for r in range(rows+1):
            y = top+r*dy
            c.create_line(x0, y, x1, y, fill=LINE if r or start != 1 else FG, width=3 if r == 0 and start == 1 else 1)
            if r < rows:
                c.create_text(x0-22, y+dy/2, text=str(start+r), fill=MUTED, font=(FONT, 9))
        for i, (base, f) in enumerate(zip(TUNING, v.frets)):
            x = x0+i*dx
            c.create_line(x, top, x, bottom, fill=LINE, width=1+(5-i)//2)
            c.create_text(x, h-8, text=STRINGS[i], fill=MUTED, font=(FONT, 9))
            if f < 0:
                c.create_text(x, top-15, text='×', fill=MUTED, font=(FONT, 14))
            else:
                pc = (base+f)%12
                y = top-15 if f == 0 else top+(f-start+0.5)*dy
                color = ACCENT if pc == self.tones[0][0] else BLUE
                c.create_oval(x-11, y-11, x+11, y+11, fill=PANEL if f == 0 else color, outline=color, width=2)
                c.create_text(x, y, text=names[pc], fill=color if f == 0 else BG, font=(FONT, 8, 'bold'))
        self.shape_info.config(text=f'{v.tab}   |   Bass: {names[v.bass]}   |   Score: {v.score}')

    def copy_tab(self):
        if self.selected:
            self.clipboard_clear()
            self.clipboard_append(self.chord_title.cget('text') + ': ' + self.selected.tab)
            self.status.config(text='Copied: ' + self.selected.tab)

if __name__ == '__main__':
    ChordLens().mainloop()
