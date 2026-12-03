import os, sys, threading, queue, shutil, zipfile, webbrowser, contextlib
from pathlib import Path
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from dotenv import dotenv_values
import main, dashboard, creator_images

ROOT = Path(sys.executable).resolve().parent if getattr(sys, 'frozen', False) else Path(__file__).resolve().parent
DATA = Path(os.environ.get('LOCALAPPDATA', Path.home())) / 'YouTubeRecap' if getattr(sys, 'frozen', False) else ROOT
DATA.mkdir(parents=True, exist_ok=True)
for module in (main, dashboard, creator_images): module.ROOT = DATA

def import_history(source):
    dest = DATA / 'watch-history.html'
    if source.suffix.lower() == '.zip':
        with zipfile.ZipFile(source) as z:
            matches = [n for n in z.namelist() if n.rsplit('/',1)[-1] == 'watch-history.html']
            if len(matches) != 1: raise ValueError('ZIP must contain exactly one watch-history.html. Export history in HTML format.')
            with z.open(matches[0]) as src, dest.with_suffix('.import').open('wb') as out: shutil.copyfileobj(src,out)
        dest.with_suffix('.import').replace(dest)
    elif source.resolve() != dest.resolve(): shutil.copyfile(source,dest)

class Log:
    def write(self, s): messages.put(s); return len(s)
    def flush(self): pass

def run(source, key):
    old_args = sys.argv[:]
    try:
        with contextlib.redirect_stdout(Log()):
            import_history(Path(source))
            os.environ['YOUTUBE_API_KEY'] = key
            sys.argv = ['main.py']
            main.main()
            try: creator_images.main()
            except (Exception, SystemExit): print('Creator artwork unavailable; continuing with initials.')
            dashboard.main()
        messages.put(('done', str(DATA/'wrapped.html')))
    except (Exception, SystemExit) as e:
        messages.put(('error', str(e).replace(key,'[redacted]') if key else str(e)))
    finally: sys.argv = old_args

def browse():
    p = filedialog.askopenfilename(filetypes=[('Takeout history','*.html *.zip'),('All files','*.*')])
    if p: source.set(p)

def start():
    p, k = source.get().strip(), key.get().strip()
    if not Path(p).is_file() or not k: messagebox.showerror('Setup required','Select your HTML history or ZIP and enter your API key.'); return
    generate.config(state='disabled'); log.delete('1.0','end')
    threading.Thread(target=run,args=(p,k),daemon=True).start()

def poll():
    while not messages.empty():
        m=messages.get()
        if isinstance(m,tuple):
            generate.config(state='normal')
            if m[0]=='done': webbrowser.open(Path(m[1]).as_uri()); messagebox.showinfo('Finished','Your recap is ready.')
            else: messagebox.showerror('Generation failed',m[1])
        else: log.insert('end',m); log.see('end')
    app.after(100,poll)

if __name__=='__main__':
    messages=queue.Queue(); app=tk.Tk(); app.title('YouTubeRecap'); app.geometry('760x540'); app.minsize(580,420)
    frame=ttk.Frame(app,padding=24); frame.pack(fill='both',expand=True)
    ttk.Label(frame,text='YouTubeRecap',font=('Segoe UI',25,'bold')).pack(anchor='w')
    ttk.Label(frame,text='Import your history. Discover your year in video.').pack(anchor='w',pady=(0,18))
    ttk.Button(frame,text='Get Google Takeout history',command=lambda:webbrowser.open('https://takeout.google.com/')).pack(anchor='w')
    source=tk.StringVar(value=str(DATA/'watch-history.html') if (DATA/'watch-history.html').exists() else '')
    row=ttk.Frame(frame); row.pack(fill='x',pady=8); ttk.Entry(row,textvariable=source).pack(side='left',fill='x',expand=True); ttk.Button(row,text='Browse',command=browse).pack(side='right')
    ttk.Button(frame,text='Create YouTube API key',command=lambda:webbrowser.open('https://console.cloud.google.com/')).pack(anchor='w')
    key=tk.StringVar(value=dotenv_values(DATA/'.env').get('YOUTUBE_API_KEY') or '')
    ttk.Entry(frame,textvariable=key,show='*').pack(fill='x',pady=8)
    generate=ttk.Button(frame,text='Generate my recap',command=start); generate.pack(anchor='w',pady=8)
    log=tk.Text(frame,height=10,bg='#171821',fg='#eeeeff',wrap='word'); log.pack(fill='both',expand=True)
    ttk.Label(frame,text='History stays local; video IDs are sent to YouTube for metadata.').pack(anchor='w',pady=8)
    app.after(100,poll); app.mainloop()
