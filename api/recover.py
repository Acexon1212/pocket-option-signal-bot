# After-loss (martingale-style) switch on top of ui.py. It never sets or doubles a stake.
import os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ui

base = ui.smart.base

JS = r'''
S.last=S.last||{};
INFO.mg=['ENGINE CONFIG','Martingale Switch','After a loss on a market, the next signal there takes the opposite direction and a different expiry. This is a rule, not analysis. It does not double your stake.'];
const oldRecord=record;
record=function(win){const s=S.sig;if(s){const prev=S.last[s.code]||{streak:0};S.last[s.code]={lost:!win,up:s.up,min:s.min,streak:win?0:prev.streak+1}}oldRecord(win)};
const beforeSwitch=window.fetch;
window.fetch=async(url,opt)=>{const res=await beforeSwitch(url,opt),body=JSON.parse(opt.body);if(!body.app)return res;const d=await res.json(),p=S.last[body.app];
 if(S.set.mg&&d.minutes&&p&&p.lost){d.up=!p.up;
  if(S.set.size==1)d.minutes=p.min>=2&&p.min<7?p.min+1:2;
  let note='MARTINGALE SWITCH after '+p.streak+' loss(es): opposite direction, '+d.minutes+' min. This overrides the analysis below.';
  if(p.streak>=3)note+=' 3 or more losses in a row: consider stopping.';
  d.text=note+String.fromCharCode(10,10)+d.text}
 return{json:async()=>d}};
'''

head, tail = base.PAGE.rsplit('</script>', 1)
base.PAGE = head + JS + '</script>' + tail


class handler(ui.handler):
    pass
