# Settings layout, scoreboard cards, faster grading and status indicator on top of smart.py
import os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import smart

CSS = '''
*{box-sizing:border-box}
#opts .wide{display:block;margin:0 0 20px;padding:18px;border-radius:10px;font-family:monospace;letter-spacing:2px}
#tally,#ctally{font-family:monospace;text-align:center}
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
.tag{display:inline-block;border:1px solid;border-radius:20px;padding:2px 10px;font:bold 13px monospace;white-space:nowrap}
.learn{color:#ffb000!important;border-color:#ffb000!important}.test{color:#00d5ff!important;border-color:#00d5ff!important}
.pass{color:#39ff14!important;border-color:#39ff14!important}.fail{color:#ff4444!important;border-color:#ff4444!important}
.blink{animation:blink 1s ease-in-out infinite}@keyframes blink{50%{opacity:.15}}
.meter{height:6px;background:#1d3a22;border-radius:3px;margin:12px 0;overflow:hidden}.meter i{display:block;height:6px;background:currentColor}
.chips{display:grid;grid-template-columns:repeat(3,1fr);gap:6px;margin-top:10px}.chip{border:1px solid #1d3a22;border-radius:8px;padding:6px 4px;font-size:13px;text-align:center}
'''

JS = r'''
const INFO={
 vol:['FILTERS','Volatility Guard','Skips the signal when a candle is more than 3 times the usual size.'],
 noise:['SIGNAL QUALITY','Noise Rejection','Skips the signal when the last completed candle is nearly flat.'],
 session:['FILTERS','Session Filter','Limits live pairs to London and New York hours. OTC pairs are not affected.'],
 sync:['FILTERS','Momentum Sync','Waits 2 seconds and cancels the signal if price moved against it.'],
 conf:['ENGINE CONFIG','Confluence Mode','Needs a liquidity sweep plus 2 of: Bollinger Band, delta, RSI and wick.'],
 smart:['ENGINE CONFIG','Smart Scoreboard','Picks expiry from graded results and blocks failing setups. M1 only. Grading runs even when off.']};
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
 const [ti]=item('ENGINE CONFIG','Tick Resolution');el('p','','Candle size used for analysis. Only M1 signals are graded.',ti);const seg=el('div','seg','',ti);
 [1,5].forEach(m=>{const b=el('button',S.set.size==m?'on':'','M'+m,seg);b.onclick=()=>{S.set.size=m;save();opts()}});
 if(S.set.size==5)el('p','fail','M5 is selected, so new signals are NOT graded. Tap M1 to record them.',ti);
 const d=el('button','wide','[ RESTORE DEFAULTS ]',box);
 d.onclick=()=>{S.set={size:1,min:50,vol:false,noise:false,session:false,sync:false,conf:false,smart:false};save();opts()}};
const prevFetch=window.fetch;
window.fetch=async(url,opt)=>{const res=await prevFetch(url,opt),body=JSON.parse(opt.body);if(!body.app)return res;const d=await res.json();
 if(d.setup)S.tag=verdict(body.app+'|'+d.setup).tag;
 const m=(d.text||'').match(/AI support at [0-9]+ min: ([0-9]+)%/);
 if(d.minutes&&S.set.min>50&&m&&+m[1]<S.set.min){delete d.minutes;d.text='NO TRADE: AI score '+m[1]+'% is below your '+S.set.min+'% minimum.'}
 return{json:async()=>d}};

S.hist=S.hist||[];
const marketName=code=>{for(const t in TABS)for(const n in TABS[t])if(TABS[t][n]==code)return n;return code};
const kind=tag=>tag.startsWith('LEARNING')?'learn blink':tag.startsWith('TESTING')?'test blink':tag.startsWith('PASSING')?'pass':'fail';
async function grader(){const now=Date.now();S.pend=S.pend.filter(p=>now-p.at<5400000);
 const due=S.pend.filter(p=>now-p.at>450000&&now-(p.tried||0)>60000);if(grading||busy||!due.length)return;grading=true;
 const a=due[0].a,items=S.pend.filter(p=>p.a==a&&now-p.at>450000);items.forEach(p=>p.tried=now);
 try{const res=await realFetch('/api/webhook',{method:'POST',body:JSON.stringify({grade:a,init:tg.initData,items:items})});const d=await res.json();
  (d.done||[]).forEach(x=>{const p=S.pend.find(q=>q.id==x.id);if(!p)return;const row=S.board[p.key]=S.board[p.key]||{};
   const marks=x.exits.map((exit,i)=>{if(exit==p.price)return null;const c=row[i+2]=row[i+2]||{w:0,n:0,r:[]},win=(exit>p.price)==p.up?1:0;
    c.w+=win;c.n++;c.r.push(win);c.r=c.r.slice(-50);return win});
   S.hist.unshift({a:p.a,setup:p.key.split('|')[1],up:p.up,at:p.at,marks:marks});S.hist=S.hist.slice(0,30);
   S.pend=S.pend.filter(q=>q.id!=x.id)});save()
 }catch(e){}grading=false;
 if(S.pend.some(p=>Date.now()-p.at>450000&&Date.now()-(p.tried||0)>60000))setTimeout(grader,1000)}
setInterval(grader,15000);setTimeout(grader,3000);

board.hidden=true;const cards=el('div','','',$('setv'));let drawn='';
function scoreboard(){const state=JSON.stringify([S.board,S.pend.length,S.hist]);if(state==drawn)return;drawn=state;cards.textContent='';
 const head=el('div','sec','',cards);el('h4','','>> SCOREBOARD',head);
 el('div','item',S.hist.length+' recently graded, '+S.pend.length+' waiting',head);
 Object.keys(S.board).forEach(key=>{const [a,setup]=key.split('|'),v=verdict(key),row=S.board[key],most=Math.max(0,...Object.values(row).map(c=>c.n));
  const i=el('div','item','',head),top=el('div','top','',i);el('span','',marketName(a),top);el('span','tag '+kind(v.tag),v.tag.split(' ')[0],top);
  el('p','',setup,i);const goal=most<30?30:100,meter=el('div','meter '+kind(v.tag).split(' ')[0],'',i);el('i','','',meter).style.width=Math.min(100,100*most/goal)+'%';
  el('p','',most+' of '+goal+' results'+(v.min?'. Best expiry: '+v.min+' min':''),i);const chips=el('div','chips','',i);
  Object.keys(row).forEach(m=>{const c=row[m];el('span','chip'+(+m==v.min?' pass':''),m+'m '+Math.round(100*c.w/c.n)+'% ('+c.n+')',chips)})});
 if(!S.hist.length)return;const h=el('div','sec','',cards);el('h4','','>> RECENTLY GRADED',h);
 S.hist.slice(0,12).forEach(g=>{const i=el('div','item','',h),top=el('div','top','',i);el('span','',marketName(g.a),top);
  el('span',g.up?'g':'red',g.up?'UP':'DOWN',top);el('p','',g.setup,i);const chips=el('div','chips','',i);
  g.marks.forEach((w,n)=>el('span','chip '+(w===1?'pass':w===0?'fail':''),(n+2)+'m '+(w===1?'✓':w===0?'✗':'-'),chips))})}
setInterval(()=>{if(view=='set')scoreboard();badge.className=S.tag?'tag '+kind(S.tag):''},500);
'''

page = smart.base.PAGE.replace('setInterval(gradeNow,45000);', '')
head, tail = page.rsplit('</script>', 1)
smart.base.PAGE = head.replace('</style>', CSS + '</style>') + JS + '</script>' + tail


class handler(smart.handler):
    pass
