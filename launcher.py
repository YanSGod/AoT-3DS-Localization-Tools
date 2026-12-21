import catalog
"""Offline launcher. All generated files go to a user-selected project."""
from project_tools import *
import tkinter as tk
from tkinter import filedialog as fd, messagebox, ttk
import threading, webbrowser, sys

def main():
    win=tk.Tk()
    win.title('AoT 3DS   /   Localization Tools')
    win.geometry('850x630')
    win.configure(bg='#121318')
    background='#121318'
    panel=tk.Frame(win,padx=22,pady=18,bg=background)
    panel.pack(fill='both',expand=True)
    panel.columnconfigure(1,weight=1)
    game=tk.StringVar(value='CHAIN')
    project=tk.StringVar()
    status=tk.StringVar(value='Open a project or create one from your own files.  打开工程或从自己的文件创建工程。')
    tk.Label(panel,text='ATTACK ON TITAN    /    3DS',font=('Georgia',20,'bold'),bg=background,fg='#ecc987').grid(row=0,column=0,columnspan=3,sticky='w',pady=8)
    games=ttk.Combobox(panel,values=list(TITLES),state='readonly',textvariable=game,width=12)
    games.grid(row=1,column=0,sticky='ew')
    ttk.Entry(panel,textvariable=project,state='readonly').grid(row=1,column=1,columnspan=2,sticky='ew',padx=8)
    movies=ttk.Combobox(panel,state='readonly')
    movies.grid(row=6,column=0,columnspan=3,sticky='ew',pady=8)
    def refresh(*args):
        try:doc=catalog.active()
        except ValueError:
            movies['values']=[];movies.set('')
            status.set('Invalid index / 索引损坏，请重新导入')
            return
        status.set('Index / 索引  '+doc['version']+'   '+catalog.current()[:10])
        movies['values']=list(catalog.active()['movies'][game.get()])
        if movies['values']:movies.current(0)
        else:movies.set('')
    refresh()
    game.trace_add('write',refresh)
    def choose(raw):
        if not raw:raise InterruptedError
        return Path(raw).resolve()
    def root():
        path=choose(project.get())
        require(read_project(path)[0]==game.get(),'Select the project game')
        return path
    def opened(folder):
        catalog.restore(folder)
        game.set(read_project(folder)[0]);project.set(str(folder))
        status.set('Ready / 已打开  '+str(folder))
    def newdir():
        location=choose(fd.askdirectory(title='Parent folder / 选择父目录'))
        return location/(game.get()+'-'+time.strftime('%Y%m%d-%H%M%S'))
    def task(fn,callback=None):
        for b in buttons:b.state(['disabled'])
        games.configure(state='disabled')
        status.set('Working…  处理中，请稍候')
        def finish(value,error):
            for b in buttons:b.state(['!disabled'])
            games.configure(state='readonly')
            if error:status.set('Stopped / 已停止');messagebox.showerror('Error',error)
            elif callback:callback(value)
            else:status.set('Done / 完成   '+str(value or ''))
        def worker():
            try:
                result=fn();win.after(0,finish,result,None)
            except Exception as e:win.after(0,finish,None,str(e))
        threading.Thread(target=worker).start()
    def create(image):
        direct=catalog.active()['version']=='auto' or messagebox.askyesno('Scan','Scan directly without using the installed index? / 忽略已安装的索引，直接扫描？')
        g=game.get()
        if image:
            src=choose(fd.askopenfilename(title='Decrypted .app / .cxi / .3ds / .cci'))
            dst=newdir()
            task(lambda:unpack(src,dst,g,direct) or dst,opened)
        else:
            base=choose(fd.askdirectory(title='Base RomFS / 本体 RomFS'))
            roots=[base]
            while messagebox.askyesno('Extra folder','Add an update, ExeFS or DLC folder? Last takes priority.\n添加更新、ExeFS 或 DLC 目录？后添加的优先。'):
                roots.insert(0,choose(fd.askdirectory()))
            dst=newdir()
            task(lambda:initialize(dst,g,roots,direct) or dst,opened)
    def launch():
        p=root()
        if not (p/'studio.html').exists():p=p.parent
        webbrowser.open((p/'studio.html').as_uri())
    def build_mod(text):
        p=root();g,roots=read_project(p)
        require(json.loads((p/'project.json').read_bytes()).get('index',catalog.current())==catalog.current(),'Restore the project index or extract a new project / 请恢复原索引或另建工程')
        draft=choose(fd.askopenfilename(title='Script Studio draft JSON')) if text else None
        out=p/('Build-'+time.strftime('%Y%m%d-%H%M%S'))
        task(lambda:build(g,roots,out,draft,p/'edits'))
    def full():
        p=root()
        romfs=choose(fd.askdirectory(initialdir=p,title='Build-… / Title ID / romfs'))
        out=choose(fd.asksaveasfilename(defaultextension='.app',filetypes=[('CXI','*.app'),('CCI','*.3ds')]))
        task(lambda:pack(p,romfs,out) or out)
    def media(mode):
        p=root();key=movies.get()
        if mode=='export':f=choose(fd.asksaveasfilename(defaultextension='.avi'))
        else:f=choose(fd.askopenfilename(title='SRT' if mode=='subtitles' else 'MP4 / AVI / MOFLEX'))
        task(lambda:movie(p,key,mode,f))
    def local():
        req=choose(fd.askopenfilename(title='*-ai.json'))
        out=choose(fd.asksaveasfilename(defaultextension='.json'))
        import ai
        data=json.loads(req.read_text('utf-8-sig'))
        dlg=tk.Toplevel(win)
        dlg.title('AI translation / AI 翻译')
        provider=ttk.Combobox(dlg,values=list(ai.providers),state='readonly')
        provider.current(0)
        provider.pack(fill='x')
        def field(label,value='',mask=''):
            ttk.Label(dlg,text=label).pack(anchor='w')
            entry=ttk.Entry(dlg,width=60,show=mask)
            entry.insert(0,value)
            entry.pack(fill='x')
            return entry
        model=field('Model / 模型',data.get('model',''))
        token=field('API key / 密钥','','*')
        base=field('Custom base URL / 仅兼容接口填写，如 https://example.org/v1')
        review=tk.BooleanVar()
        ttk.Checkbutton(dlg,text='Second review pass / 再复核一次（额外请求）',variable=review).pack()
        def send():
            name=provider.get()
            url,env=ai.endpoint(name,base.get())
            args=(data,out,name,model.get(),token.get(),base.get(),review.get())
            if messagebox.askyesno('AI',f"Send {len(data['rows'])} rows, context and rules to {url.geturl()}?\n将发送原文、上下文和规则。确认继续？",parent=dlg):
                dlg.destroy()
                task(lambda:ai.translate(*args) or out)
        ttk.Button(dlg,text='Continue / 继续',command=lambda:guard(send)).pack()
    def import_index(file=None):
        file=file or choose(fd.askopenfilename(filetypes=[('Index','*.aotindex')]))
        doc=catalog.load(file)
        if doc.get('texts') and messagebox.askyesno('Index','Open included text in a new folder? / 在新目录打开随附的原文？'):
            out=newdir()
            page=catalog.open_texts(file,out)
            webbrowser.open(page.as_uri())
            status.set(str(out))
            return
        if not messagebox.askyesno('Index',doc['version']+'\nActivate index? Re-extract old projects separately.\n启用此索引？已有工程不会被覆盖，更新原文请另建工程。'):return
        catalog.install(file)
        refresh()
    def export_index():
        folder=None
        if messagebox.askyesno('Local copy','Include extracted source text for private use?\n附带日文原文？仅供本地使用，选否只导出索引。'):
            folder=root()
            info=json.loads((folder/'project.json').read_bytes())
            require(info.get('index',catalog.current())==catalog.current(),'Reopen with the matching index')
            if not (folder/'studio.html').exists():folder=folder.parent
        path=choose(fd.asksaveasfilename(defaultextension='.aotindex'))
        catalog.export(path,folder);status.set(str(path))
    def previous():
        path=choose(fd.askopenfilename(initialdir=catalog.STORE,filetypes=[('Index','*.aotindex')]))
        import_index(path)
    def pictures():
        p=root();g=game.get()
        home=p if (p/(g+'.js')).exists() else p.parent
        raw=(home/(g+'.js')).read_text('ascii')
        rows=[r for r in json.loads(raw.split('=',1)[1].strip()[:-1]) if r.get('image')]
        dlg=tk.Toplevel(win);dlg.title('Texture slots / 贴图槽位')
        entry=ttk.Entry(dlg,width=70);entry.pack(fill='x')
        lb=tk.Listbox(dlg,width=80,height=17);lb.pack(fill='both',expand=True)
        def show(*args):
            lb.delete(0,'end')
            for r in rows:
                if entry.get().lower() in r['id'].lower():lb.insert('end',r['id'])
        entry.bind('<KeyRelease>',show);show()
        def edit(write):
            if not lb.curselection():return
            name=lb.get(lb.curselection()[0])
            r=next(x for x in rows if x['id']==name)
            original=home/r['image']
            if write:
                file=choose(fd.askopenfilename(filetypes=[('PNG','*.png')]))
                from PIL import Image
                with Image.open(original) as a,Image.open(file) as b:
                    require(a.size==b.size and b.format=='PNG','Keep the original canvas dimensions')
                out=asset_path(p,name,'.png')
                if out.exists() and not messagebox.askyesno('Replace','Replace staged PNG? / 覆盖已暂存图片？'):return
                shutil.copyfile(file,out)
                status.set(name+'  PNG staged / 已暂存')
            else:
                out=choose(fd.asksaveasfilename(defaultextension='.png'))
                require(not out.exists(),'Choose a new file')
                shutil.copyfile(original,out)
        for label,flag in [('Export PNG / 导出',False),('Import PNG / 导入',True)]:
            ttk.Button(dlg,text=label,command=lambda v=flag:guard(lambda:edit(v))).pack(side='left',padx=6,pady=6)
    def guard(fn):
        try:fn()
        except InterruptedError:pass
        except Exception as ex:messagebox.showerror('Error',str(ex))
    buttons=[]
    for row,items in [(11,[('Import / 导入索引',import_index),('Export / 导出索引',export_index),('History / 历史索引',previous)]),(2,[('Unpack / 解包',lambda:create(True)),('From folders / 从目录提取',lambda:create(False)),('Open / 打开工程',lambda:opened(choose(fd.askdirectory())))]),
        (4,[('Studio / 翻译器',launch),('Textures / 贴图',pictures),('AI translation / AI 翻译',local)]),
        (7,[('Export AVI / 导出视频',lambda:media('export')),('Import video / 导入成片',lambda:media('import')),('Burn SRT / 压制字幕',lambda:media('subtitles'))]),
        (9,[('Build with draft / 含译稿构建',lambda:build_mod(True)),('Media only / 仅贴图与视频',lambda:build_mod(False)),('Pack image / 整包',full)])]:
        for col,(label,func) in enumerate(items):
            b=ttk.Button(panel,text=label,command=lambda cb=func:guard(cb))
            b.grid(row=row,column=col,sticky='ew',padx=4,pady=10,ipady=7)
            buttons.append(b)
    for row,title in [(3,'01    TEXT & ART    /    文字与图像'),(5,'02    MOVIES    /    视频'),(8,'03    BUILD    /    构建')]:
        tk.Label(panel,text=title,bg=background,fg='#efce95',font=('Segoe UI',11,'bold')).grid(row=row,column=0,columnspan=3,sticky='w',pady=8)
    tk.Label(panel,textvariable=status,fg='white',bg=background,wraplength=760).grid(row=10,column=0,columnspan=3,sticky='w')
    if len(sys.argv)==2 and sys.argv[1].lower().endswith('.aotindex'):
        win.after(100,lambda:guard(lambda:import_index(Path(sys.argv[1]))))
    elif len(sys.argv)==2:
        lib=Path(sys.argv[1]).resolve()
        def local_game(event=None):
            path=lib/game.get()
            if (path/'project.json').is_file():opened(path)
        games.bind('<<ComboboxSelected>>',local_game)
        local_game()
    win.mainloop()

if __name__=='__main__':main()
