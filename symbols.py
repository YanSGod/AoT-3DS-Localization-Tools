"""Bilingual notes for the original control sequences."""
import re
PATTERN=r'\x1b.|%%|%(?:\d+\$)?[-+ #0-9.]*(?:ls|[sdifuxX])|\{[\w.]+\}|</?[\w]+[^>]*>|\\[A-Za-z]+\[\d+\]'
SCAN=PATTERN+r'|\r\n|[\n\r\tｧ-ｴﾆ-ﾐ□●★※×]'
def describe(code):
    if code in ('\r\n','\n','\r'):return ('Line break. Preserve its position, including a final break.','换行。留意句末换行，勿随意删行。')
    if code=='\t':return ('Tab for alignment. Keep it intact.','制表符，用于对齐，原样保留。')
    if code=='%%':return ('Displays a literal percent sign. Keep both characters.','显示一个百分号。保留两个百分号。')
    if code.startswith('%'):
        if code.endswith('s'):
            return ('Wide text inserted at runtime, e.g. a player name. Keep the lowercase l.','运行时插入宽字符串，如玩家名。保留小写字母 l。') if code.endswith('ls') else ('Text inserted at runtime, e.g. an item or character name.','运行时填入文字，如道具名或人物名。')
        m=re.fullmatch(r'%(0?)(\d*)(?:\.(\d+))?[diu]',code)
        if m:
            pad,width,digits=m.groups()
            if digits or (pad and width):
                n=int(digits or width)
                if n<30:return (f'Integer with at least {n} digits. 7 → {7:0{n}d}.',f'整数至少显示 {n} 位，不足补零。7 → {7:0{n}d}。')
            if width:return (f'Integer, minimum field width {width}. Spaces align columns.',f'整数，字段最少占 {width} 位，不足用空格对齐。')
            return ('An integer supplied by the game, e.g. a count or duration.','由游戏填入整数，例如数量或时间。')
        return ('Numeric format. Preserve all flags and digits.','数值格式。保留所有标记和数字。')
    if code=='\x1bｲ':return ('Start text color emphasis. Keep the invisible ESC byte.','开始文字颜色强调。保留不可见的 ESC 控制符。')
    if code=='\x1bｳ':return ('End text color emphasis. Keep the invisible ESC byte.','结束文字颜色强调。保留不可见的 ESC 控制符。')
    if len(code)==1 and 'ｧ'<=code<='ｴ':return ('May represent a button or stick in a control hint. Keep the original symbol.','在操作提示里可能代表按键或摇杆。原样保留。')
    if len(code)==1 and 'ﾆ'<=code<='ﾐ':return ('May mark a change of text style. Keep the symbol near the same phrase.','可能用于切换文字样式，保留在对应词语旁。')
    if code in '□●★※×':return ('Visible symbol. Check its role in context, such as a bullet, marker or count.','可见符号，结合上下文判断是项目符号、标记还是数量符号。')
    return ('Control sequence, tag or variable. Keep the exact spelling and order.','控制序列、标签或变量。保留原写法和顺序。')
def symbols(text):
    return list(dict.fromkeys(re.findall(SCAN,text)))
