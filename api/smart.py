# Adds the self-grading scoreboard and a cleaner look on top of webhook.py
import asyncio, io, json, os, sys, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import webhook as base

seen = {}
_analyse, _signal = base.analyse, base.signal


def analyse(candles, memory, size):
    up, minutes, x, text = _analyse(candles, memory, size)
    last = candles[-1]
    start = int(base.seconds(last['time']))
    age = time.time() - start
    seen.update(setup=text.split('\n')[0].replace('Setup: ', '').split(',')[0].rstrip('.'), size=size,
                t=start + (60 if 30 <= age < 60 else 0), price=float(last['close']))
    return up, minutes, x, text


def pretty(text):
    return '\n'.join(('⚠ ' if line.startswith('WEAK') else '▸ ') + line for line in text.split('\n') if line)


async def signal(asset, memory, settings):
    seen.clear()
    result = await _signal(asset, memory, settings)
    if result.get('minutes') and seen:
        result['text'] = pretty(result['text'])
        if seen['size'] == 1:
            result.update(setup=seen['setup'] + (' (confluence)' if result.get('conf') else ''),
                          t=seen['t'], price=seen['price'])
    return result


async def grade(asset, items):
    from BinaryOptionsToolsV2.pocketoption import PocketOptionAsync
    client = PocketOptionAsync(ssid=os.environ['PO_SSID'].strip())
    await asyncio.sleep(5)
    raw = await client.get_candles(asset, 60, 3 * 24 * 3600)
    close = {int(base.seconds(c['time'])): float(c['close']) for c in raw}
    done = []
    for item in items[:40]:
        keys = [int(item['t']) + (n - 1) * 60 for n in range(2, 8)]
        if close and max(close) > keys[-1] and all(k in close for k in keys):
            done.append({'id': item['id'], 'exits': [close[k] for k in keys]})
    return {'done': done}


CSS = '''
body{font-family:system-ui,sans-serif;line-height:1.5}h1,header,.g,.big{font-family:monospace;letter-spacing:1px}
button{border-radius:12px;transition:transform .1s}button:active{transform:scale(.97)}
#report{background:#08110a;border:1px solid #1d3a22;border-radius:10px;padding:12px;line-height:1.9;color:#d5ecd5}
#badge{display:inline-block;border:1px solid #39ff14;border-radius:20px;padding:3px 12px;margin-bottom:8px;font-weight:bold}
'''

JS = r'''
S.pend=S.pend||[];S.board=S.board||{};
NAMES.smart='Smart scoreboard: grade every signal and pick expiry from results (M1 only)';
const BE=56,rate=c=>100*c.w/c.n;
function verdict(key){const row=S.board[key]||{};let best=null,most=0;
 for(const m in row){const c=row[m];most=Math.max(most,c.n);if(c.n>=30&&(!best||rate(c)>rate(row[best])))best=m}
 if(!best)return{tag:'LEARNING '+most+'/30'};
 const c=row[best],fresh=100*c.r.reduce((a,b)=>a+b,0)/c.r.length;
 if(c.n<100)return{tag:'TESTING '+Math.round(rate(c))+'% of '+c.n,min:+best};
 if(rate(c)>BE&&fresh>BE)return{tag:'PASSING '+Math.round(rate(c))+'% of '+c.n,min:+best};
 return{tag:'FAILING',stop:true}}
const realFetch=window.fetch;
window.fetch=async(url,opt)=>{const res=await realFetch(url,opt);const body=JSON.parse(opt.body);if(!body.app)return res;
 const d=await res.json();
 if(d.setup){const key=body.app+'|'+d.setup;
  S.pend.push({id:Date.now(),a:body.app,key:key,t:d.t,price:d.price,up:d.up,at:Date.now()});S.pend=S.pend.slice(-150);save();
  if(S.set.smart){const v=verdict(key);S.tag=v.tag;
   if(v.stop){delete d.minutes;d.text='NO TRADE: this market and setup has not beaten break-even.'}
   else if(v.min){d.minutes=v.min;d.text+=String.fromCharCode(10)+'Expiry set by scoreboard: '+v.min+' min'}}
  else S.tag=''}
 else S.tag='';
 return{json:async()=>d}};
let grading=false;
async function gradeNow(){const now=Date.now();S.pend=S.pend.filter(p=>now-p.at<5400000);
 const due=S.pend.filter(p=>now-p.at>540000);if(grading||busy||!due.length)return;grading=true;
 const a=due[Math.floor(Math.random()*due.length)].a,items=due.filter(p=>p.a==a);
 try{const res=await realFetch('/api/webhook',{method:'POST',body:JSON.stringify({grade:a,init:tg.initData,items:items})});const d=await res.json();
  (d.done||[]).forEach(x=>{const p=S.pend.find(q=>q.id==x.id);if(!p)return;const row=S.board[p.key]=S.board[p.key]||{};
   x.exits.forEach((exit,i)=>{if(exit==p.price)return;const c=row[i+2]=row[i+2]||{w:0,n:0,r:[]};const win=(exit>p.price)==p.up?1:0;
    c.w+=win;c.n++;c.r.push(win);c.r=c.r.slice(-50)});S.pend=S.pend.filter(q=>q.id!=x.id)});save()
 }catch(e){}grading=false}
const badge=document.createElement('div');badge.id='badge';badge.className='g';$('sig').prepend(badge);
const board=document.createElement('pre');board.className='dim';$('setv').appendChild(board);
setInterval(()=>{badge.hidden=!S.tag;badge.textContent=S.tag||'';
 const rows=Object.keys(S.board).map(k=>{const v=verdict(k);return k.replace('|',' - ')+': '+v.tag+(v.min?', '+v.min+' min':'')});
 board.textContent=['SCOREBOARD',S.pend.length+' signals waiting to be graded'].concat(rows).join(String.fromCharCode(10,10))},1000);
setInterval(gradeNow,45000);
'''

base.analyse, base.signal = analyse, signal
base.PAGE = base.PAGE.replace('</style>', CSS + '</style>').replace('</script>\n', JS + '</script>\n') \
    if '</script>\n<style>' not in base.PAGE else base.PAGE
head, tail = base.PAGE.rsplit('</script>', 1)
if 'S.pend' not in base.PAGE:
    base.PAGE = head.replace('</style>', CSS + '</style>') + JS + '</script>' + tail


class handler(base.handler):
    def do_POST(self):
        raw = self.rfile.read(int(self.headers.get('Content-Length', 0)))
        try:
            body = json.loads(raw)
        except ValueError:
            body = {}
        if 'grade' not in body:
            self.rfile = io.BytesIO(raw)
            return super().do_POST()
        if body['grade'] not in base.CODES or not base.owner_in_app(body.get('init', '')):
            return self.reply(403, '{}', 'application/json')
        try:
            result = asyncio.run(asyncio.wait_for(grade(body['grade'], body.get('items') or []), 45))
        except Exception as e:
            print('grade error', type(e).__name__)
            result = {'done': []}
        self.reply(200, json.dumps(result), 'application/json')
