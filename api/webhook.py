import asyncio, hashlib, hmac, json, os, time, urllib.request
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler
from urllib.parse import parse_qsl

LIVE = ('GBPJPY EURJPY AUDCAD AUDCHF AUDJPY AUDUSD CADCHF CADJPY CHFJPY EURAUD EURCAD '
        'EURCHF EURGBP EURUSD GBPAUD GBPCAD GBPCHF GBPUSD USDCAD USDCHF USDJPY').split()
OTC = ('AUDCAD AUDUSD CHFJPY EURCHF EURJPY EURUSD MADUSD NZDJPY AUDJPY AUDNZD CADCHF '
       'EURGBP GBPJPY GBPUSD NZDUSD USDCAD USDCHF USDJPY').split()
ASSETS = {'BNB': 'BNB-USD_otc', 'Toncoin': 'TON-USD_otc', 'TRON': 'TRX-USD_otc', 'Bitcoin': 'BTCUSD_otc',
          'Chainlink': 'LINK_otc', 'Brent Oil': 'UKBrent_otc', 'WTI Crude': 'USCrude_otc',
          'Silver': 'XAGUSD_otc', 'Gold': 'XAUUSD_otc'}
pair = lambda s: s[:3] + '/' + s[3:]
TABS = {'FX LIVE': {pair(s): s for s in LIVE},
        'FX OTC': {pair(s) + ' OTC': s + '_otc' for s in OTC},
        'ASSETS': ASSETS}
CODES = {c for t in TABS.values() for c in t.values()}

PAGE = '''<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<script src="https://telegram.org/js/telegram-web-app.js"></script>
<style>body{background:#08110a;color:#d5ecd5;font-family:monospace;margin:0;padding:14px;font-size:15px}
.g{color:#39ff14}.red{color:#ff4444}.dim{color:#6f9a6f}header{border-bottom:1px solid #1d3a22;padding-bottom:10px;margin-bottom:14px}
button{font:inherit;color:#d5ecd5;background:#0f1a10;border:1px solid #1d3a22;border-radius:8px;padding:13px}
button.on{border-color:#39ff14;color:#39ff14}#tabs{display:flex;gap:8px;margin-bottom:10px}
#list button,.row{display:block;width:100%;text-align:left;margin-bottom:6px;font-weight:bold}
#list button.glow{border-color:#39ff14;color:#39ff14;box-shadow:0 0 16px #39ff14}
#load{position:sticky;top:0;z-index:5;background:#08110a;padding:10px 0}#msg{white-space:pre-wrap}
#track{height:6px;background:#1d3a22;border-radius:3px;overflow:hidden;margin-top:8px}
#fill{height:6px;width:0;background:#39ff14;box-shadow:0 0 10px #39ff14}
#fill.run{animation:fill 20s cubic-bezier(.1,.7,.3,1) forwards}@keyframes fill{to{width:95%}}
.card{border:1px solid #1d3a22;border-radius:10px;overflow:hidden;background:#0f1a10;margin-bottom:12px}.p{padding:18px}
#arrow{width:0;height:0;margin:22px 30px;border-left:50px solid transparent;border-right:50px solid transparent}
#arrow.up{border-bottom:100px solid #39ff14;filter:drop-shadow(0 0 10px #39ff14)}
#arrow.down{border-top:100px solid #ff4444;filter:drop-shadow(0 0 10px #ff4444)}
.clock{background:#000;display:flex;justify-content:space-between;padding:16px 18px}
.big{font-size:34px;color:#39ff14}#bar{height:4px;background:#39ff14}
.two{display:grid;grid-template-columns:1fr 1fr;gap:12px}.two button{padding:28px 8px;font-weight:bold}
.win{border-color:#39ff14;color:#39ff14}.lose{border-color:#ff4444;color:#ff4444}.wide{width:100%;padding:22px;border-color:#39ff14;color:#39ff14}
pre{white-space:pre-wrap;font:inherit}[hidden]{display:none!important}</style>
<header><div class="g">TF://SIGNAL_ENGINE</div><span class="dim">STATUS: </span><span class="g">ONLINE</span></header>
<div id="load" hidden><div id="msg" class="g"></div><div id="track"><div id="fill"></div></div></div>
<div id="homev"><h1 class="g">SILENT FORGE</h1><p class="dim">Liquidity sweep + estimated delta + AI. Signals can lose.</p>
<div class="two"><button onclick="go('pick')">[ SIGNALS ]</button><button onclick="go('set')">[ SETTINGS ]</button></div><p></p>
<button class="row" onclick="go('faq')">[ FAQ ] how it works</button></div>
<div id="faqv"><button onclick="go('home')">[ &lt; BACK ]</button><p>The bot looks for price sweeping a recent swing high or low and closing back inside. Delta is estimated from candle shape, not real buy and sell volume.</p>
<p>Standard mode: expiry uses both the delta target and the AI. It is not proven.</p>
<p>Confluence mode: needs a sweep plus at least 2 of Bollinger Band, delta, RSI and wick. Expiry is 2 to 5 min on M1, 10 or 15 on M5. It is not proven either.</p></div>
<div id="setv"><button onclick="go('home')">[ &lt; BACK ]</button><p class="dim">// SYSTEM_SETTINGS</p><div id="opts"></div></div>
<div id="pick"><button onclick="go('home')">[ &lt; BACK ]</button><p class="dim">// SELECT_MARKET</p><div id="tabs"></div><div id="list"></div></div>
<div id="sig"><p><button onclick="go('pick')">[ &lt; NEW SIGNAL ]</button></p><div class="card">
<div class="p"><b id="head"></b><div id="arrow"></div><div id="dir" class="dim"></div></div>
<div class="clock"><div><div class="dim">TIME LEFT</div><div id="left" class="big"></div></div><div><div class="dim">EXPIRY</div><div id="exp" class="big"></div></div></div><div id="bar"></div>
<div class="p"><b class="g">RULES:</b><p>* Enter within 1 minute or request a new one.</p><p>* Keep the same small amount. Never double after a loss.</p><p>* Use a demo account while testing.</p></div>
<div class="p"><b class="g">AI REPORT:</b><pre id="report" class="dim"></pre></div></div></div>
<div id="ask"><p class="dim">// SIGNAL_EXPIRED</p><div class="card p"><h3 id="what"></h3><p class="dim">Did this trade close in profit or loss?</p>
<div class="two"><button class="win" onclick="record(true)">&#10004;<br><br>[ PROFIT ]</button><button class="lose" onclick="record(false)">&#10008;<br><br>[ LOSS ]</button></div></div></div>
<div id="done"><p><button onclick="go('home')">[ &lt; HOME ]</button></p><p><button id="status"></button></p>
<div class="card p"><b id="title"></b><p id="detail" class="dim"></p></div>
<button class="wide" onclick="next()">[ &gt;&gt; GET NEXT SIGNAL ]</button></div>
<p id="tally" class="dim"></p><p id="ctally" class="dim"></p>
<script>
const TABS=__TABS__,tg=window.Telegram.WebApp,$=id=>document.getElementById(id);tg.ready();tg.expand();
let S={w:0,l:0,cw:0,cl:0,sig:null,res:null,mem:[],set:{}},busy=false,tab='FX OTC',view='home';
try{Object.assign(S,JSON.parse(localStorage.getItem('po2')||'{}'))}catch(e){}
S.set=Object.assign({size:1,vol:false,noise:false,session:false,sync:false,conf:false},S.set);
const save=()=>{try{localStorage.setItem('po2',JSON.stringify(S))}catch(e){}};
const button=(text,fn,box)=>{const b=document.createElement('button');b.textContent=text;b.onclick=()=>fn(b);box.appendChild(b);return b};
const mine=(code,p)=>S.mem.filter(m=>m.a==code&&(m.p||60)==p);
const NAMES={conf:'Confluence mode: sweep plus 2 more checks',vol:'Volatility guard: skip sudden spikes',noise:'Noise rejection: skip tiny, flat candles',session:'Session filter: live pairs, London and New York only',sync:'Momentum sync: recheck price after 2 seconds'};
function opts(){const box=$('opts');box.textContent='';
 Object.keys(NAMES).forEach(k=>{const b=button((S.set[k]?'[ON]  ':'[OFF] ')+NAMES[k],()=>{S.set[k]=!S.set[k];save();opts()},box);b.className='row'+(S.set[k]?' on':'')});
 [1,5].forEach(m=>{const b=button('Candle size M'+m,()=>{S.set.size=m;save();opts()},box);b.className='row'+(S.set.size==m?' on':'')})}
function list(){$('tabs').textContent='';$('list').textContent='';
 Object.keys(TABS).forEach(t=>{button('['+t+']',()=>{tab=t;list()},$('tabs')).className=t==tab?'on':''});
 Object.entries(TABS[tab]).forEach(([name,code])=>button('['+name+']',b=>get(name,code,b),$('list')))}
const unglow=()=>document.querySelectorAll('.glow').forEach(e=>e.classList.remove('glow'));
function status(text,running){$('load').hidden=!text;$('msg').textContent=text;$('track').hidden=!running;
 $('fill').className='';if(running){void $('fill').offsetWidth;$('fill').className='run'}}
function go(v){view=v;S.sig=null;S.res=null;status('');unglow();if(v=='set')opts();save();draw();scrollTo(0,0)}
async function get(name,code,el){if(busy)return;busy=true;unglow();if(el)el.classList.add('glow');const p=S.set.size*60;status('Analysing '+name+'...',true);
 try{const res=await fetch('/api/webhook',{method:'POST',body:JSON.stringify({app:code,init:tg.initData,set:S.set,mem:mine(code,p)})});const d=await res.json();
  if(d.minutes){S.res=null;S.sig={name:name,code:code,p:p,x:d.x,up:d.up,conf:d.conf,min:d.minutes,report:d.text,end:Date.now()+d.minutes*60000};save();status('');scrollTo(0,0)}else status(d.text)
 }catch(e){status('Could not reach the server. Try again.')}busy=false;draw()}
function record(win){const s=S.sig;if(!s)return;win?S.w++:S.l++;if(s.conf){win?S.cw++:S.cl++}
 if(s.x){S.mem.push({a:s.code,p:s.p||60,x:s.x,y:(win==s.up)?1:0});S.mem=S.mem.slice(-200)}
 S.res={win:win,name:s.name,code:s.code};S.sig=null;view='pick';save();draw();scrollTo(0,0)}
function next(){const r=S.res;S.res=null;view='pick';unglow();save();draw();get(r.name,r.code)}
function draw(){const s=S.sig,r=S.res,idle=!s&&!r;const left=s?Math.max(0,Math.ceil((s.end-Date.now())/1000)):0;
 $('homev').hidden=!(idle&&view=='home');$('faqv').hidden=!(idle&&view=='faq');$('setv').hidden=!(idle&&view=='set');$('pick').hidden=!(idle&&view=='pick');
 $('sig').hidden=!(s&&left);$('ask').hidden=!(s&&!left);$('done').hidden=!r;
 if(s){const way=s.up?'UP':'DOWN';$('what').textContent=s.name+' - '+s.min+' min - '+way;
  $('head').textContent=s.name+' | '+s.min+' min | '+way;$('head').className=s.up?'g':'red';
  $('arrow').className=s.up?'up':'down';$('dir').textContent='DIRECTION :: '+(s.up?'CALL / UP':'PUT / DOWN');
  $('left').textContent=String(Math.floor(left/60)).padStart(2,'0')+':'+String(left%60).padStart(2,'0');
  $('exp').textContent=s.min+' MIN';$('bar').style.width=(100*left/(s.min*60))+'%';$('report').textContent=s.report}
 if(r){$('status').textContent='STATUS: '+(r.win?'PROFIT':'LOSS');$('status').className=r.win?'win':'lose';
  $('title').textContent=r.win?'Pattern reinforced.':'Pattern corrected.';
  $('detail').textContent='Saved for '+r.name+'. The AI part trains on it, but one result only shifts it slightly.'}
 const n=S.w+S.l,c=S.cw+S.cl;$('tally').textContent=n?'Profit '+S.w+' / Loss '+S.l+' ('+Math.round(100*S.w/n)+'%)':'';
 $('ctally').textContent=c?'Confluence only: '+S.cw+' / '+S.cl+' ('+Math.round(100*S.cw/c)+'%)':''}
list();draw();setInterval(draw,500);
</script>'''


def tg(method, payload):
    url = f"https://api.telegram.org/bot{os.environ['TG_TOKEN']}/{method}"
    req = urllib.request.Request(url, json.dumps(payload).encode(), {'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=10) as r:
        return json.load(r)


def owner_in_app(init):
    data = dict(parse_qsl(init))
    given = data.pop('hash', '')
    check = '\n'.join(f'{k}={v}' for k, v in sorted(data.items()))
    key = hmac.new(b'WebAppData', os.environ['TG_TOKEN'].encode(), hashlib.sha256).digest()
    good = hmac.new(key, check.encode(), hashlib.sha256).hexdigest()
    return (hmac.compare_digest(good, given) and time.time() - int(data.get('auth_date', 0)) < 86400
            and str(json.loads(data.get('user', '{}')).get('id')) == os.environ['TG_USER_ID'].strip())


def seconds(t):
    if isinstance(t, str):
        try:
            return float(t)
        except ValueError:
            return datetime.fromisoformat(t.replace('Z', '+00:00')).timestamp()
    return float(t)


def analyse(candles, memory, size):
    from sklearn.linear_model import LogisticRegression
    high = [float(c['high']) for c in candles]
    low = [float(c['low']) for c in candles]
    close = [float(c['close']) for c in candles]
    delta = [((x - l) - (h - x)) / (h - l) if h > l else 0.0 for h, l, x in zip(high, low, close)]
    X = [[delta[i], sum(delta[i - 4:i + 1]) / 5, sum(delta[i - 14:i + 1]) / 15]
         for i in range(14, len(delta))]
    px = close[14:]
    mine = [(m['x'], int(m['y']), 3) for m in memory[-200:] if len(m.get('x', [])) == 3]

    # AI part: chance price is higher n candles later, given this delta pattern
    def chance_up(n):
        rows = [(X[i], int(px[i + n] > px[i]), 1) for i in range(len(X) - n - 1) if px[i + n] != px[i]] + mine
        if len({r[1] for r in rows}) < 2:
            return 0.5
        model = LogisticRegression(C=0.5).fit([r[0] for r in rows], [r[1] for r in rows],
                                              sample_weight=[r[2] for r in rows])
        return float(model.predict_proba([X[-1]])[0][1])

    # with M5 only one candle ahead is read; the delta target sets the minutes
    chance = {m: chance_up(m if size == 1 else 1) for m in range(2, 8)}

    # LP delta part: the swing high and low before the last 3 candles
    top, bottom = max(high[-23:-3]), min(low[-23:-3])
    price, middle = close[-1], (top + bottom) / 2
    usual = max(sum(h - l for h, l in zip(high[-21:-1], low[-21:-1])) / 20, 1e-9)
    swept_high = max(high[-3:]) > top and price < top
    swept_low = min(low[-3:]) < bottom and price > bottom
    recent, before = sum(delta[-5:]), sum(delta[-10:-5])
    if swept_high and not swept_low:
        setup, up, target = 'Sweep of the swing high, closed back below', False, middle
    elif swept_low and not swept_high:
        setup, up, target = 'Sweep of the swing low, closed back above', True, middle
    elif price > top:
        setup, up, target = 'Breakout above the swing high', True, price + 3 * usual
    elif price < bottom:
        setup, up, target = 'Breakout below the swing low', False, price - 3 * usual
    elif max(high[-5:]) > max(high[-23:-5]) and recent < before:
        setup, up, target = 'Bearish delta divergence (estimated)', False, middle
    elif min(low[-5:]) < min(low[-23:-5]) and recent > before:
        setup, up, target = 'Bullish delta divergence (estimated)', True, middle
    else:
        up = sum(chance.values()) / len(chance) >= 0.5
        setup, target = 'NO SWEEP. Direction is from the AI alone', top if up else bottom

    # expiry from both: AI support for each time, minus a penalty for straying from the delta estimate
    lp_minutes = max(2, min(7, round(abs(target - price) / usual * size)))
    support = {m: p if up else 1 - p for m, p in chance.items()}
    minutes = max(support, key=lambda m: support[m] - 0.03 * abs(m - lp_minutes))
    notes = []
    if abs(delta[-1]) >= 0.8:
        notes.append('Newest candle is strongly one-sided (estimate).')
    if delta[-1] * sum(delta[-6:-1]) < 0:
        notes.append('Delta has flipped against the last 5 candles (estimate).')
    if support[minutes] < 0.5:
        notes.append('WEAK: the AI does not support this direction.')
    word = lambda v: f"{'buying' if v > 0 else 'selling'} ({v * 100:+.0f})"
    text = (f"Setup: {setup}.\nSwing high {top}\nSwing low {bottom}\n"
            f"Newest candle: {word(X[-1][0])}.\n5 candles: {word(X[-1][1])}.\n"
            f"LP delta estimate: {lp_minutes} min.\n"
            f"AI support at {minutes} min: {support[minutes] * 100:.0f}% (model score, not a win rate).\n"
            + ''.join(n + '\n' for n in notes)
            + f"Expiry {minutes} min, from both. Not tested.")
    return up, minutes, X[-1], text


def confluence(candles, size):
    # a candle that has only just opened is still flat, so skip it
    if float(candles[-1]['high']) == float(candles[-1]['low']):
        candles = candles[:-1]
    o, h, l, c = ([float(k[n]) for k in candles] for n in ('open', 'high', 'low', 'close'))
    delta = [((x - b) - (a - x)) / (a - b) if a > b else 0.0 for a, b, x in zip(h, l, c)]

    def band(i, side):  # Bollinger (20, 2)
        w = c[i - 19:i + 1]
        mean = sum(w) / 20
        return mean + side * 2 * (sum((v - mean) ** 2 for v in w) / 20) ** 0.5

    def rsi(i):  # RSI (7)
        d = [c[j] - c[j - 1] for j in range(i - 6, i + 1)]
        total = sum(abs(v) for v in d)
        return 100 * sum(v for v in d if v > 0) / total if total else 50

    n = len(c)
    last3 = range(n - 3, n)
    now, earlier = rsi(n - 1), [rsi(i) for i in range(n - 4, n - 1)]
    top, bottom = max(h[-23:-3]), min(l[-23:-3])
    rise = sum(delta[-3:]) - sum(delta[-6:-3])
    call = {'Sweep of swing low': min(l[-3:]) < bottom < c[-1],
            'Pierced lower band': any(l[i] < band(i, -1) for i in last3),
            'Delta turned up (estimate)': delta[-1] > 0 and rise > 0,
            'RSI back above 20': min(earlier) < 20 < now,
            'Long lower wick': any(min(o[i], c[i]) - l[i] >= 0.5 * (h[i] - l[i]) > 0 for i in last3)}
    put = {'Sweep of swing high': max(h[-3:]) > top > c[-1],
           'Pierced upper band': any(h[i] > band(i, 1) for i in last3),
           'Delta turned down (estimate)': delta[-1] < 0 and rise < 0,
           'RSI back below 80': max(earlier) > 80 > now,
           'Long upper wick': any(h[i] - max(o[i], c[i]) >= 0.5 * (h[i] - l[i]) > 0 for i in last3)}
    # a side with a sweep wins; otherwise the side with more checks
    rank = lambda checks: (list(checks.values())[0], sum(checks.values()))
    up = rank(call) >= rank(put)
    checks = call if up else put
    swept, count = rank(checks)
    lines = '\n'.join(('YES ' if ok else 'no  ') + name for name, ok in checks.items())
    if not (swept and count >= 3):
        return None, None, f"NO TRADE ({'CALL' if up else 'PUT'} {count} of 5, needs sweep + 2)\n{lines}"
    ranges = [a - b for a, b in zip(h, l)]
    bodies = sum(abs(c[i] - o[i]) for i in range(n - 5, n))
    choppy = bodies < 0.3 * sum(ranges[-5:])
    fast = sum(ranges[-5:]) / 5 > sum(ranges[-20:]) / 20
    if size == 1:
        minutes = 5 if choppy else 2 if fast else 3
    else:
        minutes = 15 if choppy or not fast else 10
    return up, minutes, f'CONFLUENCE MODE, {count} of 5 agree\n{lines}\nExpiry {minutes} min. Not tested.'


def blocked(candles, settings):
    spread = lambda c: float(c['high']) - float(c['low'])
    usual = sum(spread(c) for c in candles[-16:-2]) / 14
    done = candles[-2]
    if settings.get('vol') and max(spread(done), spread(candles[-1])) > 3 * usual:
        return 'volatility spike'
    if settings.get('noise') and abs(float(done['close']) - float(done['open'])) < 0.2 * usual:
        return 'the last candle was too flat'


async def signal(asset, memory, settings):
    from BinaryOptionsToolsV2.pocketoption import PocketOptionAsync
    if settings.get('session') and not asset.endswith('_otc') and not 7 <= datetime.now(timezone.utc).hour < 21:
        return {'text': 'NO TRADE: outside London and New York hours. Turn off the session filter to override.'}
    size = 5 if settings.get('size') == 5 else 1
    client = PocketOptionAsync(ssid=os.environ['PO_SSID'].strip())
    await asyncio.sleep(5)

    async def fetch():
        raw = await client.get_candles(asset, size * 60, 3 * 24 * 3600)
        return sorted(raw, key=lambda c: seconds(c['time']))

    candles = await fetch()
    if len(candles) < 40:
        return {'text': f'Too little price data for this market ({len(candles)} candles). It may be closed.'}
    conf = bool(settings.get('conf'))
    up, minutes, x, text = analyse(candles, memory, size)
    if conf:
        up, minutes, text = confluence(candles, size)
        if asset.endswith('_otc'):
            text += '\nOTC prices come from the broker; a live pair is better for this mode.'
        if minutes is None:
            return {'text': text}
    reason = blocked(candles, settings)
    if reason:
        return {'text': f'NO TRADE: {reason}. Try again shortly or change Settings.'}
    if settings.get('sync'):
        price = float(candles[-1]['close'])
        await asyncio.sleep(2)
        newer = float((await fetch())[-1]['close'])
        if (up and newer < price) or (not up and newer > price):
            return {'text': 'NO TRADE: price moved against the signal during momentum sync.'}
    return {'text': text, 'minutes': minutes, 'up': up, 'x': x, 'conf': conf}


class handler(BaseHTTPRequestHandler):
    def reply(self, code, text, kind='text/plain'):
        self.send_response(code)
        self.send_header('Content-Type', kind + '; charset=utf-8')
        self.send_header('Cache-Control', 'no-store')
        self.end_headers()
        self.wfile.write(text.encode())

    def do_GET(self):
        if 'app=1' in self.path:
            return self.reply(200, PAGE.replace('__TABS__', json.dumps(TABS)), 'text/html')
        try:
            url = f"https://{os.environ['VERCEL_PROJECT_PRODUCTION_URL']}/api/webhook"
            tg('setWebhook', {'url': url, 'secret_token': os.environ['WEBHOOK_SECRET']})
            tg('setChatMenuButton', {'menu_button': {'type': 'web_app', 'text': 'Signals',
                                                     'web_app': {'url': url + '?app=1'}}})
            self.reply(200, 'Webhook and app button set.')
        except Exception as e:
            self.reply(500, f'Setup failed: {type(e).__name__}')

    def do_POST(self):
        try:
            body = json.loads(self.rfile.read(int(self.headers.get('Content-Length', 0))))
            if 'app' in body:
                if body['app'] not in CODES or not owner_in_app(body.get('init', '')):
                    return self.reply(403, json.dumps({'text': 'Not allowed. Reopen the app from your bot.'}), 'application/json')
                try:
                    result = asyncio.run(asyncio.wait_for(
                        signal(body['app'], body.get('mem') or [], body.get('set') or {}), 45))
                except Exception as e:
                    print('signal error', body['app'], type(e).__name__)
                    result = {'text': f'Error: {type(e).__name__}. The market may be unavailable, or refresh your SSID.'}
                return self.reply(200, json.dumps(result), 'application/json')
            secret = os.environ.get('WEBHOOK_SECRET')
            if not secret or self.headers.get('X-Telegram-Bot-Api-Secret-Token') != secret:
                return self.reply(403, 'forbidden')
            msg = body.get('message')
            if msg and str(msg.get('from', {}).get('id')) == os.environ['TG_USER_ID'].strip():
                url = f"https://{os.environ['VERCEL_PROJECT_PRODUCTION_URL']}/api/webhook?app=1"
                tg('sendMessage', {'chat_id': msg['chat']['id'], 'text': 'Open your signal app:',
                                   'reply_markup': {'inline_keyboard': [[{'text': 'Open app', 'web_app': {'url': url}}]]}})
        except Exception as e:
            print('request error', type(e).__name__)
        self.reply(200, 'ok')
