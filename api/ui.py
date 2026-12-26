# Restyles the Settings screen on top of smart.py
import os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import smart

CSS = '''
.sec{border:1px solid #1d3a22;border-radius:10px;margin-bottom:14px;background:#0a140c;overflow:hidden}
.sec h4{margin:0;padding:12px 16px;background:#0f1a10;color:#6f9a6f;font-family:monospace;letter-spacing:3px;font-weight:normal}
.item{padding:16px;border-top:1px solid #1d3a22;font-family:monospace}
.top{display:flex;justify-content:space-between;align-items:center;gap:12px;font-weight:bold;font-size:17px}
.item p{color:#6f9a6f;margin:10px 0 0;line-height:1.7;font-size:14px}
.sw{flex:none;width:62px;height:34px;border-radius:20px;padding:0;position:relative}
.sw:after{content:"";position:absolute;top:5px;left:6px;width:22px;height:22px;border-radius:50%;background:#2a5a30}
.sw.on:after{left:32px;background:#39ff14;box-shadow:0 0 8px #39ff14}
.seg{display:flex;margin-top:12px}.seg button{flex:1;border-radius:0}.seg button.on{background:#123016}
.item input[type=range]{width:100%;accent-color:#39ff14;margin-top:14px}
'''

JS = r'''
const INFO={
 vol:['FILTERS','Volatility Guard','Skips the signal when a candle is more than 3 times the usual size.'],
 noise:['SIGNAL QUALITY','Noise Rejection','Skips the signal when the last completed candle is nearly flat.'],
 session:['FILTERS','Session Filter','Limits live pairs to London and New York hours. OTC pairs are not affected.'],
 sync:['FILTERS','Momentum Sync','Waits 2 seconds and cancels the signal if price moved against it.'],
 conf:['ENGINE CONFIG','Confluence Mode','Needs a liquidity sweep plus 2 of: Bollinger Band, delta, RSI and wick.'],
 smart:['ENGINE CONFIG','Smart Scoreboard','Grades signals automatically and picks expiry from past results. M1 only.']};
const el=(tag,cls,text,box)=>{const e=document.createElement(tag);e.className=cls;e.textContent=text;box.appendChild(e);return e};
opts=function(){const box=$('opts');box.textContent='';const secs={};
 ['SIGNAL QUALITY','FILTERS','ENGINE CONFIG'].forEach(n=>{secs[n]=el('div','sec','',box);el('h4','','>> '+n,secs[n])});
 const item=(sec,title)=>{const i=el('div','item','',secs[sec]),top=el('div','top','',i);el('span','',title,top);return[i,top]};
 const [ci,ct]=item('SIGNAL QUALITY','Signal Confidence');
 const min=S.set.min||50,val=el('span','g',min>50?min+'%':'OFF',ct);
 el('p','','Minimum AI model score needed to show a signal. Higher means fewer signals. It is not a win rate. Not used in Confluence Mode.',ci);
 const r=el('input','','',ci);r.type='range';r.min=50;r.max=70;r.value=min;
 r.oninput=()=>{S.set.min=+r.value;val.textContent=r.value>50?r.value+'%':'OFF';save()};
 Object.keys(INFO).forEach(k=>{const [sec,title,desc]=INFO[k],[i,top]=item(sec,title);
  const b=el('button','sw'+(S.set[k]?' on':''),'',top);b.onclick=()=>{S.set[k]=!S.set[k];save();opts()};el('p','',desc,i)});
 const [ti]=item('ENGINE CONFIG','Tick Resolution');el('p','','Candle size used for analysis.',ti);const seg=el('div','seg','',ti);
 [1,5].forEach(m=>{const b=el('button',S.set.size==m?'on':'','M'+m,seg);b.onclick=()=>{S.set.size=m;save();opts()}});
 const d=el('button','wide','[ RESTORE DEFAULTS ]',box);
 d.onclick=()=>{S.set={size:1,min:50,vol:false,noise:false,session:false,sync:false,conf:false,smart:false};save();opts()}};
const prevFetch=window.fetch;
window.fetch=async(url,opt)=>{const res=await prevFetch(url,opt);if(!JSON.parse(opt.body).app)return res;const d=await res.json();
 const m=(d.text||'').match(/AI support at [0-9]+ min: ([0-9]+)%/);
 if(d.minutes&&S.set.min>50&&m&&+m[1]<S.set.min){delete d.minutes;d.text='NO TRADE: AI score '+m[1]+'% is below your '+S.set.min+'% minimum.'}
 return{json:async()=>d}};
'''

head, tail = smart.base.PAGE.rsplit('</script>', 1)
smart.base.PAGE = head.replace('</style>', CSS + '</style>') + JS + '</script>' + tail


class handler(smart.handler):
    pass
