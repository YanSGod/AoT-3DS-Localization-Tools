"""Native Windows workspace for AoT 3DS."""
import os,sys,json,time,threading,tempfile,shutil,csv,collections
from pathlib import Path
import tkinter as tk
from tkinter import ttk,messagebox as msg,filedialog as fd
from tkinterdnd2 import TkinterDnD,DND_FILES
from PIL import Image,ImageTk
import catalog,project_tools as ops,ai,symbols,dlc

HOME=Path(os.environ.get('LOCALAPPDATA',Path.home()))/'AoT3DSStudio'
HOME.mkdir(parents=True,exist_ok=True)
catalog.STORE=HOME/'indexes'
CFG=HOME/'preferences.json'
C='#272422'; DARK='#151416'; PAPER='#f3efe6'; GOLD='#e2ba73'; MUTED='#a7b7bc'
EN=True
def tr(zh,en):
    return en if EN else zh

def interface(language):
    global names,kinds,EN
    EN=language=='en'
    names={'CHAIN':tr('人类最后之翼 CHAIN','The Last Wings of Mankind CHAIN'),'MNZ':tr('未来的坐标','Future Coordinates'),'JFS':tr('逃出死地','Escape from Certain Death')}
    kinds={'all':tr('全部条目','All entries'),'story':tr('剧情对话','Story'),'system':tr('系统与对话','System'),'credits':tr('片尾','Credits'),'texture':tr('贴图与立绘','Textures'),'program':tr('程序文本','Program'),'album':tr('特典','Extras'),'dlc':tr('追加内容','DLC'),'extra':tr('补充文本','Additional'),'events':tr('事件标识','Event IDs'),'fragments':tr('其他短串','Fragments')}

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
    a=tk.Label(p,text=s,bg=p['bg'],fg=color,font=('Microsoft YaHei UI',size,'bold' if bold else 'normal'),anchor='w',**({'justify':'left'}|kw))
    if bold and size>=11 and not kw:
        pic=lettering(s,round(size*1.45),820,color,False)
        if pic:a.configure(image=pic);a.pic=pic
    a.pack(fill='x',pady=4)
    return a
def button(p,s,fn,primary=False,vertical=False):
    from tkinter.font import Font
    g=getattr(p.winfo_toplevel(),'theme_id','CHAIN')
    accent={'CHAIN':'#704828','MNZ':'#803c20','JFS':'#701d1a'}[g]
    f=Font(font=('Microsoft YaHei UI',-14,'bold' if primary else 'normal'))
    b=tk.Button(p,text=s,command=fn,relief='flat',bd=0,cursor='hand2',padx=10,pady=6,anchor='w' if vertical else 'center',
        bg=p['bg'],fg='#513818',activebackground='#dfd1b7',activeforeground='#36220e',font=f,highlightthickness=0)
    b.face=f
    if primary:
        w=max(96,f.measure(s)+36)
        b.tile=texture(skin(g)[1 if g=='CHAIN' else 2],(w,37))
        b.configure(image=b.tile,compound='center',padx=0,pady=0,bg='#231c19' if g!='CHAIN' else p['bg'],fg='#fff3d5',activeforeground='#ffda8d',activebackground=accent)
    else:
        b.bind('<Enter>',lambda e:b.configure(bg='#e1d4bc',fg=accent))
        b.bind('<Leave>',lambda e:b.configure(bg=p['bg'],fg='#513818'))
    b.pack(side='top' if vertical else 'left',fill='x',padx=3,pady=3)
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
        return paper,art('bg2j-name-entry',(0,5,87,40)),art('bg2j-option-row',(0,0,227,39))
    if g=='MNZ':
        return art('akpj-background'),art('akpj-buttons',(340,0,512,107)),art('akpj-buttons',(0,0,181,82))
    return art('aevj-background',(0,0,320,240)),art('aevj-button',(0,0,320,70)),art('aevj-button',(0,0,320,70))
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
    bg=art({'CHAIN':'bg2j-banner','MNZ':'akpj-banner','JFS':'aevj-banner'}[g])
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
        ink(cv,22,height//2-12,title,25 if EN else 29,875,'#fff9eb','w')
        cv.create_text(23,height//2+19,anchor='w',text=names[g] if home else 'A T T A C K   O N   T I T A N     /     3 D S',font=('Microsoft YaHei UI',10),fill='#ecd19e')
    cv.bind('<Configure>',draw)
    return cv

class Entries(tk.Canvas):
    """Keep only the visible slice on the canvas, including very long script lists."""
    def __init__(self,parent,scroll,game,action):
        super().__init__(parent,bg='#faf7ef',bd=0,highlightthickness=0,width=40,height=60,takefocus=True)
        from tkinter.font import Font
        self.typeface=Font(font=('Microsoft YaHei UI',-15))
        self.names=[];self.first=0;self.active=-1;self.hover=-1
        self.scroll=scroll;self.action=action
        self.accent={'CHAIN':'#704828','MNZ':'#803c20','JFS':'#701d1a'}[game]
        self.bind('<Configure>',lambda e:self.paint())
        self.bind('<MouseWheel>',lambda e:self.move(self.first-int(e.delta/120)*3))
        self.bind('<Button-1>',lambda e:self.pick(self.first+e.y//36))
        self.bind('<Motion>',lambda e:self.over(self.first+e.y//36))
        self.bind('<Leave>',lambda e:self.over(-1))
        for key,d in [('Up',-1),('Down',1),('Prior',-10),('Next',10)]:
            self.bind('<'+key+'>',lambda e,n=d:self.pick(self.active+n))
        scroll.configure(command=self.slide)
    def over(self,index):
        if index!=self.hover:
            self.hover=index;self.configure(cursor='hand2' if index>=0 else '');self.paint()
    def pick(self,i):
        if 0<=i<len(self.names):
            self.focus_set();self.action(i)
    def slide(self,kind,value,*units):
        self.move(round(float(value)*len(self.names)) if kind=='moveto' else self.first+int(value)*(self.limit() if units[0]=='pages' else 1))
    def limit(self):
        return max(1,self.winfo_height()//36)
    def move(self,i):
        self.first=max(0,min(i,len(self.names)-self.limit()))
        self.paint()
    def select(self,i):
        self.active=i
        self.move(max(i-self.limit()+1,min(self.first,i)))
    def fill(self,names):
        self.names=names;self.active=-1;self.move(0)
    def paint(self):
        self.delete('all')
        n=len(self.names);w=self.winfo_width()
        self.scroll.set(self.first/max(1,n),min(1,(self.first+self.limit())/max(1,n)))
        for j,s in enumerate(self.names[self.first:self.first+self.limit()+1]):
            i=self.first+j;y=j*36
            on=i==self.active
            fill=self.accent if on else '#efe7d7' if i==self.hover else '#faf7ef'
            self.create_rectangle(0,y,w,y+36,fill=fill,outline='')
            self.create_line(10,y+35,w-6,y+35,fill=self.accent if on else '#ded7c7')
            self.create_text(10,y+18,text=s[:2] if s.startswith('✓') else str(i+1),font=('Consolas',-12),fill='#ffe3b4' if on else '#957653',anchor='w')
            title=s[2:] if s.startswith('✓') else s[4:]
            if self.typeface.measure(title)>w-56:
                limit=max(1,min(len(title),(w-59)//8))
                while limit>1 and self.typeface.measure(title[:limit]+'…')>w-56:limit-=1
                title=title[:limit]+'…'
            self.create_text(45,y+18,text=title,font=self.typeface,fill='#fff8e7' if on else '#322e28',anchor='w')
            if on:self.create_rectangle(0,y,4,y+35,fill='#e5ae53',outline='')

class Studio:
    def __init__(self,w):
        self.w=w
        w.tk.call('tk','scaling',min(float(w.tk.call('tk','scaling')),1.4))
        w.title('AoT 3DS   /   Localization Studio')
        w.option_add('*Font','{Microsoft YaHei UI} 10')
        w.geometry('1190x760');w.minsize(990,670)
        w.report_callback_exception=self.error
        self.cfg=json.loads(CFG.read_bytes()) if CFG.exists() else {}
        interface(self.cfg.get('ui','en'))
        self.path=self.row=self.timer=None
        self.busy=False
        self.env=os.environ['PATH']
        self.paths()
        self.game=tk.StringVar(value='CHAIN')
        self.nav=panel(w,DARK,width=222,padx=9,pady=14)
        self.nav.pack(side='left',fill='y');self.nav.pack_propagate(False)
        self.brand=tk.Canvas(self.nav,width=204,height=122,bg=DARK,highlightthickness=0)
        self.brand.pack(fill='x')
        self.title=label(self.nav,tr('未打开工程','No project open'),9,'#f3dbb5',True,wraplength=194)
        self.links=[]
        self.board=tk.Canvas(self.nav,width=204,height=370,bg=DARK,highlightthickness=0)
        self.board.pack(fill='x',pady=7)
        for title,fn in [(tr('工程首页','Projects'),self.home),(tr('文本翻译','Translation'),self.editor),(tr('贴图与立绘','Textures'),lambda:self.editor(True)),(tr('视频与字幕','Movies'),self.video),(tr('构建与打包','Build & Pack'),self.build),(tr('索引与设置','Settings'),self.settings)]:
            self.links.append((title,fn))
        self.board.bind('<Motion>',self.hover)
        self.board.bind('<Leave>',lambda e:self.paint())
        self.board.bind('<ButtonRelease-1>',self.click)
        w.bind('<Control-l>',lambda e:self.switch())
        self.progress=ttk.Progressbar(self.nav,mode='indeterminate')
        self.meter=label(self.nav,'',9,GOLD);self.meter.configure(anchor='center')
        self.status=tk.StringVar(value=tr('准备就绪','Ready'))
        tk.Label(self.nav,textvariable=self.status,bg=DARK,fg=MUTED,justify='center',wraplength=184).pack(fill='x',pady=3)
        self.stage=panel(w,padx=18,pady=12);self.stage.pack(fill='both',expand=True)
        w.protocol('WM_DELETE_WINDOW',self.close)
        w.bind('<Control-s>',lambda e:self.flush())
        w.drop_target_register(DND_FILES)
        w.dnd_bind('<<Drop>>',lambda e:self.drop(Path(w.tk.splitlist(e.data)[0])))
        self.home()
    def switch(self):
        if self.busy:return
        self.flush()
        pos=self.row['id'] if self.row else None
        self.cfg['ui']='zh' if EN else 'en'
        save(CFG,self.cfg)
        interface(self.cfg['ui'])
        self.links=[(s,fn) for s,(_,fn) in zip(tr(['工程首页','文本翻译','贴图与立绘','视频与字幕','构建与打包','索引与设置'],['Projects','Translation','Textures','Movies','Build & Pack','Settings']),self.links)]
        self.status.set(tr('准备就绪','Ready'))
        old=self.section
        which=self.select.current() if old==0 else None
        self.links[old][1]()
        if old==0:self.tabs[which].invoke()
        if pos:
            for i,row in enumerate(self.view):
                if row['id']==pos:self.showrow(i);break
    def paths(self):
        os.environ['PATH']=os.pathsep.join([*self.cfg.get('tools',[]),self.env])
    def error(self,typ,e,tb):
        if typ!=InterruptedError:msg.showerror(tr('操作未完成','Action failed'),str(e) or typ.__name__)
    def close(self):
        if not self.busy:self.flush();self.w.destroy()
    def page(self,i,title):
        self.flush()
        self.row=None
        self.meter.configure(text='')
        for x in self.stage.winfo_children():x.destroy()
        if i:
            self.stage.config(bg=PAPER,padx=18,pady=12)
            if not self.nav.winfo_manager():self.nav.pack(side='left',fill='y',before=self.stage)
        self.section=i
        self.menu(self.game.get())
        self.title.configure(text=tr('示例工程','Sample project') if self.path and getattr(self,'example',False) else names[self.game.get()] if self.path else tr('未打开工程','No project open'))
        if i:ribbon(self.stage,self.game.get(),title)
    def menu(self,g):
        self.w.theme_id=self.theme=g
        bg,idle,active=skin(g)
        self.sheet=texture(bg,(204,370))
        self.idle=texture(idle,(181,41))
        self.active=texture(active,(181,41))
        self.arrow=texture(art('arrow',(7,11,28,54)),(12,22)) if g=='CHAIN' else None
        self.brand.delete('all')
        self.mark=texture(art({'CHAIN':'bg2j-top-background','MNZ':'akpj-background','JFS':'aevj-background'}[g],(0,0,320,240) if g=='JFS' else None),(204,122))
        self.brand.create_image(0,0,image=self.mark,anchor='nw')
        self.brand.ink_refs=[]
        ink(self.brand,102,48,tr('進撃の巨人','Attack on Titan'),21 if EN else 31,875,'#fff6e7')
        self.brand.create_text(102,83,text=tr('3 D S    /    翻 译 工 程','3 D S    /    S T U D I O'),font=('Microsoft YaHei UI',9,'bold'),fill='#edc989')
        self.paint()
    def allowed(self,j):
        return j in (0,5,6) or (self.path and (not self.example or j==1))
    def hover(self,e):
        j=(e.y-18)//48
        ok=0<=j<7 and self.allowed(j)
        self.board.config(cursor='hand2' if ok else '')
        self.paint(j if ok else -1)
    def click(self,e):
        j=(e.y-18)//48
        if j==6:return self.switch()
        if 0<=j<6 and self.allowed(j):self.links[j][1]()
    def paint(self,hover=-1):
        cv=self.board
        cv.ink_refs=[]
        cv.delete('all')
        cv.create_image(0,0,image=self.sheet,anchor='nw')
        for j,(title,fn) in enumerate(self.links+[(tr('简体中文','English'),self.switch)]):
            on=self.section==j or hover==j
            y=40+j*48
            cv.create_image(102,y,image=self.active if on else self.idle)
            color=('#32200e' if self.theme=='CHAIN' else '#ffcb80') if on else '#fff4df' if self.allowed(j) else '#b19f8a'
            if j==6:
                for xx,direction in [(30,-1),(174,1)]:cv.create_polygon(xx+5*direction,y,xx-4*direction,y-7,xx-4*direction,y+7,fill=color)
            elif on and self.arrow:cv.create_image(29,y,image=self.arrow)
            ink(cv,102,y,title,18,770,color,shadow=not (on and self.theme=='CHAIN'))
            if j!=6 and on and not self.arrow:cv.create_text(31,y,text='◆',fill=color)

    def task(self,fn,done):
        if self.busy:return
        self.flush();self.busy=True;self.progress.pack(side='bottom',fill='x');self.progress.start()
        self.status.set(tr('处理中，请稍候…','Working…'))
        self.w.title(tr('正在处理，请稍候…','Working…')+'   /   AoT 3DS')
        self.w.attributes('-disabled',True)
        self.w.configure(cursor='watch')
        def finish(value,err):
            self.w.title('AoT 3DS   /   Localization Studio')
            self.busy=False;self.progress.stop();self.progress.pack_forget();self.w.attributes('-disabled',False);self.w.configure(cursor='')
            self.status.set(tr('已完成','Done') if not err else tr('操作未完成','Action failed'))
            if err:self.error(type(err),err,None)
            else:done(value)
        def worker():
            try:v=fn()
            except Exception as exc:self.w.after(0,finish,None,exc)
            else:self.w.after(0,finish,v,None)
        threading.Thread(target=worker).start()
    def home(self):
        self.page(0,tr('工程首页','Projects'))
        self.nav.pack_forget()
        self.stage.config(bg='#151516',padx=0,pady=0)
        self.select=ttk.Combobox(self.stage,values=list(names.values()),state='readonly')
        self.select.current(list(names).index(self.game.get()))
        cv=tk.Canvas(self.stage,bd=0,highlightthickness=0,bg='#151516',width=100,height=100)
        cv.pack(fill='both',expand=True)
        self.tabs=[]
        def choose_game(g):
            self.select.current(list(names).index(g))
            render()
        for g in names:self.tabs.append(ttk.Button(cv,command=lambda g=g:choose_game(g)))
        regions=[]
        banners=[art(f) for f in ('bg2j-banner','akpj-banner','aevj-banner')]
        def render(e=None):
            w,h=cv.winfo_width(),cv.winfo_height()
            if w<300:return
            cv.delete('all');cv.ink_refs=[];regions.clear()
            k=self.select.current()
            g=list(names)[k]
            def pic(im,x,y,width,height):
                icon=texture(im,(width,height));cv.ink_refs.append(icon)
                cv.create_image(x,y,image=icon,anchor='nw')
            def words(x,y,s,n=13,c='#cfbfab',anchor='w',b=False):
                cv.create_text(x,y,text=s,font=('Microsoft YaHei UI',-n,'bold' if b else 'normal'),anchor=anchor,fill=c)
            def hit(x,y,X,Y,fn):
                tag='hover'+str(len(regions))
                cv.create_line(x,Y,X,Y,width=2,fill='',tags=tag)
                regions.append((x,y,X,Y,fn,tag))
            margin=max(46,(w-1320)//2)
            end=w-margin
            top=int(h*.105)
            ink(cv,margin,top//2,tr('进击的巨人   /   翻译工作室','Attack on Titan   /   Localization Studio'),21,820,'#f3ead9','w')
            ink(cv,end-192,top//2,tr('设置','Settings'),16,770,'#d6c5a7')
            hit(end-244,8,end-140,top-12,self.settings)
            ink(cv,end-57,top//2,tr('简体中文','English'),16,770,'#f3d79e')
            for x,delta in [(end-114,-1),(end,1)]:
                cv.create_polygon(x+4*delta,top//2,x-3*delta,top//2-5,x-3*delta,top//2+5,fill='#d6b57b')
            hit(end-121,8,end+6,top-12,self.switch)
            head=min(round(w*368/1440),round(h*.43))
            pic(banners[k],0,top,w,head)
            cv.create_line(0,top,w,top,fill='#51483d')
            cy=top+head//2
            words(margin,cy-37,'N I N T E N D O    3 D S     /     J P N',13,'#e0bf86',b=True)
            ink(cv,margin,cy+4,names[g],31 if EN else 33,875,'#fff6e7','w')
            for j,name in enumerate(names.values()):
                x=margin+34*j
                cv.create_line(x,cy+51,x+25,cy+51,fill='#efc780' if k==j else '#77716a',width=3)
                hit(x-3,cy+38,x+29,cy+60,self.tabs[j].invoke)
            cv.create_line(0,top+head,w,top+head,fill='#635849')
            tabY=top+head+32
            for j,name in enumerate(names.values()):
                x=margin+(end-margin)*(j+.5)/3
                ink(cv,x,tabY,name,17,770,'#ffdb97' if j==k else '#c1b9ac')
                half=(end-margin)/6
                if j:cv.create_line(x-half,tabY-9,x-half,tabY+9,fill='#655749')
                if j==k:cv.create_line(x-32,tabY+22,x+32,tabY+22,fill='#e7bd77',width=2)
                hit(x-half+14,tabY-23,x+half-14,tabY+26,self.tabs[j].invoke)
            y=tabY+61
            cv.create_rectangle(0,y,w,h,outline='',fill='#f1ebde')
            bh=h-y
            for j,(title,sub,fn) in enumerate([
                (tr('从目录提取','Extract RomFS'),tr('已有解包文件夹','From an extracted folder'),lambda:self.create(False)),
                (tr('解包镜像','Unpack image'),tr('已解密的 APP、CXI 或 3DS','Decrypted APP, CXI or 3DS'),lambda:self.create(True)),
                (tr('打开工程','Open project'),tr('继续翻译已保存的工程','Continue a saved project'),lambda:self.open(choose(fd.askdirectory()))) ]):
                half=(end-margin)/6
                x=margin+half*(j*2+1)
                center=y+bh*.36
                if j:cv.create_line(x-half,center-28,x-half,center+28,fill='#cabb9e')
                ink(cv,x,center-13,title,23,820,'#33281e',shadow=False)
                words(x,center+22,sub,14,'#71604a','center')
                hit(x-half+22,center-40,x+half-22,center+44,fn)
            base=y+bh*.70
            cv.create_line(margin,base,end,base,fill='#ccbea3')
            rec=self.cfg.get('recent',[])
            words(margin,(base+h)/2,(tr('最近使用   /   ','Recent   /   ')+Path(rec[0]).name[:45]) if rec else tr('初次使用？无需游戏文件即可试译。','Explore the editor without game files.'),14,'#68553b')
            if rec:hit(margin,base,end-240,h-10,lambda:self.open(Path(rec[0])))
            ink(cv,end,(base+h)/2,tr('打开示例工程   ›','Try sample project   ›'),16,770,'#765120','e',False)
            hit(end-200,base,end,h-10,self.demo)
        def hover(e=None,go=False):
            target=None
            for x,y,X,Y,fn,tag in regions:
                on=e and x<=e.x<X and y<=e.y<Y
                cv.itemconfigure(tag,fill='#cc984b' if on else '')
                if on:target=fn
            cv.config(cursor='hand2' if target else '')
            if go and target:target()
        cv.bind('<Configure>',render)
        cv.bind('<Motion>',hover)
        cv.bind('<Leave>',lambda e:hover())
        cv.bind('<ButtonRelease-1>',lambda e:hover(e,True))
        cv.bind('<Left>',lambda e:self.tabs[(self.select.current()-1)%3].invoke())
        cv.bind('<Right>',lambda e:self.tabs[(self.select.current()+1)%3].invoke())
        cv.focus_set()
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
            if not shutil.which('3dstool'):self.settings();return msg.showinfo(tr('解包镜像','Unpack image'),tr('请先添加 3dstool.exe 所在目录。已有 RomFS 可直接提取。','Add the folder containing 3dstool.exe in Settings. You can extract a RomFS directly.'))
            src=choose(fd.askopenfilename(filetypes=[('3DS','*.app *.cxi *.3ds *.cci')]))
        else:
            src=[choose(fd.askdirectory(title=tr('本体 RomFS','Base RomFS')))]
            while msg.askyesno(tr('补充文件','Additional files'),tr('是否添加更新、ExeFS 或 DLC 目录？后添加的目录优先。','Add an update, ExeFS or DLC folder? Later folders take priority.')):
                src.insert(0,choose(fd.askdirectory()))
        dest=choose(fd.askdirectory(title=tr('工程保存位置，将自动创建子文件夹','Select a parent folder for the new project')))/(g+time.strftime('-%Y%m%d-%H%M%S'))
        direct=catalog.active()['version']=='auto' or not msg.askyesno(tr('索引','Index'),tr('使用已安装的补充索引？选否直接扫描。','Use the installed index? Choose No to scan directly.'))
        def create_project():
            if image:ops.unpack(src,dest,g,direct)
            else:ops.initialize(dest,g,src,direct)
            shutil.copyfile(catalog.STORE/(catalog.current()+'.aotindex'),dest/'project.aotindex')
        self.task(create_project,lambda _:self.open(dest))
    def open(self,p):
        self.flush()
        ops.require((p/'project.json').is_file(),tr('请选择包含 project.json 的工程目录。若手中是 RomFS，请使用「从 RomFS 目录提取」。','Choose a project folder containing project.json. For a RomFS folder, use Extract RomFS.'))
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
                if not msg.askyesno(tr('恢复索引','Restore index'),tr('缺少此工程的索引。是否选择对应的 .aotindex 文件？','This project needs its original index. Locate the .aotindex file now?')):return
                index=choose(fd.askopenfilename(filetypes=[(tr('索引','Index'),'*.aotindex')]))
                ops.require(hashlib.sha256(index.read_bytes()).hexdigest()==token,tr('索引不匹配','Index mismatch'))
                catalog.install(index)
            catalog.restore(p)
        self.example=demo
        self.path=p;self.base=base;self.roots=roots;self.game.set(g);self.draft=draft;self.edits=edits
        self.rows=[r for r in rows if r.get('image') or r['src'].strip()]
        self.byid={r['id']:r for r in self.rows}
        self.ocr={}
        if (base/'ocr.js').is_file():
            self.ocr=json.loads((base/'ocr.js').read_text('utf8').split('=',1)[1].strip().removesuffix(';'))
        self.codes={r['id']:symbols.symbols(r['src']) for r in self.rows}
        if not demo:self.cfg['recent']=[str(p)]+[v for v in self.cfg.get('recent',[]) if v!=str(p)][:3]
        save(CFG,self.cfg)
        self.status.set(tr('工程已打开','Project opened'));self.editor()
    def flush(self):
        if self.timer:
            self.w.after_cancel(self.timer)
            save(self.draft,list(self.edits.values()))
            self.timer=None;self.updateMeter();self.status.set(tr('译稿已自动保存\n','Draft saved\n')+time.strftime('%H:%M:%S'))
    def protected_dlc(self,r):
        if not r or r.get('kind')!='dlc':return False
        path,off=r['id'].rsplit(':',1)
        return not dlc.writable((path,int(off)))
    def change(self,*args):
        if self.row is None:return
        r=self.row
        if self.protected_dlc(r):return
        self.edits[r['id']]=dict(game=self.game.get(),id=r['id'],src=self.src.get('1.0','end-1c') if r.get('image') else r['src'],dst=self.dst.get('1.0','end-1c'),transcribed=bool(r.get('image')))
        if self.timer:self.w.after_cancel(self.timer)
        self.mark_current()
        self.timer=self.w.after(500,self.flush)
        self.status.set(tr('保存中…','Saving…'))
    def editor(self,art=False):
        self.page(2 if art else 1,tr('贴图与立绘','Textures') if art else tr('文本翻译','Translation'))
        bar=panel(self.stage,'#e8dfcd',padx=6);bar.pack(fill='x',pady=(0,8))
        button(bar,tr('↓  导入译稿','↓  Import draft'),self.importfile)
        button(bar,tr('↑  导出译稿','↑  Export draft'),self.export)
        button(bar,tr('AI 翻译','AI translation'),self.translate,True)
        if (self.base/'studio.html').exists():button(bar,tr('批量复核 · 网页版','Batch review · Web'),self.browser)
        self.count=tk.StringVar()
        tk.Label(bar,textvariable=self.count,fg='#695939',bg=bar['bg']).pack(side='right')
        main=panel(self.stage);main.pack(fill='both',expand=True,pady=(0,2))
        left=panel(main,'#e9e2d5',width=285,padx=9,pady=6);left.pack(side='left',fill='y');left.pack_propagate(False)
        kinds0={r['kind'] for r in self.rows if not r.get('image')}
        opts=['texture'] if art else ['all']+[k for k in kinds if k in kinds0]
        top=line(left)
        cat=ttk.Combobox(top,values=[kinds[k] for k in opts],state='readonly',width=11 if EN else 13);cat.current(0);cat.pack(side='left')
        pending=tk.BooleanVar()
        tk.Checkbutton(top,text=tr('仅未译','Untranslated'),variable=pending,bg=left['bg'],command=lambda:search()).pack(side='right')
        label(left,tr('搜索原文、译文或编号','Search text or ID'),9,'#625038')
        query=tk.Entry(left,relief='flat',bg='#fffdf7',highlightthickness=1,highlightbackground='#cdbfa7',highlightcolor='#996626');query.pack(fill='x',ipady=4,pady=(0,10))
        scroll=ttk.Scrollbar(left);scroll.pack(side='right',fill='y')
        lb=Entries(left,scroll,self.game.get(),lambda i:show(i))
        lb.pack(fill='both',expand=True)
        right=panel(main);right.pack(fill='both',expand=True,padx=(19,0))
        self.ident=label(right,'',9,'#78664e',wraplength=420)
        if art:
            preview=tk.Label(right,bg=C,bd=0)
            preview.pack(fill='x')
            buttons=line(right)
            button(buttons,tr('导出 PNG','Export PNG'),lambda:self.picture(False))
            button(buttons,tr('替换 PNG','Replace PNG'),lambda:self.picture(True),True)
            if not self.example:button(buttons,tr('AI 重绘','AI edit'),lambda:self.media_request('image',self.row['id']) if self.row else None)
        source_head=panel(right);source_head.pack(fill='x')
        help_btn=tk.Button(source_head,text='?',font=('Georgia',11,'bold'),cursor='hand2',width=2,fg='#724919',bg=PAPER,bd=0,activebackground='#e7d6b4',relief='flat',command=self.help_codes)
        help_btn.pack(side='right',padx=3)
        if not self.example:button(source_head,tr('打开原图','Open PNG') if art else tr('原文定位','Locate source'),self.source).pack_configure(side='right')
        help_btn.bind('<Enter>',lambda e:self.status.set(tr('特殊字符说明','Special characters')))
        help_btn.bind('<Leave>',lambda e:self.status.set(tr('准备就绪','Ready')) if not self.timer else None)
        source_label=label(source_head,tr('日文原图转录','Transcribe Japanese text') if art else tr('日文原文','Japanese source'),11,C,True)
        def field(n):
            t=tk.Text(right,height=n,width=12,wrap='char',relief='flat',font=('Microsoft YaHei UI',12),padx=14,pady=12,spacing3=4,undo=True,fg=C,highlightthickness=1,highlightbackground='#c5b597',highlightcolor='#ae8035')
            t.pack(fill='both',expand=True);return t
        self.src=field(1 if art else 3)
        label(right,tr('译文','Translation'),11,C,True)
        self.dst=field(2 if art else 4)
        controls=line(right)
        button(controls,tr('‹  上一条','‹  Previous'),lambda:step(-1))
        button(controls,tr('保存','Save'),self.flush)
        button(controls,tr('下一条   Ctrl + Enter','Next   Ctrl + Enter'),lambda:step(1),True).pack_configure(side='right')
        
        def changed(e):
            if e.widget.edit_modified():
                e.widget.edit_modified(False)
                if self.row and art:
                    if e.widget==self.src:
                        source_label.configure(image='',text=tr('日文原图转录','Transcribe Japanese text'))
                    elif self.row['id'] not in self.edits and self.ocr.get(self.game.get()+'/'+self.row['id']):
                        if not msg.askyesno(tr('核对原图','Verify transcription'),tr('已对照原图确认识别文字？','Have you checked this transcription against the image?')):
                            self.dst.delete('1.0','end');self.dst.edit_modified(False);self.src.focus_set();return
                self.change()
        self.dst.bind('<<Modified>>',changed)
        if art:self.src.bind('<<Modified>>',changed)
        def meter():
            total=len(self.view)
            done=sum(bool(self.edits.get(r['id'],{}).get('dst','').strip()) for r in self.view)
            self.meter.configure(text=tr(f'{done:,} / {total:,} 已译',f'{done:,} / {total:,} translated'))
        self.updateMeter=meter
        def show(i):
            self.row=None
            r=self.view[i] if self.view else None
            self.index=i
            markers=self.codes.get(r['id'],[]) if r else []
            help_btn.configure(text=('?  '+str(len(markers))) if markers else '?',width=5 if markers else 2)
            if art:
                candidate=self.ocr.get(self.game.get()+'/'+r['id'],'') if r else ''
                if candidate and r['id'] not in self.edits:
                    source_label.configure(image='',text=tr('识别候选 · 请核对原图','OCR candidate · verify against image'))
                else:source_label.configure(image='',text=tr('日文原图转录','Transcribe Japanese text'))
            self.ident.config(text=(str(i+1)+' / '+str(len(self.view))+'    '+r['id']) if r else tr('没有匹配项，请调整筛选条件。','No matches. Try changing your filters.'))
            d=self.edits.get(r['id'],{}) if r else {}
            for t,v in [(self.src,d.get('src',r['src']) if r else ''),(self.dst,d.get('dst',''))]:
                t.config(state='normal');t.delete('1.0','end');t.insert('1.0',v);t.edit_reset();t.edit_modified(False)
                if not r or self.protected_dlc(r) or (t==self.src and not art):t.config(state='disabled',bg='#e9e0cd')
                else:t.config(bg='#fffefa')
            if r:
                lb.select(i)
                if art:
                    f=ops.asset_path(self.path,r['id'],'.png')
                    if not f.exists() and not (self.base/r['image']).is_file():
                        preview.config(image='',text=tr('缺少原图，请检查工程资源目录','Image missing. Check the project folder.'),fg='white')
                        self.row=r
                        return
                    with Image.open(f if f.exists() else self.base/r['image']) as im:
                        im.thumbnail((380,90));self.photo=ImageTk.PhotoImage(im)
                    preview.config(image=self.photo,text='')
            elif art:preview.config(image='')
            if art and r and candidate and r['id'] not in self.edits:
                self.src.insert('1.0',candidate);self.src.edit_modified(False)
                help_btn.configure(text='?')
            self.row=r
        def step(n):
            if self.view:show(max(0,min(len(self.view)-1,self.index+n)))
            return 'break'
        def caption(r):
            if not r.get('image'):return r['src']
            name,slot=r['id'].rsplit('@',1)
            return slot+'   '+name.rsplit('/',1)[-1]
        def search(*_):
            word=query.get().lower()
            k=opts[cat.current()]
            def include(r):
                if (k=='all' and r['kind'] in ('events','fragments','texture')) or (k!='all' and k!=r['kind']):return False
                d=self.edits.get(r['id'],{})
                return not (pending.get() and d.get('dst','').strip()) and (not word or any(word in s.lower() for s in [r['id'],d.get('src',r['src']),d.get('dst','')]))
            self.view=[r for r in self.rows if include(r)]
            titles=[('✓  ' if self.edits.get(r['id'],{}).get('dst') else '    ')+caption(r).replace('\n',' ')[:90] for r in self.view]
            lb.fill(titles)
            self.count.set(tr(f'{len(titles):,} 条',f'{len(titles):,} rows'));meter();show(0)
        def refresh_mark():
            if self.row and self.index<len(lb.names):
                r=self.row
                lb.names[self.index]=('✓  ' if self.edits.get(r['id'],{}).get('dst') else '    ')+caption(r).replace('\n',' ')[:90]
                lb.paint()
        self.mark_current=refresh_mark
        self.reload=search
        self.showrow=show
        cat.bind('<<ComboboxSelected>>',search)
        query.bind('<KeyRelease>',search)

        self.dst.bind('<Control-Return>',lambda e:step(1))
        search()
    def browser(self):
        import webbrowser
        self.flush()
        msg.showinfo(tr('网页版','Web editor'),tr('网页编辑器独立运行。可加载工程内的 studio-draft.json，完成后导出到新文件，再回到这里导入。','Load studio-draft.json from this project into the web editor. Export to a new file and import it here to transfer your work.'))
        webbrowser.open((self.base/'studio.html').as_uri())
    def export(self):
        self.flush()
        f=choose(fd.asksaveasfilename(defaultextension='.json',initialfile='translation.json'))
        save(f,list(self.edits.values()))
    def importfile(self):
        f=choose(fd.askopenfilename(filetypes=[(tr('翻译文件','Translation files'),'*.json *.csv *.tsv')]))
        with f.open(encoding='utf-8-sig',newline='') as stream:
            data=json.load(stream) if f.suffix.lower()=='.json' else list(csv.DictReader(stream,delimiter='\t' if f.suffix.lower()=='.tsv' else ','))
        self.merge(data)
    def merge(self,data):
        self.flush()
        counts=collections.Counter(r.get('id') for r in data)
        ok={}
        for r in data:
            k=r.get('id');src=self.byid.get(k);old=self.edits.get(k,{})
            if not src or self.protected_dlc(src) or counts[k]!=1 or r.get('game',self.game.get())!=self.game.get() or not (r.get('dst') or '').strip():continue
            if old.get('dst','').strip() or r.get('src')!=old.get('src',src['src']):continue
            ok[k]=dict(game=self.game.get(),id=k,src=r['src'],dst=r['dst'])
        if not ok:return msg.showinfo(tr('没有匹配项','No matches'),tr('请核对作品、编号和原文。已填写的译文不会覆盖。','Check the game, ID and source. Existing translations are protected.'))
        if msg.askyesno(tr('导入复核','Review import'),tr(f'匹配 {len(ok)} 条，跳过 {len(data)-len(ok)} 条。是否导入？\n\n',f'Matched {len(ok)} rows, skipped {len(data)-len(ok)} rows. Import matches?\n\n')+'\n'.join(x['src'][:30]+' → '+x['dst'][:30] for x in list(ok.values())[:4])):
            self.edits.update(ok);save(self.draft,list(self.edits.values()));self.reload()
    def picture(self,write):
        if not self.row:return
        self.flush()
        src=self.base/self.row['image']
        if write:
            file=choose(fd.askopenfilename(filetypes=[('PNG','*.png')]))
            with Image.open(file) as a,Image.open(src) as b:
                ops.require(a.format=='PNG' and a.size==b.size,tr('请使用原尺寸 PNG，尺寸为 ','Keep the original PNG dimensions ')+str(b.size));a.verify()
            out=ops.asset_path(self.path,self.row['id'],'.png')
            if out.exists() and not msg.askyesno(tr('替换','Replace'),tr('覆盖上次导入的图片？','Replace the previously imported image?')):return
            shutil.copyfile(file,out);self.showrow(self.index)
        else:shutil.copyfile(src,choose(fd.asksaveasfilename(defaultextension='.png')))
    def help_codes(self):
        import symbols
        if not self.row:return
        text=self.src.get('1.0','end-1c')
        codes=symbols.symbols(text)
        dlg=tk.Toplevel(self.w);dlg.title(tr('特殊字符说明','Special characters'));dlg.transient(self.w);dlg.grab_set()
        p=panel(dlg,padx=20,pady=14);p.pack(fill='both',expand=True)
        label(p,tr('本条原文中的特殊字符','Special characters in this entry'),13,C,True)
        label(p,tr('点击左侧符号，把它原样插到译文光标处。变量的数量与顺序要和原文一致。','Select a symbol to insert it at the translation cursor. Keep the same count and order.'),10,wraplength=525)
        if not codes:
            label(p,tr('这条原文里没有识别到特殊字符。','No special characters detected in this entry.'))
        else:
            cv=tk.Canvas(p,bg=PAPER,width=540,height=min(385,len(codes)*72),highlightthickness=0)
            scroll=ttk.Scrollbar(p,command=cv.yview);scroll.pack(side='right',fill='y')
            cv.configure(yscrollcommand=scroll.set);cv.pack(fill='both',expand=True)
            inner=panel(cv)
            cv.create_window(0,0,anchor='nw',window=inner,width=536)
            for code in codes:
                display=code.replace('\x1b','ESC ').replace('\n',r'\n').replace('\r',r'\r').replace('\t',r'\t')
                def insert(c=code):
                    self.dst.insert('insert',c);self.dst.see('insert');dlg.destroy();self.dst.focus_set()
                row=panel(inner,'white',padx=6,pady=3);row.pack(fill='x',pady=3)
                b=button(row,display,insert);b.configure(font=('Consolas',12,'bold'),width=8,padx=2)
                label(row,symbols.describe(code)[0 if EN else 1],10,wraplength=390,justify='left')
            inner.update_idletasks()
            cv.configure(scrollregion=cv.bbox('all'))
            dlg.bind('<MouseWheel>',lambda e:cv.yview_scroll(-int(e.delta/120),'units'))
        dlg.bind('<Escape>',lambda e:dlg.destroy())
    def source(self):
        import source_view as sv
        r=self.row
        if not r:return
        self.flush()
        if r.get('image'):
            image=(self.base/r['image']).resolve()
            ops.require(image.is_relative_to(self.base.resolve()) and image.suffix.lower()=='.png' and image.is_file(),tr('缺少原图','Missing PNG'))
            os.startfile(image);return
        profile=catalog.active()['games'][self.game.get()]
        keys=sv.locations(r,profile)
        win=tk.Toplevel(self.w);win.title(tr('原文位置 · 只读','Source location · Read only'))
        p=panel(win,padx=20,pady=16);p.pack(fill='both',expand=True)
        label(p,r['src'][:140],11,C,True,wraplength=700)
        choice=ttk.Combobox(p,state='readonly',values=keys,width=75)
        choice.current(0);choice.pack(fill='x')
        address=label(p,'',10,C,wraplength=700)
        dump=tk.Text(p,font=('Consolas',11),width=67,height=16,bg=DARK,fg='#e2dbc9',padx=12,pady=10,wrap='none')
        dump.pack(fill='both',expand=True)
        dump.tag_configure('hit',foreground=DARK,background=GOLD)
        def display(e=None):
            key=choice.get()
            file,start,raw,offset,n,enc=sv.excerpt(self.roots,r,key,profile)
            address.config(text=str(file)+'\n'+key+'   /   0x%08X   /   %s   /   %d bytes'%(offset,enc,n))
            dump.config(state='normal');dump.delete('1.0','end')
            for i in range(0,len(raw),16):
                dump.insert('end',f'{i+start:08X}   ')
                for j,v in enumerate(raw[i:i+16]):
                    dump.insert('end',f'{v:02X} ',('hit',) if offset<=start+i+j<offset+n else ())
                dump.insert('end','\n')
            dump.config(state='disabled')
        choice.bind('<<ComboboxSelected>>',display)
        try:display()
        except Exception:win.destroy();raise
        def reveal():
            import subprocess
            f,_=sv.resolve(self.roots,choice.get())
            subprocess.Popen(['explorer.exe','/select,',str(f)])
        def copy():
            self.w.clipboard_clear();self.w.clipboard_append(address['text'])
        a=line(p)
        button(a,tr('在文件夹中显示','Show in folder'),reveal)
        button(a,tr('复制位置','Copy location'),copy)
    def media_request(self,kind,key,cues=None):
        import media_ai as ma
        self.flush()
        game=self.game.get()
        is_png=kind=='image'
        voice=kind=='voice'
        provider=self.cfg.get('media_provider',self.cfg.get('provider','OpenAI'))
        if provider not in ('OpenAI','OpenAI compatible'):provider='OpenAI'
        if is_png:
            r=self.byid[key]
            src=(self.base/r['image']).resolve()
            ops.require(src.is_relative_to(self.base.resolve()) and src.suffix.lower()=='.png','Invalid image')
        if not (is_png or voice):
            ops.require(cues,tr('请先选择带时间码的字幕轨。','Select a timed track first.'))
            for stamp,_ in cues:ma.interval(stamp)
        dlg=tk.Toplevel(self.w);dlg.title(tr('AI 素材处理','AI media'));dlg.grab_set()
        p=panel(dlg,padx=18,pady=14);p.pack(fill='both',expand=True)
        title={'image':tr('翻译并重绘当前贴图','Translate and edit texture'),'voice':tr('全片听写 · 保留原字幕','Full audio · keep existing tracks'),'subs':tr('翻译选中字幕轨','Translate selected track')}[kind]
        label(p,title,13,C,True)
        label(p,key,9,wraplength=490)
        name=ttk.Combobox(p,state='readonly',values=['OpenAI','OpenAI compatible']);name.set(provider);name.pack(fill='x')
        def field(label_text,v='',secret=False):
            label(p,label_text,9)
            e=ttk.Entry(p,width=59,show='*' if secret else '')
            e.insert(0,v);e.pack(fill='x');return e
        model=field(tr('语音模型 · 需支持 SRT','Speech model · requires SRT output') if voice else tr('主模型','Main model'),self.cfg.get('asr','whisper-1') if voice else self.cfg.get('media_model',self.cfg.get('model','') if self.cfg.get('provider')==provider else ''))
        if is_png:imodel=field(tr('图像工具模型 · 可留空','Image tool model · optional'),self.cfg.get('imodel',''))
        if not voice:lang=field(tr('目标语言','Target language'),self.cfg.get('language',tr('简体中文','English')))
        token=field(tr('密钥 · 不保存','API key · not saved'),secret=True)
        base=field(tr('兼容接口地址 · 仅自定义时填写','Base URL · compatible endpoints only'),self.cfg.get('base',''))
        ext=tk.StringVar()
        if voice:
            def pick_audio():
                path=choose(fd.askopenfilename(parent=dlg,filetypes=[('Audio','*.wav *.mp3 *.flac *.m4a *.ogg')]))
                ext.set(str(path))
            bar=line(p)
            button(bar,tr('选外置音频','External audio'),pick_audio)
            button(bar,tr('用内嵌音轨','Embedded audio'),lambda:ext.set(''))
            channel=ttk.Combobox(bar,state='readonly',width=11,values=tr(['混合','左声道','右声道'],['Mix','Left','Right']))
            channel.current(0);channel.pack(side='left')
            tk.Label(p,textvariable=ext,bg=PAPER,wraplength=470).pack()
            label(p,tr('上传整段音频，独立听写日语对白、旁白。不会因已有滚动字幕而跳过。','Sends the entire audio track, including dialogue during scrolling credits. Creates a separate Japanese transcript.'),wraplength=480)
        else:
            label(p,tr('规则 · 可为本次修改','Rules for this request'),9)
            rules=tk.Text(p,height=4,width=55,wrap='char');rules.pack(fill='x')
            rules.insert('1.0',self.cfg.get('rules',''))
        def send():
            n=name.get();url=base.get().strip()
            m=model.get().strip();secret=token.get().strip()
            if n=='OpenAI':secret=secret or os.environ.get('OPENAI_API_KEY','')
            ops.require(m and (n!='OpenAI' or secret),tr('请填写模型和密钥','Enter a model and API key'))
            route='audio/transcriptions' if voice else ('responses' if n=='OpenAI' else 'images/edits' if is_png else 'chat/completions')
            endpoint=ma.target(n,url,route)
            text=tr('整段音频','Full audio') if voice else tr('原始 PNG、译文和规则','Original PNG, target text and rules') if is_png else tr('本轨字幕和规则','Selected cues and rules')+f' ({(len(cues)+19)//20} requests)'
            external=Path(ext.get()) if ext.get() else None
            ch=channel.current() if voice else 0
            if voice:text+=' · '+channel.get()+'\n'+(str(external) if external else key)+'\n'
            if not msg.askyesno(title,text+' → '+endpoint.geturl()+'\n'+tr('可能产生 API 费用。继续？','API charges may apply. Continue?'),parent=dlg):return
            if voice:self.cfg['asr']=m
            else:
                language=lang.get().strip();guide=rules.get('1.0','end-1c');self.cfg['media_model']=m
                if is_png:
                    image_model=imodel.get().strip();self.cfg['imodel']=image_model
                    target=self.edits.get(key,{}).get('dst','')
            self.cfg['media_provider']=n
            save(CFG,self.cfg)
            dlg.destroy()
            folder=self.path/'AI'/__import__('hashlib').sha256(key.encode()).hexdigest()
            folder.mkdir(parents=True,exist_ok=True)
            tag=(('ext-' if external else 'movie-')+['mix-','left-','right-'][ch]) if voice else ''
            output=folder/(time.strftime('%Y%m%d-%H%M%S-')+tag+kind+('.png' if is_png else '.srt'))
            def job():
                if voice:
                    ma.store_track(output,ma.transcript(self.path,game,key,n,url,secret,m,external,ch))
                    return output
                if is_png:return ma.edit_texture(src,output,n,url,secret,m,image_model,language,guide,target)
                return ma.subtitles(cues,output,n,url,secret,m,language,guide)
            def preview(file):
                if not is_png:
                    if voice and external:
                        self.cfg.setdefault('audio_sources',{})[str(file)]=str(external)
                        save(CFG,self.cfg)
                    self.captions(key);return
                view=tk.Toplevel(self.w);view.title(title);view.grab_set()
                body=panel(view,padx=15,pady=15);body.pack()
                pair=line(body)
                for f,caption in [(src,tr('原图','Original')),(file,tr('候选','Candidate'))]:
                    side=panel(pair);side.pack(side='left',padx=5)
                    label(side,caption,10,C,True)
                    with Image.open(f) as image:
                        image.thumbnail((400,320))
                        pic=ImageTk.PhotoImage(image)
                    box=tk.Label(side,image=pic,bg='#302c27',width=400,height=320);box.pic=pic;box.pack()
                def apply():
                    dest=ops.asset_path(self.path,key,'.png')
                    if dest.exists() and not msg.askyesno(title,tr('替换现有暂存稿？','Replace staged PNG?'),parent=view):return
                    if dest.exists():shutil.copyfile(dest,file.with_suffix('.previous.png'))
                    shutil.copyfile(file,dest);view.destroy();self.showrow(self.index)
                bar=line(body)
                button(bar,tr('保留候选','Keep candidate'),view.destroy)
                button(bar,tr('打开目录','Open folder'),lambda:os.startfile(folder))
                button(bar,tr('确认暂存','Stage PNG'),apply,True)
            self.task(job,preview)
        button(line(p),tr('核对发送内容','Review request'),send,True)
    def captions(self,key):
        import source_view as sv
        import webbrowser
        g=self.game.get()
        win=tk.Toplevel(self.w);win.title(key)
        p=panel(win,padx=20,pady=16);p.pack(fill='both',expand=True)
        label(p,key,11,C,True)
        track=ttk.Combobox(p,state='readonly',width=68);track.pack(fill='x')
        box=tk.Listbox(p,exportselection=False,relief='flat',height=14,width=75,selectbackground='#68442e')
        box.pack(fill='both',expand=True,pady=8)
        data=[]
        lib=self.base/'tracks.js'
        if lib.is_file():
            data.extend(json.loads(lib.read_text('utf8').split('=',1)[1].strip().removesuffix(';')).get(g+'/'+key,[]))
        for row in sv.sidecars(g,[key],[*self.roots,self.path/'subtitles']).get(g+'/'+key,[]):
            if not any(t.get('cues')==row['cues'] for t in data):data.append(row)
        data.extend(self.cfg.get('srt',{}).get(str(self.path)+'/'+key,[]))
        folder=self.path/'AI'/__import__('hashlib').sha256(key.encode()).hexdigest()
        for file in sorted(folder.glob('*.srt')):
            try:items=sv.read_srt(file)
            except ValueError:continue
            data.append(dict(name=file.name,kind='voice' if file.stem.endswith('-voice') else 'subs',cues=items,file=file))
        def audio_for(entry):
            name=self.cfg.get('audio_sources',{}).get(str(entry.get('file','')))
            return Path(name) if name else None
        def compare_tracks():
            import media_ai as ma
            voices=[r for r in data if r.get('kind')=='voice']
            if not voices or not data or not any(x.get('kind')!='voice' for x in data):
                return msg.showinfo(tr('双轨对照','Compare tracks'),tr('先完成全片听写，再选择另一条字幕轨。','Transcribe the full audio, then select a different track.'))
            ref=data[track.current()]
            if ref.get('kind')=='voice':
                if len([x for x in data if x.get('kind')!='voice'])!=1:return msg.showinfo('SRT',tr('请先选择待对照的字幕轨。','Select the reference track first.'))
                ref=next(x for x in data if x.get('kind')!='voice')
            rows=ma.compare(ref['cues'],voices[-1]['cues'])
            viewer=tk.Toplevel(win);viewer.title(tr('原字幕与最新听写','Selected subtitles and latest transcript'));viewer.grab_set()
            wrap=panel(viewer,padx=16,pady=12);wrap.pack(fill='both',expand=True)
            label(wrap,tr('重叠只表示时间交叉，两轨的文字都保留。双击跳转原片。','Overlap means shared time only. Both texts are kept. Double-click to preview.'),wraplength=790)
            cols=('time','kind','words','other')
            grid=ttk.Treeview(wrap,columns=cols,show='headings',height=14)
            for col,title,width in zip(cols,tr(['开始','轨道','本条文字','同时段另一轨'],['Start','Track','This cue','Other track at this time']),[108,110,300,300]):
                grid.heading(col,text=title);grid.column(col,width=width)
            grid.pack(fill='both',expand=True)
            detail=tk.Text(wrap,height=6,width=80,wrap='char',bg='#fff9ee',relief='flat');detail.pack(fill='x',pady=8)
            for i,(_,side,stamp,text,other) in enumerate(rows):
                kind=tr('原字幕','Subtitle') if not side else tr('原声','Voice') if other else tr('仅原声','Voice only')
                grid.insert('','end',iid=str(i),values=(stamp.split(' -->')[0],kind,text.replace('\n',' '),' / '.join(other) or '—'))
            def select(e=None):
                if not grid.selection():return
                stamp,side,timecode,text,other=rows[int(grid.selection()[0])]
                detail.configure(state='normal');detail.delete('1.0','end')
                detail.insert('end',timecode+'\n'+text+'\n\n'+'\n'.join(other));detail.configure(state='disabled')
                return stamp
            def seek(e=None):
                stamp=select()
                if stamp is not None:
                    viewer.destroy();win.destroy();self.task(lambda:sv.player(self.path,g,key,stamp,audio_for(voices[-1])),webbrowser.open)
            def combine():
                if not msg.askyesno(tr('双轨草稿','Two-track draft'),tr('同时出现的两段文字将分行保留。请检查重复和行宽。生成独立草稿？','Overlap will keep both lines. Review duplicates and line length. Create a separate draft?'),parent=viewer):return
                items=ma.combine(ref['cues'],voices[-1]['cues'])
                dest=ma.store_track(folder/time.strftime('%Y%m%d-%H%M%S-combined.srt'),items)
                data.append(dict(name=dest.name,kind='combined',cues=items))
                viewer.destroy();refresh();review()
            button(line(wrap),tr('生成双轨复核稿','Create review draft'),combine,True)
            grid.bind('<<TreeviewSelect>>',select)
            grid.bind('<Double-1>',seek)
        def request(voice):
            cues=data[track.current()]['cues'] if data else None
            if not voice and not cues:return msg.showinfo('SRT',tr('请先关联或生成字幕。','Link or generate a track first.'))
            win.destroy()
            self.media_request('voice' if voice else 'subs',key,cues)
        def review():
            if not data:return
            import media_ai as ma
            entry=data[track.current()]
            viewer=tk.Toplevel(win);viewer.title(entry['name']);viewer.grab_set()
            wrap=panel(viewer,padx=14,pady=12);wrap.pack(fill='both',expand=True)
            edit=tk.Text(wrap,width=76,height=19,wrap='word',undo=True);edit.pack(fill='both',expand=True)
            edit.insert('1.0','\n\n'.join(str(i)+'\n'+t+'\n'+s for i,(t,s) in enumerate(entry['cues'],1)))
            def write(burn):
                items=sv.cues(edit.get('1.0','end-1c'))
                last=0
                for t,s in items:
                    a,b=ma.interval(t)
                    ops.require(a>=last and s.strip(),tr('检查重叠或空行','Check overlap or empty cues'))
                    last=b
                if burn:
                    if not msg.askyesno('SRT',tr('将当前字幕压入原片并暂存？原片不会修改。','Burn these cues into a staged copy? The original remains unchanged.'),parent=viewer):return
                    folder.mkdir(exist_ok=True,parents=True)
                    file=ma.store_track(folder/time.strftime('%Y%m%d-%H%M%S-reviewed.srt'),items)
                    viewer.destroy();win.destroy()
                    self.task(lambda:ops.movie(self.path,key,'subtitles',file),lambda p:msg.showinfo('OK',str(p)))
                else:ma.store_track(choose(fd.asksaveasfilename(parent=viewer,defaultextension='.srt')),items)
            buttons=line(wrap)
            button(buttons,tr('另存 SRT','Save SRT as'),lambda:write(False))
            button(buttons,tr('确认压制并暂存','Burn and stage'),lambda:write(True),True)
        def show(e=None):
            box.delete(0,'end')
            if not data:return
            for t,s in data[track.current()]['cues']:box.insert('end',t.split(' -->')[0]+'    '+s.replace('\n',' '))
            box.selection_set(0)
        def refresh():
            track['values']=[r['name'] for r in data]
            if data:track.current(len(data)-1)
            else:track.set(tr('未发现同名字幕，可关联 SRT','No matching subtitles. Link an SRT file.'))
            show()
        def link():
            f=choose(fd.askopenfilename(filetypes=[('SRT','*.srt')]))
            entry=dict(name=f.name,cues=sv.cues(f.read_text('utf-8-sig')))
            for t,_ in entry['cues']:sv.seconds(t)
            self.cfg.setdefault('srt',{}).setdefault(str(self.path)+'/'+key,[]).append(entry)
            save(CFG,self.cfg)
            data.append(entry);refresh()
        def play(e=None):
            if not box.curselection():return
            external=audio_for(data[track.current()])
            stamp=sv.seconds(data[track.current()]['cues'][box.curselection()[0]][0])
            win.destroy()
            for tool in ['moflex','ffmpeg']:
                if not shutil.which(tool):
                    self.settings()
                    return msg.showinfo(tr('缺少工具','Missing tool'),tool+tr(' 未配置，请添加工具目录。',' is missing. Add its folder in Settings.'))
            self.task(lambda:sv.player(self.path,g,key,stamp,external),webbrowser.open)
        track.bind('<<ComboboxSelected>>',show);box.bind('<Double-1>',play)
        a=line(p)
        button(a,tr('关联 SRT','Link SRT'),link)
        button(a,tr('跳到此处','Play from cue'),play,True)
        button(a,tr('编辑与压制','Edit & burn'),review)
        b=line(p)
        button(b,tr('全片听写','Transcribe full audio'),lambda:request(True))
        button(b,tr('翻译此轨','Translate track'),lambda:request(False))
        button(b,tr('双轨对照','Compare tracks'),compare_tracks)
        label(p,tr('首次定位会生成本地预览，需要 Moflex 与 FFmpeg。','First playback creates a local preview with Moflex and FFmpeg.'),9)
        refresh()
    def video(self):
        self.page(3,tr('视频与字幕','Movies'))
        label(self.stage,tr('选择视频后可导出 AVI，在外部剪辑完成后导入。字幕压制支持布局 6 的 400 × 240 视频。','Export an AVI to edit externally, then import the finished clip. SRT burn-in supports 400 × 240 movies with layout 6.'),wraplength=710)
        films=list(catalog.active()['movies'][self.game.get()])
        box=tk.Listbox(self.stage,exportselection=False,relief='flat',bg='#fffaf0',selectbackground='#674426',font=('Consolas',12),activestyle='none')
        box.pack(fill='both',expand=True,pady=12)
        if films:box.insert('end',*['  %02d    %s'%(i+1,v) for i,v in enumerate(films)]);box.selection_set(0)
        else:
            box.pack_forget()
            label(self.stage,tr('此工程未找到视频，请检查源目录和索引。','No movies were found. Check the source folder and project index.'),11,C,True)
            return
        def run(mode):
            if not box.curselection():return
            key=films[box.curselection()[0]]
            f=choose(fd.asksaveasfilename(defaultextension='.avi') if mode=='export' else fd.askopenfilename(filetypes=[(tr('字幕','Subtitles'),'*.srt')] if mode=='subtitles' else [(tr('视频','Movie'),'*.mp4 *.avi *.moflex')]))
            self.task(lambda:ops.movie(self.path,key,mode,f),lambda p:msg.showinfo(tr('完成','Done'),str(p)))
        a=line(self.stage)
        for title,mode in [(tr('导出 AVI','Export AVI'),'export'),(tr('导入成片','Import video'),'import'),(tr('压制 SRT 字幕','Burn SRT'),'subtitles')]:button(a,title,lambda v=mode:run(v))
        def select_cue(e=None):
            if box.curselection():self.captions(films[box.curselection()[0]])
        box.bind('<Double-1>',select_cue)
        button(a,tr('字幕与 AI','Tracks & AI'),select_cue,True)
        button(a,tr('字幕编辑 · 网页版','Subtitles · Web'),self.browser)
    def build(self):
        self.page(4,tr('构建与打包','Build & Pack'))
        g=self.game.get()
        ready=[r for k,r in self.edits.items() if r['dst'].strip() and self.byid.get(k,{}).get('kind') in ('system','credits','story') and (g!='JFS' or self.byid[k]['kind']=='story') and (g=='JFS' or k.rsplit(':',1)[0] in catalog.active()['games'][g]['tables'])]
        if g=='JFS':
            ready.extend(r for k,r in self.edits.items() if r['dst'].strip() and self.byid.get(k,{}).get('kind')=='dlc' and not self.protected_dlc(self.byid[k]))
        n=sum(bool(r['dst'].strip()) for r in self.edits.values())
        label(self.stage,tr('01    确认写入内容','01    Review changes'),13,C,True)
        stats=panel(self.stage,'#e8dfcd',pady=9);stats.pack(fill='x',pady=8)
        for title,value in [(tr('可写入译文','Writable rows'),len(ready)),(tr('跳过','Skipped rows'),n-len(ready)),(tr('暂存资源','Staged assets'),len(list((self.path/'edits').glob('*'))))]:
            cell=panel(stats,stats['bg'],padx=16)
            cell.pack(side='left',expand=True,fill='both')
            label(cell,f'{value:,}',18,'#654323',True)
            label(cell,title,10,'#4b4031')
        label(self.stage,tr('支持系统表、剧情、片尾及《逃出死地》前八篇 DLC。标题自动同步，事件调用只读。追加内容单独输出，补字时请同时使用本体字库。','Supports tables, story, credits and Escape from Certain Death DLC 1–8. Titles sync automatically. Calls are protected. Use the separate DLC output with any generated base fonts.'),wraplength=700)
        a=line(self.stage)
        def make(text):
            def job():
                with tempfile.TemporaryDirectory() as t:
                    f=Path(t)/'draft.json';save(f,ready if text else [])
                    return ops.build(g,self.roots,self.path/time.strftime('Build-%Y%m%d-%H%M%S'),f,self.path/'edits')
            self.task(job,lambda p:(self.build(),os.startfile(p)))
        button(a,tr('构建译文与资源','Build translation'),lambda:make(True),True)
        button(a,tr('仅构建资源','Assets only'),lambda:make(False))
        panel(self.stage,'#c7b795',height=1).pack(fill='x',pady=12)
        label(self.stage,tr('02    构建历史','02    Build history'),13,C,True)
        box=tk.Listbox(self.stage,exportselection=False,relief='flat',bg='#fffaf0',selectbackground='#674426',font=('Consolas',12),activestyle='none')
        box.pack(fill='both',expand=True,pady=10)
        paths=sorted(self.path.glob('Build-*/'+ops.TITLES[g]+'/romfs'),reverse=True)
        if g=='JFS':
            paths+=sorted((p for p in self.path.glob('Build-*/'+dlc.TITLE+'/romfs') if not (p.parent.parent/ops.TITLES[g]/'romfs').exists()),reverse=True)
        if paths:box.insert('end',*[p.parent.parent.name for p in paths]);box.selection_set(0)
        if not paths:box.pack_forget()
        if not paths:label(self.stage,tr('暂无历史，请先构建一个版本。','Build your first version to see it here.'),10,'#705533')
        if not paths:box.insert('end',tr('   还没有构建记录。首次构建成功后，可在这里找到输出目录。','   No builds yet. Finished builds will appear here.'));box.configure(state='disabled')
        def pack():
            if box.curselection():
                p=paths[box.curselection()[0]]
                if (p.parent.parent/dlc.TITLE).is_dir():
                    os.startfile(p.parent.parent)
                    return msg.showinfo('DLC',tr('本体与追加内容分开输出，请分别取用。','Use the separate base and DLC folders.'))
                file=choose(fd.asksaveasfilename(defaultextension='.app',filetypes=[('APP','*.app'),('CCI','*.3ds')]))
                self.task(lambda:ops.pack(self.path,p,file),lambda _:msg.showinfo(tr('完成','Done'),str(file)))
        a=line(self.stage)
        button(a,tr('打开工程目录','Open folder'),lambda:os.startfile(self.path))
        if (self.path/'hdr').exists() and paths:button(a,tr('将选中版本打包为镜像','Pack selected build'),pack)
        elif not (self.path/'hdr').exists():label(self.stage,tr('从文件夹建立的工程只生成 RomFS 覆盖文件。','Folder projects create RomFS overlays only.'),9)
    def settings(self):
        self.page(5,tr('索引与设置','Settings'))
        label(self.stage,tr('定位索引    /    ','Index    /    ')+catalog.active()['version'],12,C,True)
        label(self.stage,tr('默认直接扫描游戏文件。导入补充索引后请新建工程。含原文的导出文件请仅供本地使用。','Direct scanning is enabled by default. Create a new project to use a new index. Keep exports with source text private.'))
        a=line(self.stage)
        button(a,tr('导入索引','Import index'),lambda:self.install(choose(fd.askopenfilename(filetypes=[(tr('索引','Index'),'*.aotindex')]))))
        def export():
            include=self.path and not self.example and msg.askyesno(tr('导出','Export'),tr('包含本地原文？','Include local source text?'))
            catalog.export(choose(fd.asksaveasfilename(defaultextension='.aotindex')),self.base if include else None)
        if catalog.current():button(a,tr('导出索引','Export index'),export)
        label(self.stage,tr('外部工具','External tools'),13,C,True)
        for name,desc in [('3dstool',tr('镜像解包与打包','Unpack and rebuild images')),('makerom',tr('生成 3DS 镜像','Create 3DS images')),('moflex',tr('视频导入与导出','Import and export movies')),('ffmpeg',tr('视频转码与压制','Transcode video and burn subtitles'))]:
            row=panel(self.stage,'#e9e0cd',padx=14,pady=4);row.pack(fill='x',pady=4)
            label(row,name+'     /     '+desc,10,C,True)
            label(row,shutil.which(name) or tr('未配置 · 不影响从 RomFS 提取文本','Not configured · Optional for RomFS extraction'),9,'#516975',wraplength=690)
        def add():
            path=choose(fd.askdirectory(title=tr('选择工具所在文件夹','Choose a folder containing the tool')))
            self.cfg.setdefault('tools',[]).insert(0,str(path));save(CFG,self.cfg);self.paths();self.settings()
        button(line(self.stage),tr('添加工具目录','Add tool folder'),add,True)
    def install(self,f):
        doc=catalog.load(f)
        if doc.get('texts') and msg.askyesno(tr('随附原文','Included text'),tr('在独立目录打开随附原文？','Open the included text in a separate folder?')):
            import webbrowser
            out=choose(fd.askdirectory())/time.strftime('Studio-%Y%m%d-%H%M%S')
            webbrowser.open(catalog.open_texts(f,out).as_uri());return
        if msg.askyesno(tr('启用索引','Activate index'),tr('启用 ','Activate ')+doc['version']+tr(' 并关闭当前工程？',' and close the current project?')):
            self.flush();catalog.install(f);self.path=None;self.settings()
    def translate(self):
        self.flush()
        rows=[]
        for i,r in enumerate(self.view[self.index:],self.index):
            v=self.edits.get(r['id'],{})
            src=v.get('src',r['src'])
            if not src.strip() or v.get('dst','').strip() or r['kind']=='events' or self.protected_dlc(r):continue
            item=dict(game=self.game.get(),id=r['id'],src=src,kind=r['kind'])
            if r['kind']=='story':
                for field,seq in [('before',self.view[max(0,i-2):i]),('after',self.view[i+1:i+3])]:
                    item[field]=[a['src'] for a in seq if a['id'].split('_')[0]==r['id'].split('_')[0]]
            rows.append(item)
            if len(rows)>=20:break
        if not rows:return msg.showinfo(tr('AI 翻译','AI translation'),tr('当前条目往后没有待译内容。','No untranslated rows remain in this selection.'))
        dlg=tk.Toplevel(self.w);dlg.title(tr('AI 翻译','AI translation'));dlg.grab_set()
        p=panel(dlg,padx=18,pady=12);p.pack(fill='both',expand=True)
        label(p,tr(f'翻译当前筛选中的 {len(rows)} 条待译文本',f'Translate {len(rows)} filtered rows'),13,C,True)
        name=ttk.Combobox(p,state='readonly',values=list(ai.providers));name.set(self.cfg.get('provider','Ollama'));name.pack(fill='x')
        def field(s,k,v=''):
            label(p,s,9)
            e=ttk.Entry(p,width=58,show='*' if k=='key' else '')
            if k!='key':e.insert(0,self.cfg.get(k,v))
            e.pack(fill='x');return e
        model=field(tr('模型名称','Model'),'model')
        lang=field(tr('目标语言','Target language'),'language',tr('简体中文','English'))
        token=field(tr('API 密钥 · 不保存，本地模型可留空','API key · Not saved. Leave blank for local models.'),'key')
        base=field(tr('仅自定义兼容接口需要填写地址','Base URL for compatible endpoints only'),'base')
        label(p,tr('翻译规则 · 随设置保存','Translation rules · Saved with preferences'),10,C,True)
        rules=tk.Text(p,width=61,height=5,wrap='char',relief='flat');rules.pack(fill='x')
        rules.insert('1.0',self.cfg.get('rules',tr('先通读整批原文。相邻行可能属于不同分支，勿臆断说话者。保留人物关系、语气、停顿及线索。选项与回答呼应。菜单简洁，操作和效果准确。仅翻译确认的图中文字。复核数字、否定、称呼和遗漏。','Read the entire batch first. Adjacent lines may belong to different branches. Do not assume who is speaking. Preserve relationships, tone, pauses and clues. Match choices with replies. Keep menu labels concise and accurate. Translate confirmed image text only. Verify numbers, negatives, names and omissions.')))
        second=tk.BooleanVar();tk.Checkbutton(p,text=tr('增加一次译后复核','Run a second review pass'),variable=second,bg=PAPER).pack(anchor='w')
        def send():
            n=name.get();url,_=ai.endpoint(n,base.get())
            ops.require(model.get().strip(),tr('请输入模型名称','Enter a model name'))
            self.cfg.update(provider=n,model=model.get(),language=lang.get(),base=base.get(),rules=rules.get('1.0','end-1c'))
            save(CFG,self.cfg)
            if not msg.askyesno(tr('确认发送','Confirm request'),tr(f'将发送 {len(rows)} 条原文、相邻剧情与规则至\n{url.geturl()}',f'Send {len(rows)} source rows, nearby dialogue and rules to\n{url.geturl()}'),parent=dlg):return
            args=(n,model.get(),token.get(),base.get(),second.get());dlg.destroy()
            def job():
                with tempfile.TemporaryDirectory() as tmp:
                    out=Path(tmp)/'result.json'
                    ai.translate(dict(rows=rows,language=self.cfg['language'],rules=self.cfg['rules']),out,*args)
                    return json.loads(out.read_bytes())
            self.task(job,self.merge)
        button(line(p),tr('检查地址并发送','Check destination and send'),send,True)

if __name__=='__main__':
    if sys.argv[1:]==['--self-test']:
        import rebuild,extract,fonts
        if not (Path(__file__).parent/'studio.html').is_file() or len(dlc.CALLS)!=9:
            raise SystemExit(1)
        if rebuild.script(bytes([4,2,0,65,0]),{0:('A','BC')})!=bytes([4,3,0,66,67,0]):
            raise SystemExit(2)
        raise SystemExit(0)
    import ctypes
    ctypes.windll.user32.SetProcessDPIAware()
    root=TkinterDnD.Tk()
    app=Studio(root)
    if len(sys.argv)==2:root.after(100,lambda:app.drop(Path(sys.argv[1]).resolve()))
    root.mainloop()
