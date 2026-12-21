"""Native Windows workspace for AoT 3DS."""
import os,sys,json,time,threading,tempfile,shutil,csv,collections
from pathlib import Path
import tkinter as tk
from tkinter import ttk,messagebox as msg,filedialog as fd
from tkinterdnd2 import TkinterDnD,DND_FILES
from PIL import Image,ImageTk
import catalog,project_tools as ops,ai

HOME=Path(os.environ.get('LOCALAPPDATA',Path.home()))/'AoT3DSStudio'
HOME.mkdir(parents=True,exist_ok=True)
catalog.STORE=HOME/'indexes'
CFG=HOME/'preferences.json'
C='#272422'; DARK='#151416'; PAPER='#f3efe6'; GOLD='#e2ba73'; MUTED='#a7b7bc'
names={'CHAIN':'人类最后之翼 CHAIN','MNZ':'未来的坐标','JFS':'死地逃生'}
kinds={'all':'全部条目','story':'剧情对话','system':'系统与对话','credits':'片尾','texture':'贴图与立绘','program':'程序文本','album':'特典','dlc':'追加内容','extra':'补充文本','events':'事件标识','fragments':'其他短串'}
def save(path,data):
    with tempfile.NamedTemporaryFile('w',encoding='utf8',dir=path.parent,delete=False) as f:
        json.dump(data,f,ensure_ascii=False)
    Path(f.name).replace(path)
def choose(s):
    if not s:raise InterruptedError()
    return Path(s).resolve()
def panel(parent,bg=PAPER,**kw):
    return tk.Frame(parent,bg=bg,**kw)
def label(p,s,size=10,color=C,bold=False,**kw):
    a=tk.Label(p,text=s,bg=p['bg'],fg=color,font=('Microsoft YaHei UI',size,'bold' if bold else 'normal'),anchor='w',**kw)
    if bold and size>=11 and not kw:
        pic=lettering(s,round(size*1.45),820,color,False)
        if pic:a.configure(image=pic);a.pic=pic
    a.pack(fill='x',pady=4)
    return a
def button(p,s,fn,primary=False,vertical=False):
    b=tk.Button(p,text=s,command=fn,relief='flat',bd=0,cursor='hand2',padx=12,pady=7,anchor='w' if vertical else 'center',
        bg=GOLD if primary else '#2a3c46' if p['bg'] in (C,DARK) else '#e3e6e2',fg=DARK if primary or p['bg'] not in (C,DARK) else 'white',activebackground='#dbb475')
    if primary and hasattr(p.winfo_toplevel(),'theme_id'):
        from tkinter.font import Font
        f=Font(font=('Microsoft YaHei UI',10,'bold'))
        g=p.winfo_toplevel().theme_id
        b.tile=texture(skin(g)[2],(max(105,f.measure(s)+30),39))
        b.configure(image=b.tile,compound='center',padx=0,pady=0,bg='#231c19' if g!='CHAIN' else PAPER,fg='#332217' if g=='CHAIN' else '#ffdd9d',font=f,activeforeground='#ffd898' if g!='CHAIN' else '#5e160a',activebackground='#352623')
    b.pack(side='top' if vertical else 'left',fill='x',padx=3,pady=4)
    return b
def line(p):
    a=panel(p,p['bg']);a.pack(fill='x',pady=4);return a


SKINS=ops.HERE/'skins'
def art(name,rect=None):
    with Image.open(SKINS/(name+'.png')) as f:
        im=f.convert('RGBA')
        return im.crop(rect) if rect else im
def texture(img,size):
    return ImageTk.PhotoImage(img.resize(size,Image.Resampling.LANCZOS))
def skin(g):
    if g=='CHAIN':
        paper=Image.new('RGBA',(320,218))
        paper.paste(art('left',(0,0,256,218)))
        paper.paste(art('right',(0,0,64,218)),(256,0))
        return paper,art('CHAINname_entry_bottom_1',(0,5,87,40)),art('CHAINoption_bottom_list_15',(0,0,227,39))
    if g=='MNZ':
        return art('MNZ20_0'),art('MNZ28_1',(340,0,512,107)),art('MNZ28_1',(0,0,181,82))
    return art('JFS41',(0,0,320,240)),art('JFS229',(0,0,320,70)),art('JFS229',(0,0,320,70))
from functools import lru_cache
from PIL import ImageDraw,ImageFont

@lru_cache(128)
def lettering(text,px,weight,color,shadow):
    fonts=Path(os.getenv('WINDIR','C:/Windows'))/'Fonts'
    for filename in ('NotoSerifSC-VF.ttf','simsun.ttc','msyhbd.ttc','meiryo.ttc'):
        if (fonts/filename).is_file():break
    else:return None
    font=ImageFont.truetype(str(fonts/filename),px*3)
    if filename.startswith('Noto'):font.set_variation_by_axes([weight])
    x,y,w,h=font.getbbox(text)
    im=Image.new('RGBA',(w-x+18,h-y+18))
    pen=ImageDraw.Draw(im)
    stroke=0 if filename.startswith('Noto') else 1
    if shadow:pen.text((9-x,11-y),text,font=font,fill='#16120f',stroke_width=4)
    pen.text((9-x,8-y),text,font=font,fill=color,stroke_width=stroke)
    return texture(im,(im.width//3,im.height//3))

def ink(canvas,x,y,s,px,weight,color,anchor='center',shadow=True):
    pic=lettering(s,px,weight,color,shadow)
    if pic:
        canvas.create_image(x,y,anchor=anchor,image=pic)
        canvas.ink_refs.append(pic)
    else:canvas.create_text(x,y,text=s,anchor=anchor,font=('Microsoft YaHei UI',-px,'bold'),fill=color)

def ribbon(parent,g,title,home=False):
    bg=art({'CHAIN':'chain','MNZ':'coordinates','JFS':'jfs'}[g])
    height=175 if home else 86
    cv=tk.Canvas(parent,height=height,bg='#161615',highlightthickness=0,bd=0,width=20)
    cv.pack(fill='x',pady=(0,10))
    def draw(e):
        w=e.width
        if w<10:return
        cv.delete('all')
        if home:
            im=bg.resize((w,max(height,round(w*368/1440))),Image.Resampling.LANCZOS)
            top=0 if g=='CHAIN' else (im.height-height)//2
            im=im.crop((0,top,w,top+height))
        else:
            im=Image.new('RGBA',(w,height),'#17191a')
            im.paste(bg.crop((0,0,260,368)).resize((w,height)))
            im.paste(bg.resize((360,92)),(w-360,0))
        cv.pic=ImageTk.PhotoImage(im)
        cv.create_image(0,0,image=cv.pic,anchor='nw')
        cv.ink_refs=[]
        ink(cv,22,height//2-12,title,29,875,'#fff9eb','w')
        cv.create_text(23,height//2+19,anchor='w',text=names[g] if home else 'A T T A C K   O N   T I T A N     /     3 D S',font=('Microsoft YaHei UI',10),fill='#ecd19e')
    cv.bind('<Configure>',draw)
    return cv

class Studio:
    def __init__(self,w):
        self.w=w
        w.tk.call('tk','scaling',min(float(w.tk.call('tk','scaling')),1.4))
        w.title('AoT 3DS   /   Localization Studio')
        w.option_add('*Font','{Microsoft YaHei UI} 10')
        w.geometry('1190x760');w.minsize(990,670)
        w.report_callback_exception=self.error
        self.cfg=json.loads(CFG.read_bytes()) if CFG.exists() else {}
        self.path=self.row=self.timer=None
        self.busy=False
        self.env=os.environ['PATH']
        self.paths()
        self.game=tk.StringVar(value='CHAIN')
        self.nav=panel(w,DARK,width=222,padx=9,pady=14)
        self.nav.pack(side='left',fill='y');self.nav.pack_propagate(False)
        self.brand=tk.Canvas(self.nav,width=204,height=122,bg=DARK,highlightthickness=0)
        self.brand.pack(fill='x')
        self.title=label(self.nav,'未打开工程',10,'#f3dbb5',True,wraplength=194)
        self.links=[]
        self.board=tk.Canvas(self.nav,width=204,height=322,bg=DARK,highlightthickness=0)
        self.board.pack(fill='x',pady=7)
        for title,fn in [('工程首页',self.home),('文本翻译',self.editor),('贴图与立绘',lambda:self.editor(True)),('视频与字幕',self.video),('构建与打包',self.build),('索引与设置',self.settings)]:
            self.links.append((title,fn))
        self.board.bind('<Motion>',self.hover)
        self.board.bind('<Leave>',lambda e:self.paint())
        self.board.bind('<ButtonRelease-1>',self.click)
        self.progress=ttk.Progressbar(self.nav,mode='indeterminate')
        self.meter=label(self.nav,'',9,GOLD)
        self.status=tk.StringVar(value='准备就绪')
        tk.Label(self.nav,textvariable=self.status,bg=DARK,fg=MUTED,justify='left',wraplength=176).pack(side='bottom',pady=14)
        self.stage=panel(w,padx=18,pady=12);self.stage.pack(fill='both',expand=True)
        w.protocol('WM_DELETE_WINDOW',self.close)
        w.bind('<Control-s>',lambda e:self.flush())
        w.drop_target_register(DND_FILES)
        w.dnd_bind('<<Drop>>',lambda e:self.drop(Path(w.tk.splitlist(e.data)[0])))
        self.home()
    def paths(self):
        os.environ['PATH']=os.pathsep.join([*self.cfg.get('tools',[]),self.env])
    def error(self,typ,e,tb):
        if typ!=InterruptedError:msg.showerror('操作未完成',str(e) or typ.__name__)
    def close(self):
        if not self.busy:self.flush();self.w.destroy()
    def page(self,i,title):
        self.flush()
        self.row=None
        self.meter.configure(text='')
        for x in self.stage.winfo_children():x.destroy()
        self.section=i
        self.menu(self.game.get())
        self.title.configure(text='示例工程' if self.path and getattr(self,'example',False) else names[self.game.get()] if self.path else '未打开工程')
        if i:ribbon(self.stage,self.game.get(),title)
    def menu(self,g):
        self.w.theme_id=self.theme=g
        bg,idle,active=skin(g)
        self.sheet=texture(bg,(204,322))
        self.idle=texture(idle,(181,41))
        self.active=texture(active,(181,41))
        self.arrow=texture(art('arrow',(7,11,28,54)),(12,22)) if g=='CHAIN' else None
        self.brand.delete('all')
        self.mark=texture(art({'CHAIN':'CHAINcmn_top_bg_f_5','MNZ':'MNZ20_0','JFS':'JFS41'}[g],(0,0,320,240) if g=='JFS' else None),(204,122))
        self.brand.create_image(0,0,image=self.mark,anchor='nw')
        self.brand.ink_refs=[]
        ink(self.brand,102,48,'進撃の巨人',31,875,'#fff6e7')
        self.brand.create_text(102,83,text='3 D S    /    翻 译 工 程',font=('Microsoft YaHei UI',10,'bold'),fill='#edc989')
        self.paint()
    def allowed(self,j):
        return j in (0,5) or (self.path and (not self.example or j==1))
    def hover(self,e):
        j=(e.y-18)//48
        ok=0<=j<6 and self.allowed(j)
        self.board.config(cursor='hand2' if ok else '')
        self.paint(j if ok else -1)
    def click(self,e):
        j=(e.y-18)//48
        if 0<=j<6 and self.allowed(j):self.links[j][1]()
    def paint(self,hover=-1):
        cv=self.board
        cv.ink_refs=[]
        cv.delete('all')
        cv.create_image(0,0,image=self.sheet,anchor='nw')
        for j,(title,fn) in enumerate(self.links):
            on=self.section==j or hover==j
            y=40+j*48
            cv.create_image(102,y,image=self.active if on else self.idle)
            color=('#32200e' if self.theme=='CHAIN' else '#ffcb80') if on else '#fff4df' if self.allowed(j) else '#b19f8a'
            if on and self.arrow:cv.create_image(29,y,image=self.arrow)
            ink(cv,102,y,title,18,770,color,shadow=not (on and self.theme=='CHAIN'))
            if on and not self.arrow:cv.create_text(31,y,text='◆',fill=color)

    def task(self,fn,done):
        if self.busy:return
        self.flush();self.busy=True;self.progress.pack(side='bottom',fill='x');self.progress.start()
        self.status.set('处理中，请稍候…')
        self.w.attributes('-disabled',True)
        def finish(value,err):
            self.busy=False;self.progress.stop();self.progress.pack_forget();self.w.attributes('-disabled',False)
            self.status.set('已完成' if not err else '操作未完成')
            if err:self.error(type(err),err,None)
            else:done(value)
        def worker():
            try:v=fn()
            except Exception as exc:self.w.after(0,finish,None,exc)
            else:self.w.after(0,finish,v,None)
        threading.Thread(target=worker).start()
    def home(self):
        self.page(0,'工程首页')
        self.hero=ribbon(self.stage,self.game.get(),'创建翻译工程',True)
        self.cards=line(self.stage)
        self.tabs=[]
        for j,g in enumerate(names):
            def pick(g=g):
                self.select.current(list(names).index(g))
                self.hero.destroy()
                self.hero=ribbon(self.stage,g,'创建翻译工程',True)
                self.hero.pack_configure(before=self.cards)
                self.menu(g)
                self.start.tile=texture(skin(g)[2],(174,39))
                self.start.configure(image=self.start.tile,bg='#231c19' if g!='CHAIN' else PAPER,fg='#332217' if g=='CHAIN' else '#ffdd9d')
                for k,b in enumerate(self.tabs):b.configure(bg=GOLD if k==list(names).index(g) else '#e3e0da')
            b=button(self.cards,names[g],pick)
            b.configure(bg=GOLD if g==self.game.get() else '#e3e0da')
            b.pack_configure(expand=True)
            self.tabs.append(b)
        label(self.stage,'先选择日版作品，再从解包目录或已解密镜像提取。无需下载索引。')
        bar=line(self.stage)
        self.select=ttk.Combobox(bar,values=list(names.values()),width=22,state='readonly')
        self.select.current(list(names).index(self.game.get()))
        self.start=button(bar,'从 RomFS 目录提取',lambda:self.create(False),True)
        button(bar,'解包镜像',lambda:self.create(True))
        button(bar,'打开已有工程',lambda:self.open(choose(fd.askdirectory())))
        label(self.stage,'最近工程',12,C,True)
        if not self.cfg.get('recent'):
            tip=panel(self.stage,'white',padx=12,pady=6);tip.pack(fill='x',pady=4)
            label(tip,'第一次使用？用 3 条示例练习翻译、保存和导出，无需准备游戏文件。',10)
            button(line(tip),'打开示例工程',self.demo)
        for p in self.cfg.get('recent',[])[:3]:
            button(self.stage,'↗    '+p,lambda v=p:self.open(Path(v)),vertical=True)
        label(self.stage,'也可以拖入工程文件夹、project.json 或 .aotindex。外部工具可在「索引与设置」中配置。',9,'#506871')
    def demo(self):
        p=HOME/'Example'
        p.mkdir(exist_ok=True)
        save(p/'project.json',dict(game='CHAIN',roots=[],demo=True))
        rows=[dict(id='demo:'+str(i),src=s,kind='system') for i,s in enumerate(['新しい旅を始めますか？','地図を開く','目的地まであと %d メートル。'])]
        (p/'CHAIN.js').write_text('window.library.CHAIN='+json.dumps(rows)+';',encoding='ascii')
        self.open(p)
    def drop(self,f):
        if self.busy:return
        if f.suffix.lower()=='.aotindex':self.install(f)
        else:self.open(f.parent if f.is_file() else f)
    def create(self,image):
        g=list(names)[self.select.current()]
        if image:
            if not shutil.which('3dstool'):self.settings();return msg.showinfo('解包镜像','请先添加 3dstool.exe 所在目录。已有 RomFS 可直接提取。')
            src=choose(fd.askopenfilename(filetypes=[('3DS','*.app *.cxi *.3ds *.cci')]))
        else:
            src=[choose(fd.askdirectory(title='本体 RomFS'))]
            while msg.askyesno('补充文件','是否添加更新、ExeFS 或 DLC 目录？后添加的目录优先。'):
                src.insert(0,choose(fd.askdirectory()))
        dest=choose(fd.askdirectory(title='工程保存位置，将自动创建子文件夹'))/(g+time.strftime('-%Y%m%d-%H%M%S'))
        direct=catalog.active()['version']=='auto' or not msg.askyesno('索引','使用已安装的补充索引？选否直接扫描。')
        def create_project():
            if image:ops.unpack(src,dest,g,direct)
            else:ops.initialize(dest,g,src,direct)
            shutil.copyfile(catalog.STORE/(catalog.current()+'.aotindex'),dest/'project.aotindex')
        self.task(create_project,lambda _:self.open(dest))
    def open(self,p):
        self.flush()
        ops.require((p/'project.json').is_file(),'请选择包含 project.json 的工程目录。若手中是 RomFS，请使用「从 RomFS 目录提取」。')
        g,roots=ops.read_project(p)
        base=p if (p/(g+'.js')).exists() else p.parent
        rows=json.loads((base/(g+'.js')).read_text('ascii').split('=',1)[1].strip().removesuffix(';'))
        draft=p/'studio-draft.json'
        edits={r['id']:r for r in json.loads(draft.read_bytes())} if draft.exists() else {}
        info=json.loads((p/'project.json').read_bytes())
        demo=info.get('demo',False)
        token=info.get('index')
        if not demo and token and token!=catalog.current():
            import hashlib
            for f in [p/'project.aotindex',ops.HERE/'indexes'/(token+'.aotindex'),Path(sys.executable).parent/'indexes'/(token+'.aotindex')]:
                if f.is_file() and hashlib.sha256(f.read_bytes()).hexdigest()==token:
                    catalog.install(f);break
        if not demo:
            if token and not (catalog.STORE/(token+'.aotindex')).exists():
                if not msg.askyesno('恢复索引','缺少此工程的索引。是否选择对应的 .aotindex 文件？'):return
                index=choose(fd.askopenfilename(filetypes=[('索引','*.aotindex')]))
                ops.require(hashlib.sha256(index.read_bytes()).hexdigest()==token,'索引不匹配')
                catalog.install(index)
            catalog.restore(p)
        self.example=demo
        self.path=p;self.base=base;self.roots=roots;self.game.set(g);self.draft=draft;self.edits=edits
        self.rows=[r for r in rows if r.get('image') or r['src'].strip()]
        self.byid={r['id']:r for r in self.rows}
        if not demo:self.cfg['recent']=[str(p)]+[v for v in self.cfg.get('recent',[]) if v!=str(p)][:3]
        save(CFG,self.cfg)
        self.status.set('工程已打开\n'+p.name);self.editor()
    def flush(self):
        if self.timer:
            self.w.after_cancel(self.timer)
            save(self.draft,list(self.edits.values()))
            self.timer=None;self.updateMeter();self.status.set('译稿已自动保存\n'+time.strftime('%H:%M:%S'))
    def change(self,*args):
        if self.row is None:return
        r=self.row
        self.edits[r['id']]=dict(game=self.game.get(),id=r['id'],src=self.src.get('1.0','end-1c') if r.get('image') else r['src'],dst=self.dst.get('1.0','end-1c'),transcribed=bool(r.get('image')))
        if self.timer:self.w.after_cancel(self.timer)
        self.timer=self.w.after(500,self.flush)
        self.status.set('保存中…')
    def editor(self,art=False):
        self.page(2 if art else 1,'贴图与立绘' if art else '文本翻译')
        bar=line(self.stage)
        button(bar,'导入译稿',self.importfile)
        button(bar,'导出译稿',self.export)
        button(bar,'AI 翻译',self.translate,True)
        if (self.base/'studio.html').exists():button(bar,'批量复核 · 网页版',self.browser)
        self.count=tk.StringVar()
        tk.Label(bar,textvariable=self.count,fg='#46636a',bg=PAPER).pack(side='right')
        main=panel(self.stage);main.pack(fill='both',expand=True,pady=6)
        left=panel(main,'#e5dfd2',width=300,padx=10,pady=8);left.pack(side='left',fill='y');left.pack_propagate(False)
        kinds0={r['kind'] for r in self.rows if not r.get('image')}
        opts=['texture'] if art else ['all']+[k for k in kinds if k in kinds0]
        top=line(left)
        cat=ttk.Combobox(top,values=[kinds[k] for k in opts],state='readonly',width=13);cat.current(0);cat.pack(side='left')
        pending=tk.BooleanVar()
        tk.Checkbutton(top,text='仅未译',variable=pending,bg=left['bg'],command=lambda:search()).pack(side='right')
        label(left,'搜索原文、译文或编号',9,'#475e65')
        query=ttk.Entry(left);query.pack(fill='x',pady=3)
        scroll=ttk.Scrollbar(left);scroll.pack(side='right',fill='y')
        lb=tk.Listbox(left,yscrollcommand=scroll.set,exportselection=False,activestyle='none',relief='flat',bg='white',fg=C,selectbackground={'CHAIN':'#755331','MNZ':'#6e3822','JFS':'#621419'}[self.game.get()],selectforeground='white',highlightthickness=0,font=('Microsoft YaHei UI',11))
        lb.pack(fill='both',expand=True);scroll.config(command=lb.yview)
        right=panel(main,padx=16);right.pack(fill='both',expand=True)
        self.ident=label(right,'',9,'#56646a',wraplength=470)
        if art:
            preview=tk.Label(right,bg=C,bd=0)
            preview.pack(fill='x')
            buttons=line(right)
            button(buttons,'导出 PNG',lambda:self.picture(False))
            button(buttons,'替换 PNG',lambda:self.picture(True),True)
        label(right,'日文原图转录' if art else '日文原文',11,C,True)
        def field(n):
            t=tk.Text(right,height=n,width=12,wrap='char',relief='flat',font=('Microsoft YaHei UI',12),padx=12,pady=9,undo=True,fg=C,highlightthickness=1,highlightbackground='#c5b597',highlightcolor='#ae8035')
            t.pack(fill='both',expand=True);return t
        self.src=field(1 if art else 3)
        label(right,'译文',11,C,True)
        self.dst=field(2 if art else 4)
        controls=line(right)
        button(controls,'上一条',lambda:step(-1))
        button(controls,'下一条   Ctrl + Enter',lambda:step(1),True)
        label(right,'修改自动保存到当前工程。Ctrl + S 立即保存。',9,'#506871')
        def changed(e):
            if e.widget.edit_modified():e.widget.edit_modified(False);self.change()
        self.dst.bind('<<Modified>>',changed)
        if art:self.src.bind('<<Modified>>',changed)
        def meter():
            total=len(self.view)
            done=sum(bool(self.edits.get(r['id'],{}).get('dst','').strip()) for r in self.view)
            self.meter.configure(text=f'当前列表    {done:,} / {total:,} 已译')
        self.updateMeter=meter
        def show(i):
            self.row=None
            r=self.view[i] if self.view else None
            self.index=i
            self.ident.config(text=(str(i+1)+' / '+str(len(self.view))+'    '+r['id']) if r else '没有匹配项，请调整筛选条件。')
            d=self.edits.get(r['id'],{}) if r else {}
            for t,v in [(self.src,d.get('src',r['src']) if r else ''),(self.dst,d.get('dst',''))]:
                t.config(state='normal');t.delete('1.0','end');t.insert('1.0',v);t.edit_reset();t.edit_modified(False)
                if not r or (t==self.src and not art):t.config(state='disabled',bg='#e9e3d6')
                else:t.config(bg='white')
            if r:
                lb.selection_clear(0,'end');lb.selection_set(i);lb.activate(i);lb.see(i)
                if art:
                    f=ops.asset_path(self.path,r['id'],'.png')
                    if not f.exists() and not (self.base/r['image']).is_file():
                        preview.config(image='',text='缺少原图，请检查工程资源目录',fg='white')
                        self.row=r
                        return
                    with Image.open(f if f.exists() else self.base/r['image']) as im:
                        im.thumbnail((380,90));self.photo=ImageTk.PhotoImage(im)
                    preview.config(image=self.photo,text='')
            elif art:preview.config(image='')
            self.row=r
        def step(n):
            if self.view:show(max(0,min(len(self.view)-1,self.index+n)))
            return 'break'
        def search(*_):
            word=query.get().lower()
            k=opts[cat.current()]
            def include(r):
                if (k=='all' and r['kind'] in ('events','fragments','texture')) or (k!='all' and k!=r['kind']):return False
                d=self.edits.get(r['id'],{})
                return not (pending.get() and d.get('dst','').strip()) and (not word or any(word in s.lower() for s in [r['id'],d.get('src',r['src']),d.get('dst','')]))
            self.view=[r for r in self.rows if include(r)]
            lb.delete(0,'end')
            titles=[('✓  ' if self.edits.get(r['id'],{}).get('dst') else '    ')+(r['src'] or r['id']).replace('\n',' ')[:90] for r in self.view]
            if titles:lb.insert('end',*titles)
            self.count.set(f'{len(titles):,} 条');meter();show(0)
        self.reload=search
        self.showrow=show
        cat.bind('<<ComboboxSelected>>',search)
        query.bind('<KeyRelease>',search)
        lb.bind('<<ListboxSelect>>',lambda e:show(lb.curselection()[0]) if lb.curselection() else None)
        self.dst.bind('<Control-Return>',lambda e:step(1))
        search()
    def browser(self):
        import webbrowser
        self.flush()
        msg.showinfo('网页版','网页编辑器独立运行。可加载工程内的 studio-draft.json，完成后导出到新文件，再回到这里导入。')
        webbrowser.open((self.base/'studio.html').as_uri())
    def export(self):
        self.flush()
        f=choose(fd.asksaveasfilename(defaultextension='.json',initialfile='translation.json'))
        save(f,list(self.edits.values()))
    def importfile(self):
        f=choose(fd.askopenfilename(filetypes=[('翻译文件','*.json *.csv *.tsv')]))
        with f.open(encoding='utf-8-sig',newline='') as stream:
            data=json.load(stream) if f.suffix.lower()=='.json' else list(csv.DictReader(stream,delimiter='\t' if f.suffix.lower()=='.tsv' else ','))
        self.merge(data)
    def merge(self,data):
        self.flush()
        counts=collections.Counter(r.get('id') for r in data)
        ok={}
        for r in data:
            k=r.get('id');src=self.byid.get(k);old=self.edits.get(k,{})
            if not src or counts[k]!=1 or r.get('game',self.game.get())!=self.game.get() or not (r.get('dst') or '').strip():continue
            if old.get('dst','').strip() or r.get('src')!=old.get('src',src['src']):continue
            ok[k]=dict(game=self.game.get(),id=k,src=r['src'],dst=r['dst'])
        if not ok:return msg.showinfo('没有匹配项','请核对作品、编号和原文。已填写的译文不会覆盖。')
        if msg.askyesno('导入复核',f'匹配 {len(ok)} 条，跳过 {len(data)-len(ok)} 条。是否导入？\n\n'+'\n'.join(x['src'][:30]+' → '+x['dst'][:30] for x in list(ok.values())[:4])):
            self.edits.update(ok);save(self.draft,list(self.edits.values()));self.reload()
    def picture(self,write):
        if not self.row:return
        self.flush()
        src=self.base/self.row['image']
        if write:
            file=choose(fd.askopenfilename(filetypes=[('PNG','*.png')]))
            with Image.open(file) as a,Image.open(src) as b:
                ops.require(a.format=='PNG' and a.size==b.size,'请使用原尺寸 PNG，尺寸为 '+str(b.size));a.verify()
            out=ops.asset_path(self.path,self.row['id'],'.png')
            if out.exists() and not msg.askyesno('替换','覆盖上次导入的图片？'):return
            shutil.copyfile(file,out);self.showrow(self.index)
        else:shutil.copyfile(src,choose(fd.asksaveasfilename(defaultextension='.png')))
    def video(self):
        self.page(3,'视频与字幕')
        label(self.stage,'选择视频后可导出 AVI，在外部剪辑完成后导入。字幕压制支持布局 6 的 400 × 240 视频。',wraplength=710)
        films=list(catalog.active()['movies'][self.game.get()])
        box=tk.Listbox(self.stage,exportselection=False,relief='flat',selectbackground='#365569')
        box.pack(fill='both',expand=True,pady=12)
        if films:box.insert('end',*films);box.selection_set(0)
        def run(mode):
            if not box.curselection():return
            key=films[box.curselection()[0]]
            f=choose(fd.asksaveasfilename(defaultextension='.avi') if mode=='export' else fd.askopenfilename(filetypes=[('字幕','*.srt')] if mode=='subtitles' else [('视频','*.mp4 *.avi *.moflex')]))
            self.task(lambda:ops.movie(self.path,key,mode,f),lambda p:msg.showinfo('完成',str(p)))
        a=line(self.stage)
        for title,mode in [('导出 AVI','export'),('导入成片','import'),('压制 SRT 字幕','subtitles')]:button(a,title,lambda v=mode:run(v))
        button(a,'字幕编辑 · 网页版',self.browser)
    def build(self):
        self.page(4,'构建与打包')
        g=self.game.get()
        ready=[r for k,r in self.edits.items() if r['dst'].strip() and self.byid.get(k,{}).get('kind') in ('system','credits','story') and (g!='JFS' or self.byid[k]['kind']=='story') and (g=='JFS' or k.rsplit(':',1)[0] in catalog.active()['games'][g]['tables'])]
        n=sum(bool(r['dst'].strip()) for r in self.edits.values())
        label(self.stage,'01    确认写入内容',13,C,True)
        label(self.stage,f'可写入译文  {len(ready):,} 条      跳过  {n-len(ready):,} 条      暂存资源  {len(list((self.path/"edits").glob("*")))} 个')
        label(self.stage,'仅写入支持的系统表、剧情或片尾。贴图文字需先制作成 PNG 导入。构建结果将保存到独立目录。',wraplength=700)
        a=line(self.stage)
        def make(text):
            def job():
                with tempfile.TemporaryDirectory() as t:
                    f=Path(t)/'draft.json';save(f,ready if text else [])
                    return ops.build(g,self.roots,self.path/time.strftime('Build-%Y%m%d-%H%M%S'),f,self.path/'edits')
            self.task(job,lambda p:(self.build(),os.startfile(p)))
        button(a,'构建译文与资源',lambda:make(True),True)
        button(a,'仅构建资源',lambda:make(False))
        label(self.stage,'02    构建历史',13,C,True)
        box=tk.Listbox(self.stage,exportselection=False,relief='flat')
        box.pack(fill='both',expand=True,pady=10)
        paths=sorted(self.path.glob('Build-*/'+ops.TITLES[g]+'/romfs'),reverse=True)
        if paths:box.insert('end',*[p.parent.parent.name for p in paths]);box.selection_set(0)
        if not paths:box.insert('end','   还没有构建记录。首次构建成功后，可在这里找到输出目录。');box.configure(state='disabled')
        def pack():
            if box.curselection():
                p=paths[box.curselection()[0]]
                file=choose(fd.asksaveasfilename(defaultextension='.app',filetypes=[('APP','*.app'),('CCI','*.3ds')]))
                self.task(lambda:ops.pack(self.path,p,file),lambda _:msg.showinfo('完成',str(file)))
        a=line(self.stage)
        button(a,'打开工程目录',lambda:os.startfile(self.path))
        if (self.path/'hdr').exists():button(a,'将选中版本打包为镜像',pack)
        else:label(self.stage,'从文件夹建立的工程只生成 RomFS 覆盖文件。',9)
    def settings(self):
        self.page(5,'索引与设置')
        label(self.stage,'定位索引    /    '+catalog.active()['version'],12,C,True)
        label(self.stage,'默认直接扫描游戏文件。导入补充索引后请新建工程。含原文的导出文件请仅供本地使用。')
        a=line(self.stage)
        button(a,'导入索引',lambda:self.install(choose(fd.askopenfilename(filetypes=[('索引','*.aotindex')]))))
        def export():
            include=self.path and not self.example and msg.askyesno('导出','包含本地原文？')
            catalog.export(choose(fd.asksaveasfilename(defaultextension='.aotindex')),self.base if include else None)
        if catalog.current():button(a,'导出索引',export)
        label(self.stage,'外部工具',13,C,True)
        for name,desc in [('3dstool','镜像解包与打包'),('makerom','生成 3DS 镜像'),('moflex','视频导入与导出'),('ffmpeg','视频转码与压制')]:
            row=panel(self.stage,'white',padx=10,pady=3);row.pack(fill='x',pady=4)
            label(row,name+'     /     '+desc,10,C,True)
            label(row,shutil.which(name) or '未配置 · 不影响从 RomFS 提取文本',9,'#516975',wraplength=690)
        def add():
            path=choose(fd.askdirectory(title='选择工具所在文件夹'))
            self.cfg.setdefault('tools',[]).insert(0,str(path));save(CFG,self.cfg);self.paths();self.settings()
        button(line(self.stage),'添加工具目录',add,True)
    def install(self,f):
        doc=catalog.load(f)
        if doc.get('texts') and msg.askyesno('随附原文','在独立目录打开随附原文？'):
            import webbrowser
            out=choose(fd.askdirectory())/time.strftime('Studio-%Y%m%d-%H%M%S')
            webbrowser.open(catalog.open_texts(f,out).as_uri());return
        if msg.askyesno('启用索引','启用 '+doc['version']+' 并关闭当前工程？'):
            self.flush();catalog.install(f);self.path=None;self.settings()
    def translate(self):
        self.flush()
        rows=[]
        for i,r in enumerate(self.view[self.index:],self.index):
            v=self.edits.get(r['id'],{})
            src=v.get('src',r['src'])
            if not src.strip() or v.get('dst','').strip() or r['kind']=='events':continue
            item=dict(game=self.game.get(),id=r['id'],src=src,kind=r['kind'])
            if r['kind']=='story':
                for field,seq in [('before',self.view[max(0,i-2):i]),('after',self.view[i+1:i+3])]:
                    item[field]=[a['src'] for a in seq if a['id'].split('_')[0]==r['id'].split('_')[0]]
            rows.append(item)
            if len(rows)>=20:break
        if not rows:return msg.showinfo('AI 翻译','当前条目往后没有待译内容。')
        dlg=tk.Toplevel(self.w);dlg.title('AI 翻译');dlg.grab_set()
        p=panel(dlg,padx=18,pady=12);p.pack(fill='both',expand=True)
        label(p,f'翻译当前筛选中的 {len(rows)} 条待译文本',13,C,True)
        name=ttk.Combobox(p,state='readonly',values=list(ai.providers));name.set(self.cfg.get('provider','Ollama'));name.pack(fill='x')
        def field(s,k,v=''):
            label(p,s,9)
            e=ttk.Entry(p,width=58,show='*' if k=='key' else '')
            if k!='key':e.insert(0,self.cfg.get(k,v))
            e.pack(fill='x');return e
        model=field('模型名称','model')
        lang=field('目标语言','language','简体中文')
        token=field('API 密钥 · 不保存，本地模型可留空','key')
        base=field('仅自定义兼容接口需要填写地址','base')
        label(p,'翻译规则 · 随设置保存',10,C,True)
        rules=tk.Text(p,width=56,height=6,wrap='char',relief='flat');rules.pack(fill='x')
        rules.insert('1.0',self.cfg.get('rules','先通读整批原文。相邻行可能属于不同分支，勿臆断说话者。保留人物关系、语气、停顿及线索。选项与回答呼应。菜单简洁，操作和效果准确。仅翻译确认的图中文字。复核数字、否定、称呼和遗漏。'))
        second=tk.BooleanVar();tk.Checkbutton(p,text='增加一次译后复核',variable=second,bg=PAPER).pack(anchor='w')
        def send():
            n=name.get();url,_=ai.endpoint(n,base.get())
            ops.require(model.get().strip(),'请输入模型名称')
            self.cfg.update(provider=n,model=model.get(),language=lang.get(),base=base.get(),rules=rules.get('1.0','end-1c'))
            save(CFG,self.cfg)
            if not msg.askyesno('确认发送',f'将发送 {len(rows)} 条原文、相邻剧情与规则至\n{url.geturl()}',parent=dlg):return
            args=(n,model.get(),token.get(),base.get(),second.get());dlg.destroy()
            def job():
                with tempfile.TemporaryDirectory() as tmp:
                    out=Path(tmp)/'result.json'
                    ai.translate(dict(rows=rows,language=self.cfg['language'],rules=self.cfg['rules']),out,*args)
                    return json.loads(out.read_bytes())
            self.task(job,self.merge)
        button(line(p),'检查地址并发送',send,True)

if __name__=='__main__':
    import ctypes
    ctypes.windll.user32.SetProcessDPIAware()
    root=TkinterDnD.Tk()
    app=Studio(root)
    if len(sys.argv)==2:root.after(100,lambda:app.drop(Path(sys.argv[1]).resolve()))
    root.mainloop()
