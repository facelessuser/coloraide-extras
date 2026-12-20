_S='content'
_R='swatch'
_Q='transparent'
_P='pycon_sessions'
_O='SESSIONS'
_N='pycon'
_M='playground'
_L='gamut'
_K='session_name'
_J='play'
_I='session'
_H='exceptions'
_G='highlight'
_F='eval'
_E='<string>'
_D='class'
_C=None
_B=False
_A=True
import xml.etree.ElementTree as Etree
from collections.abc import Sequence,Mapping
from typing import NamedTuple
import ast
from io import StringIO
import sys,re
from functools import partial
from pygments import highlight
from pygments.lexers import get_lexer_by_name
from pygments.formatters import find_formatter_class
from coloraide import Color
from coloraide.interpolate import Interpolator,normalize_domain
from coloraide import algebra as alg
try:from coloraide_extras.everything import ColorAll
except ImportError:from coloraide.everything import ColorAll
WEBSPACE='srgb'
AST_BLOCKS=ast.If,ast.For,ast.While,ast.Try,ast.With,ast.FunctionDef,ast.ClassDef,ast.AsyncFor,ast.AsyncWith,ast.AsyncFunctionDef,ast.Match,ast.TryStar
RE_INIT=re.compile('^\\s*#\\s*pragma:\\s*init\\n(.*?)#\\s*pragma:\\s*init\\n',re.DOTALL|re.I)
RE_COLOR_START=re.compile('(?i)(?:\\b(?<![-#&$])(?:color|hsla?|lch|lab|hwb|rgba?)\\(|\\b(?<![-#&$])[\\w]{3,}(?![(-])\\b|(?<![&])#)')
LIVE_INIT='\nfrom coloraide import *\nimport coloraide\ntry:\n    import coloraide_extras\n    from coloraide_extras.everything import ColorAll as Color\nexcept ImportError:\n    from coloraide.everything import ColorAll as Color\n'
template='<div class="playground" id="__playground_{el_id}">\n<div class="playground-results" id="__playground-results_{el_id}">\n{results}\n</div>\n<div class="playground-code hidden" id="__playground-code_{el_id}" session="{session}" data-search-exclude>\n<form autocomplete="off">\n<pre class="playground-inputs" id="__playground-inputs_{el_id}" spellcheck="false">{raw_source}</pre>\n</form>\n</div>\n<div class="playground-footer" data-search-exclude>\n<hr>\n<button id="__playground-edit_{el_id}" class="playground-edit" title="Edit the current snippet">Edit</button>\n<button id="__playground-share_{el_id}" class="playground-share" title="Copy URL to current snippet">Share</button>\n<button id="__playground-run_{el_id}" class="playground-run hidden" title="Run code (Ctrl + Enter)">Run</button>\n<button id="__playground-cancel_{el_id}" class="playground-cancel hidden" title="Cancel edit (Escape)">Cancel</button>\n<div class=\'spacer\'></div>\n<div class=\'footer-status\'>\n<span class=\'session\'>{session}</span>\n<span class=\'gamut\'>Gamut: {gamut}</span>\n</div>\n</div>\n</div>'
code_id=0
if _O not in globals()or not globals()[_O]:
    SESSIONS={}
    class Ramp(list):0
    class Steps(list):0
    class Row(list):0
    class Wheel(Steps):
        def __init__(self,iterable):
            if not hasattr(iterable,'__len__'):iterable=[*iterable]
            if len(iterable)not in(3,6,12,24,48):raise ValueError('Wheel only supports iterables of length 3, 6, 12, 24, or 48')
            super().__init__(iterable)
    class ColorTuple(NamedTuple):string:str;color:ColorAll
    class AtomicString(str):0
    class Break(Exception):0
    class Continue(Exception):0
    HtmlRow=Row;HtmlSteps=Steps;HtmlGradient=Ramp
def reset():SESSIONS.clear()
def _escape(txt):txt=txt.replace('&','&amp;');txt=txt.replace('<','&lt;');txt=txt.replace('>','&gt;');return txt
class StreamOut:
    def __init__(self):self.old=sys.stdout;self.stdout=StringIO();sys.stdout=self.stdout
    def read(self):
        value=''
        if self.stdout is not _C:self.stdout.flush();value=self.stdout.getvalue();self.stdout=StringIO();sys.stdout=self.stdout
        return value
    def __enter__(self):return self
    def __exit__(self,type,value,traceback):sys.stdout=self.old;self.old=_C;self.stdout=_C
def get_colors(result):
    domain=[]
    if isinstance(result,AtomicString):yield find_colors(result)
    if isinstance(result,Row):yield Row([ColorTuple(c.serialize(),c.clone())if isinstance(c,Color)else ColorTuple(c,ColorAll(c))for c in result])
    elif isinstance(result,(Wheel,Steps,Ramp)):t=type(result);yield t([c.clone()if isinstance(c,Color)else ColorAll(c)for c in result])
    elif isinstance(result,Color):yield[ColorTuple(result.serialize(),result.clone())]
    elif isinstance(result,Interpolator):
        if result._domain:domain=result._domain;result.domain(normalize_domain(result._domain))
        grad=Ramp(result.steps(steps=5,max_delta_e=2.3))
        if domain:result._domain=domain;domain=[]
        yield grad
    elif isinstance(result,str):
        try:yield[ColorTuple(result,ColorAll(result))]
        except Exception:0
    elif isinstance(result,(list,tuple)):
        for r in result:
            for x in get_colors(r):
                if x:yield x
def find_colors(text):
    colors=[]
    for m in RE_COLOR_START.finditer(text):
        start=m.start();mcolor=ColorAll.match(text,start=start)
        if mcolor is not _C:colors.append(ColorTuple(text[mcolor.start:mcolor.end],mcolor.color))
    return colors
def evaluate_with(node,g,loop,index=0):
    l=len(node.items)-1;withitem=node.items[index]
    if withitem.context_expr:
        with eval(compile(ast.Expression(withitem.context_expr),_E,_F),g)as w:
            g[withitem.optional_vars.id]=w
            if index<l:evaluate_with(node,g,loop,index+1)
            else:
                for n in node.body:yield from evaluate(n,g,loop)
    else:
        with eval(compile(ast.Expression(withitem.context_expr),_E,_F),g):
            if index<l:evaluate_with(node,g,loop,index+1)
            else:
                for n in node.body:yield from evaluate(n,g,loop)
def compare_match(s,g,node):
    if isinstance(node,ast.MatchOr):
        for pattern in node.patterns:
            if compare_match(s,g,pattern):return _A
    elif isinstance(node,ast.MatchValue):p=eval(compile(ast.Expression(node.value),_E,_F),g);return s==p
    elif isinstance(node,ast.MatchSingleton):return s is node.value
    elif isinstance(node,ast.MatchSequence):
        if isinstance(s,Sequence):
            star=isinstance(node.patterns[-1],ast.MatchStar);l1,l2=len(s),len(node.patterns)
            if star and l1>=l2-1 or l1==l2:
                for(e,p)in enumerate(node.patterns[:-1]if star else node.patterns):
                    if not compare_match(s[e],g,p):return _B
                if star and node.patterns[-1].name:g[node.patterns[-1].name]=s[l2-1:]
                return _A
        return _B
    elif isinstance(node,ast.MatchMapping):
        if isinstance(s,Mapping):
            star=node.rest;l1,l2=len(s),len(node.patterns)
            if star and l1>=l2 or l1==l2:
                keys=set()
                for(kp,vp)in zip(node.keys,node.patterns):
                    key=eval(compile(ast.Expression(kp),_E,_F),g);keys.add(key)
                    if key not in s:return _B
                    if not compare_match(s[key],g,vp):return _B
                if star:g[star]={k:v for(k,v)in s.items()if k not in keys}
                return _A
        return _B
    elif isinstance(node,ast.MatchClass):
        name=g.get(node.cls.id,_C)
        if name is _C:raise NameError(f"name '{node.cls.id}' is not defined")
        if not isinstance(s,name):return _B
        ma=getattr(s,'__match_args__',());l1=len(ma);l2=len(node.patterns)
        if l1<l2:raise TypeError(f"{name}() accepts {l1} positional sub-patterns ({l2} given)")
        for(e,p)in enumerate(node.patterns):
            if not hasattr(s,ma[e]):return _B
            if not compare_match(getattr(s,ma[e]),g,p):return _B
        for(a,p)in zip(node.kwd_attrs,node.kwd_patterns):
            if not hasattr(s,a):return _B
            if not compare_match(getattr(s,a),g,p):return _B
        return _A
    elif isinstance(node,ast.MatchAs):
        if node.name is not _C:g[node.name]=s
        if node.pattern:return compare_match(s,g,node.pattern)
        return _A
    raise RuntimeError(f"Unknown Match pattern {node!s}")
def evaluate_except(node,e,g,loop=_B):
    for n in node.handlers:
        if n.name:g[n.name]=e
        if n.type is _C:
            for ne in n.body:yield from evaluate(ne,g,loop)
            break
        elif isinstance(e,eval(compile(ast.Expression(n.type),_E,_F),g)):
            for ne in n.body:yield from evaluate(ne,g,loop)
            break
    else:raise
def evaluate(node,g,loop=_B):
    if loop and isinstance(node,ast.Break):raise Break
    if loop and isinstance(node,ast.Continue):raise Continue
    if isinstance(node,ast.Expr):_eval=ast.Expression(node.value);yield eval(compile(_eval,_E,_F),g)
    elif isinstance(node,ast.If):
        if eval(compile(ast.Expression(node.test),_E,_F),g):
            for n in node.body:yield from evaluate(n,g,loop)
        elif node.orelse:
            for n in node.orelse:yield from evaluate(n,g,loop)
    elif isinstance(node,ast.While):
        while eval(compile(ast.Expression(node.test),_E,_F),g):
            try:
                for n in node.body:yield from evaluate(n,g,_A)
            except Break:break
            except Continue:continue
        else:
            for n in node.orelse:yield from evaluate(n,g,loop)
    elif isinstance(node,ast.For):
        for x in eval(compile(ast.Expression(node.iter),_E,_F),g):
            if isinstance(node.target,ast.Tuple):
                for(e,t)in enumerate(node.target.dims):g[t.id]=x[e]
            else:g[node.target.id]=x
            try:
                for n in node.body:yield from evaluate(n,g,_A)
            except Break:break
            except Continue:continue
        else:
            for n in node.orelse:yield from evaluate(n,g,loop)
    elif isinstance(node,ast.Try):
        try:
            for n in node.body:yield from evaluate(n,g,loop)
        except Exception as e:yield from evaluate_except(node,e,g,loop)
        else:
            for n in node.orelse:yield from evaluate(n,g,loop)
        finally:
            for n in node.finalbody:yield from evaluate(n,g,loop)
    elif isinstance(node,ast.TryStar):
        try:
            for n in node.body:yield from evaluate(n,g,loop)
        except ExceptionGroup as e:
            for n in node.handlers:
                if n.name:g[n.name]=e
                m,e=e.split(eval(compile(ast.Expression(n.type),_E,_F),g))
                if m is not _C:
                    for ne in n.body:yield from evaluate(ne,g,loop)
                if e is _C:break
            if e is not _C:raise e
        except Exception as e:yield from evaluate_except(node,e,g,loop)
        else:
            for n in node.orelse:yield from evaluate(n,g,loop)
        finally:
            for n in node.finalbody:yield from evaluate(n,g,loop)
    elif isinstance(node,ast.Match):
        s=eval(compile(ast.Expression(node.subject),_E,_F),g)
        for c in node.cases:
            if compare_match(s,g,c.pattern):
                if not c.guard or eval(compile(ast.Expression(c.guard),_E,_F),g):
                    for n in c.body:yield from evaluate(n,g,loop)
                    break
    elif isinstance(node,ast.With):yield from evaluate_with(node,g,loop)
    else:_exec=ast.Module([node],[]);exec(compile(_exec,_E,'exec'),g);yield _C
def execute(cmd,no_except=_A,inline=_B,init='',g=_C):
    A='\n';console='';colors=[]
    if g is _C:g={}
    if not g:
        g['Ramp']=Ramp;g['Steps']=Steps;g['Row']=Row;g['Wheel']=Wheel;g['HtmlRow']=HtmlRow;g['HtmlSteps']=HtmlSteps;g['HtmlGradient']=HtmlGradient
        if init:execute(init.strip(),g=g)
    m=RE_INIT.match(cmd)
    if m:block_init=m.group(1);src=cmd[m.end():];execute(block_init,g=g)
    else:src=cmd
    lines=src.split(A)
    try:tree=ast.parse(src)
    except Exception as e:
        if no_except:
            if not inline:from pymdownx.superfences import SuperFencesException;raise SuperFencesException from e
            else:from pymdownx.inlinehilite import InlineHiliteException;raise InlineHiliteException from e
        import traceback;return f"{traceback.format_exc()}",colors
    last=-1
    for node in tree.body:
        result=[];start=node.lineno;end=node.end_lineno;stmt=[];command=''
        for(i,line)in enumerate(lines[start-1:end],0):
            if line!=last:
                if i==0:stmt.append('>>> '+line)
                else:stmt.append('... '+line)
            last=line
        if stmt:command+=A.join(stmt)
        if isinstance(node,AST_BLOCKS):command+='\n... '
        try:
            with StreamOut()as s:
                for x in evaluate(node,g):
                    text=s.read()
                    if text:result.append(AtomicString(text))
                    result.append(x)
                console+=command
        except Exception as e:
            if no_except:
                if not inline:from pymdownx.superfences import SuperFencesException;raise SuperFencesException from e
                else:from pymdownx.inlinehilite import InlineHiliteException;raise InlineHiliteException from e
            import traceback;console+=f"{command}\n{traceback.format_exc()}";break
        result_text=A
        for r in result:
            if r is _C:continue
            for clist in get_colors(r):
                if clist:colors.append(clist)
            result_text+='{}{}'.format(repr(r)if isinstance(r,str)and not isinstance(r,AtomicString)else str(r),A if not isinstance(r,AtomicString)else'')
        if stmt:console+=result_text
    return console,colors
def colorize(src,lang,**options):HtmlFormatter=find_formatter_class('html');lexer=get_lexer_by_name(lang,**options);formatter=HtmlFormatter(cssclass=_G,wrapcode=_A);return highlight(src,lexer,formatter).strip()
def color_command_validator(language,inputs,options,attrs,md):
    valid_inputs={_H,_J}
    if not hasattr(md,_P):md.pycon_sessions={}
    for(k,v)in inputs.items():
        if k==_I:
            if v not in md.pycon_sessions:md.pycon_sessions[v]={}
            options[_K]=v;options[_I]=md.pycon_sessions[v];continue
        if k in valid_inputs:options[k]=_A;continue
        attrs[k]=v
    return _A
def color_command_reset(md):
    if hasattr(md,_P):md.pycon_sessions.clear()
def _color_command_console(colors,gamut=WEBSPACE):
    C='</div>';B=' ';A='<div class="swatch-bar">{}</div>';el='';bar=_B;values=[]
    for item in colors:
        is_grad=isinstance(item,HtmlGradient);is_steps=isinstance(item,Steps);is_wheel=isinstance(item,Wheel);l=len(item)if is_wheel else 0
        if is_wheel:
            if l>=48:freq=16;offset=24
            elif l>=24:freq=8;offset=12
            elif l>=12:freq=4;offset=6
            elif l>=6:freq=2;offset=3
            else:freq=1;offset=1
            extra_rings_start='';extra_rings_end='';primary=item[::freq][2::-1];color_rings=[primary]
            if l>=6:extra_rings_start='<div class="secondary"><div class="secondary-inner">';extra_rings_end='</div></div>';secondary=(item[offset::freq]+[item[offset//3]])[2::-1];color_rings.append(secondary)
            if l>=12:extra_rings_start='<div class="tertiary">'+extra_rings_start;extra_rings_end+=C;tertiary=item[::offset//6][11::-1];color_rings.append(tertiary)
            if l>=24:extra_rings_start='<div class="tertiary2">'+extra_rings_start;extra_rings_end+=C;color_rings.append(item[::offset//12][23::-1])
            if l>=48:extra_rings_start='<div class="tertiary3">'+extra_rings_start;extra_rings_end+=C;color_rings.append(item[47::-1])
            color_stops=''
            for(i,rcolors)in enumerate(color_rings,1):
                total=len(rcolors);percent=100/total;current=percent;last=-1;stops=[]
                for(e,color)in enumerate(rcolors):
                    color.fit();color_str=color.convert(gamut).serialize()
                    if current:
                        stops.append(f"{color_str} {last!s}%");stops.append(f"{color_str} {current!s}%");last=current
                        if e<total-1:current+=percent
                        else:current=100
                    else:stops.append(color_str)
                color_stops+='--color-wheel-stops{}: {};'.format(i,','.join(stops))
            color_wheel='<div class="color-wheel" style="{}"><div class="wheel">\n{}<div class="primary"><div class="primary-inner"></div></div></div></div>{}'.format(color_stops,extra_rings_start,extra_rings_end);el+=color_wheel
        elif is_grad or is_steps:
            last=0;l=len(item)
            if is_steps:percents=(p for p in alg.linspace(0,100,l+1));last=next(percents)
            if bar:el+=A.format(B.join(values));values=[]
            sub_el1='<div class="swatch-bar"><span class="swatch swatch-gradient">{}</span></div>';style='--swatch-stops: ';stops=[]
            for(e,color)in enumerate(item):
                color.fit();color_str=color.convert(gamut).serialize()
                if is_steps:
                    stops.append(f"{color_str} {last!s}%")
                    if e<l-1:last=next(percents)
                    stops.append(f"{color_str} {last!s}%")
                else:stops.append(color_str)
            if not stops:stops.extend([_Q]*2)
            if len(stops)==1:stops.append(stops[0])
            style+=','.join(stops);sub_el2=f'<span class="swatch-color" style="{style}"></span>';el+=sub_el1.format(sub_el2);bar=_B
        else:
            is_row=_B
            if isinstance(item,Row):
                is_row=_A
                if bar and values:el+=A.format(B.join(values));values=[]
                bar=_B
            bar=_A
            for color in item:
                base_classes=_R
                if not color.color.in_gamut(gamut):base_classes+=' out-of-gamut'
                color.color.fit();srgb=color.color.convert(gamut);value1=srgb.serialize(alpha=_B);value2=srgb.serialize();style=f"--swatch-stops: {value1} 50%, {value2} 50%";title=color.string;classes=base_classes;c=f'<span class="swatch-color" style="{style}"></span>';c='<span class="{classes}" title="{title}&#013;Copy to clipboard">{color}</span>'.format(classes=classes,color=c,title=title);values.append(c)
            if is_row and values:el+=A.format(B.join(values));values=[];bar=_B
    if bar:el+=A.format(B.join(values));values=[]
    return el
def _color_command_formatter(src='',language='',class_name=_C,options=_C,md='',init='',**kwargs):
    B='formatter';A='fenced_code_block';global code_id;from pymdownx.superfences import SuperFencesException;gamut=kwargs.get(_L,WEBSPACE);play=options.get(_J,_B)if options is not _C else _B;session=options.get(_I)if options is not _C else _C;session_name=options.get(_K,'')if options is not _C else''
    if not play and language==_M:play=_A
    if not play:return md.preprocessors[A].extension.superfences[0][B](src=src,class_name=class_name,language='py',md=md,options=options,**kwargs)
    try:
        if len(md.preprocessors[A].extension.stash)==0:code_id=0
        exceptions=options.get(_H,_B)if options is not _C else _B;console,colors=execute(src.strip(),not exceptions,init=init,g=session);el=_color_command_console(colors,gamut=gamut);el+=md.preprocessors[A].extension.superfences[0][B](src=console,class_name=_G,language=_N,md=md,options=options,**kwargs);el=f'<div class="color-command">{el}</div>';el=template.format(el_id=code_id,raw_source=_escape(src),results=el,gamut=gamut,session=f"Session: {session_name}"if session_name else'');code_id+=1
    except SuperFencesException:raise
    except Exception:from pymdownx import superfences;import traceback;print(traceback.format_exc());return superfences.fence_code_format(src,'text',class_name,options,md,**kwargs)
    return el
def color_command_formatter(init='',gamut=WEBSPACE):return partial(_color_command_formatter,init=init,gamut=gamut)
def _color_formatter(src='',language='',class_name=_C,md='',exceptions=_A,init='',gamut=WEBSPACE):
    E='backtick';D='title';C='Only one color allowed';B=' 50%';A='span';from pymdownx.inlinehilite import InlineHiliteException
    try:
        result=src.strip()
        try:color=ColorAll(result.strip())
        except Exception as e:
            _,colors=execute(result,exceptions,inline=_A,init=init)
            if len(colors)!=1 or len(colors[0])!=1:
                if exceptions:raise InlineHiliteException(C)from e
                else:raise ValueError(C)from e
            color=colors[0][0].color;result=colors[0][0].string
        el=Etree.Element(A);stops=[]
        if not color.in_gamut(gamut):
            color.fit(gamut);attributes={_D:'swatch out-of-gamut',D:result};sub_el=Etree.SubElement(el,A,attributes);stops.append(color.convert(gamut).serialize(alpha=_B))
            if color[-1]<1.:stops[-1]+=B;stops.append(color.convert(gamut).serialize()+B)
        else:
            attributes={_D:_R,D:result};sub_el=Etree.SubElement(el,A,attributes);stops.append(color.convert(gamut).serialize(alpha=_B))
            if color[-1]<1.:stops[-1]+=B;stops.append(color.convert(gamut).serialize()+B)
        if not stops:stops.extend([_Q]*2)
        if len(stops)==1:stops.append(stops[0])
        Etree.SubElement(sub_el,A,{_D:'swatch-color','style':'--swatch-stops: {};'.format(','.join(stops))});el.append(md.inlinePatterns[E].handle_code('css-color',result))
    except InlineHiliteException:raise
    except Exception:import traceback;print(traceback.format_exc());el=md.inlinePatterns[E].handle_code('text',src)
    return el
def color_formatter(init='',gamut=WEBSPACE):return partial(_color_formatter,init=init,gamut=gamut)
def _live_color_command_formatter(src,init='',gamut=WEBSPACE,session=''):
    try:
        if session:
            if session not in SESSIONS:SESSIONS[session]={}
            g=SESSIONS.get(session,{})
        else:g={}
        console,colors=execute(src.strip(),_B,init=init,g=g);el=_color_command_console(colors,gamut=gamut)
        if not colors:el+='<div class="swatch-bar"></div>'
        el+=colorize(console,_N,**{'python3':_A,'stripnl':_B});el=f'<div class="color-command">{el}</div>'
    except Exception:import traceback;return'<div class="color-command"><div class="swatch-bar"></div>{}</div>'.format(colorize(traceback.format_exc(),_N))
    return el
def live_color_command_formatter(init='',gamut=WEBSPACE,session=''):return partial(_live_color_command_formatter,init=init,gamut=gamut,session=session)
def live_color_command_validator(language,inputs,options,attrs,md):
    valid_inputs={_H,_J}
    for(k,v)in inputs.items():
        if k==_I:
            if k not in SESSIONS:SESSIONS[k]={}
            options[k]=SESSIONS[k];options[_K]=v;continue
        if k in valid_inputs:options[k]=_A;continue
        attrs[k]=v
    options[_H]=_A;return _A
def render_console(*args,**kwargs):
    C='.swatch-bar, .color-wheel';B='id_num';A='code';from js import document;gamut=kwargs.get(_L,WEBSPACE)
    try:
        results=document.getElementById('__playground-results_{}'.format(globals()[B]));footer=document.querySelector('#__playground_{} .gamut'.format(globals()[B]));session=globals()['session_id'];result=live_color_command_formatter(LIVE_INIT,gamut)(globals()[_S],session=session);temp=document.createElement('div');temp.innerHTML=result;cmd=results.querySelector('.color-command')
        for el in cmd.querySelectorAll(C):el.remove()
        for el in temp.querySelectorAll(C):cmd.insertBefore(el,cmd.lastChild)
        footer.innerHTML=f"Gamut: {gamut}";pre=cmd.querySelector('pre');pre.replaceChild(temp.querySelector(A),pre.querySelector(A));temp.remove();scrollingElement=results.querySelector(A);scrollingElement.scrollTop=scrollingElement.scrollHeight
    except Exception as e:print(e)
def render_notebook(*args,**kwargs):
    g='quote';f='example';e='bug';d='danger';c='failure';b='warning';a='question';Z='success';Y='tip';X='info';W='abstract';V='note';U='settings';T='new';S='types';R='color';Q='diagram';P='pymdownx.quotes';O='pymdownx.fancylists';N='pymdownx.blocks.tab';M='pymdownx.blocks.details';L='pymdownx.blocks.admonition';K='pymdownx.arithmatex';J='pymdownx.keys';I='pymdownx.magiclink';H='pymdownx.inlinehilite';G='pymdownx.highlight';F='pymdownx.superfences';E='markdown.extensions.smarty';D='markdown.extensions.toc';C='validator';B='format';A='name';import markdown;from pymdownx import slugs,superfences;from js import document;gamut=kwargs.get(_L,WEBSPACE);text=globals().get(_S,'');extensions=[D,E,'pymdownx.betterem','markdown.extensions.attr_list','markdown.extensions.tables','markdown.extensions.abbr','markdown.extensions.footnotes',F,G,H,I,'pymdownx.tilde','pymdownx.caret','pymdownx.smartsymbols','pymdownx.emoji','pymdownx.escapeall','pymdownx.tasklist','pymdownx.striphtml','pymdownx.snippets',J,'pymdownx.saneheaders',K,L,M,'pymdownx.blocks.html','pymdownx.blocks.definition',N,O,'pymdownx.blocks.caption',P,'pymdownx.bracketspan'];extension_configs={D:{'slugify':slugs.slugify(case='lower'),'permalink':''},E:{'smart_quotes':_B},K:{'generic':_A,'block_tag':'pre'},G:{'line_spans':'__codeline','line_anchors':'__codelineno','anchor_linenums':_A,'linenums_style':'pymdownx-inline'},F:{'preserve_tabs':_A,'custom_fences':[{A:Q,_D:Q,B:superfences.fence_code_format},{A:_M,_D:_M,B:color_command_formatter(LIVE_INIT,gamut),C:live_color_command_validator},{A:'python',_D:_G,B:color_command_formatter(LIVE_INIT,gamut),C:live_color_command_validator},{A:'py',_D:_G,B:color_command_formatter(LIVE_INIT,gamut),C:live_color_command_validator}]},H:{'custom_inline':[{A:R,_D:R,B:color_formatter(LIVE_INIT,gamut)}]},I:{'repo_url_shortener':_A,'repo_url_shorthand':_A,'social_url_shorthand':_A,'user':'facelessuser','repo':'coloraide'},J:{'separator':'＋'},N:{'alternate_style':_A},L:{S:[T,U,V,W,X,Y,Z,a,b,c,d,e,f,g]},O:{'inject_style':_A},M:{S:[{A:'details-new',_D:T},{A:'details-settings',_D:U},{A:'details-note',_D:V},{A:'details-abstract',_D:W},{A:'details-info',_D:X},{A:'details-tip',_D:Y},{A:'details-success',_D:Z},{A:'details-question',_D:a},{A:'details-warning',_D:b},{A:'details-failure',_D:c},{A:'details-danger',_D:d},{A:'details-bug',_D:e},{A:'details-example',_D:f},{A:'details-quote',_D:g}]},P:{'callouts':_A}}
    try:html=markdown.markdown(text,extensions=extensions,extension_configs=extension_configs)
    except Exception:html=''
    content=document.getElementById('__notebook-render');content.innerHTML=html
