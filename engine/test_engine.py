"""Prueba con datos inventados (esquema de football-data.org v4). No toca la red."""
import json, math, os, random, sys, tempfile
from datetime import datetime, timedelta, timezone
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine

random.seed(7)
def poisson(l):
    L, k, p = math.exp(-l), 0, 1.0
    while True:
        p *= random.random()
        if p <= L: return k
        k += 1

now = datetime(2026, 12, 15, 12, 0, tzinfo=timezone.utc)
def league(off):
    n = 16
    att = [random.uniform(.7, 1.4) for _ in range(n)]; dfn = [random.uniform(.7, 1.4) for _ in range(n)]
    ms, mid = [], off
    start = now - timedelta(days=100)
    day = 0
    for rnd in range(30):
        order = list(range(n)); random.shuffle(order)
        for k in range(0, n, 2):
            h, a = order[k], order[k + 1]
            t = start + timedelta(days=rnd * 7 + random.choice([0, 1]), hours=15)
            fin = t < now - timedelta(hours=3)
            hg = poisson(1.4 * att[h] * dfn[a]) if fin else None
            ag = poisson(1.1 * att[a] * dfn[h]) if fin else None
            mid += 1
            ms.append({'id': mid, 'utcDate': t.strftime('%Y-%m-%dT%H:%M:%SZ'), 'status': 'FINISHED' if fin else 'TIMED',
                       'homeTeam': {'id': off + h, 'shortName': f'T{off+h}'}, 'awayTeam': {'id': off + a, 'shortName': f'T{off+a}'},
                       'score': {'fullTime': {'home': hg, 'away': ag}}})
    return ms

raw = {'EN': league(100), 'ES': league(200), 'DE': None, 'IT': league(400), 'FR': league(500)}
out = tempfile.mkdtemp()
d = engine.main(raw, now, out)
print('ligas', d['leagues'], 'notas', d['notes'])
print('modelo', d['model'])
b = d['stats']['backtest']
print('backtest n', b['n'], 'brier', round(b['brier'], 3), 'base', round(b['base'], 3), 'fav', round(b['fav'], 2), 'dc', round(b['dc'], 2), 'dcp', round(b['dcp'], 2))
for k in b['bk']: print(' ', k['l'], k['n'], round(k['p'], 2), round(k['h'], 2))
print('o25', b.get('o25'))
print('partidos en data.json', len(d['matches']))
m = next(x for x in d['matches'] if x['s'] == 'scheduled')
print(m)
assert abs(sum(m['p']) - 1) < 0.01 and b['brier'] < b['base']
h1 = json.load(open(os.path.join(out, 'history.json')))
print('historial live', len(h1))
# segunda ejecución: no debe duplicar
d2 = engine.main(raw, now + timedelta(hours=1), out)
h2 = json.load(open(os.path.join(out, 'history.json')))
assert len(h2) == len(h1), 'duplicó entradas'
print('OK')

# el modelo propio debe adoptarse cuando hay señal que el Poisson no ve
random.seed(3)
ents = []
for i in range(400):
    x = [random.gauss(0, .5), random.gauss(0, .5), random.gauss(0, .5), random.gauss(0, .5)]
    rw = [.4, .27, .33]
    z = [math.log(rw[0]) + 1.6 * x[0], math.log(rw[1]), math.log(rw[2]) - 1.6 * x[0]]
    s = sum(math.exp(v) for v in z); pr = [math.exp(v) / s for v in z]
    r = random.random(); o = 0 if r < pr[0] else 1 if r < pr[0] + pr[1] else 2
    res = [2, 0] if o == 0 else [1, 1] if o == 1 else [0, 2]
    ents.append({'raw': rw, 'x': x, 'res': res, 't': f'2026-01-01T00:{i//60:02d}:{i%60:02d}Z'})
W, info = engine.choose_ml(ents)
print('ML con señal:', info)
assert W is not None and info['used']
print('OK ML')

# ---- extras con APIs simuladas (lesiones, córners, cuotas) ----
import urllib.parse as up
import extras
extras.PAUSE = 0
for lgk, ms in raw.items():
    for m in (ms or []):
        if m['status'] != 'FINISHED':   # acerca los próximos partidos para que entren en la ventana de 4 días
            m['utcDate'] = (datetime.fromisoformat(m['utcDate'].replace('Z', '+00:00')) - timedelta(days=4)).strftime('%Y-%m-%dT%H:%M:%SZ')
        for side in ('homeTeam', 'awayTeam'):
            m[side]['name'] = f"Team{m[side]['id']} FC"
AFID = {v: k for k, v in extras.AF_IDS.items()}
SPK = {v: k for k, v in extras.ODDS_SPORTS.items()}
upc = [m for m in raw['EN'] if m['status'] != 'FINISHED']
calls = {'af': 0, 'odds': 0}

def fake(url, headers=None, timeout=40):
    u = up.urlparse(url); q = dict(up.parse_qsl(u.query))
    if 'api-sports' in u.netloc:
        calls['af'] += 1
        h = {'x-ratelimit-requests-remaining': str(100 - calls['af'])}
        if u.path == '/injuries':
            tid = upc[0]['homeTeam']['id']
            return {'errors': [], 'response': [{'team': {'name': f'Team{tid}'}, 'player': {'name': 'J. Doe', 'type': 'Missing Fixture', 'reason': 'Knee Injury'}}]}, h
        if u.path == '/fixtures':
            lg = AFID[int(q['league'])]
            resp = []
            for m in raw[lg] or []:
                if m['status'] == 'FINISHED' and m['utcDate'][:10] >= q['from']:
                    resp.append({'fixture': {'id': m['id'], 'date': m['utcDate']}, 'teams': {'home': {'name': f"Team{m['homeTeam']['id']}"}, 'away': {'name': f"Team{m['awayTeam']['id']}"}}})
            return {'errors': [], 'response': resp}, h
        if u.path == '/fixtures/statistics':
            fid = int(q['fixture'])
            mm = next(m for ms in raw.values() for m in (ms or []) if m['id'] == fid)
            return {'errors': [], 'response': [
                {'team': {'name': f"Team{mm['homeTeam']['id']}"}, 'statistics': [{'type': 'Corner Kicks', 'value': 6}]},
                {'team': {'name': f"Team{mm['awayTeam']['id']}"}, 'statistics': [{'type': 'Corner Kicks', 'value': 4}]}]}, h
    if 'the-odds-api' in u.netloc:
        calls['odds'] += 1
        sk = u.path.split('/')[3]
        lg = SPK[sk]
        ev = []
        for m in raw[lg] or []:
            if m['status'] != 'FINISHED' and m['utcDate'] < '2026-12-20':
                hn, an = f"Team{m['homeTeam']['id']}", f"Team{m['awayTeam']['id']}"
                ev.append({'home_team': hn, 'away_team': an, 'commence_time': m['utcDate'], 'bookmakers': [{'key': 'winamax_fr', 'markets': [
                    {'key': 'h2h', 'outcomes': [{'name': hn, 'price': 2.1}, {'name': an, 'price': 3.4}, {'name': 'Draw', 'price': 3.2}]},
                    {'key': 'totals', 'outcomes': [{'name': 'Over', 'price': 1.9, 'point': 2.5}, {'name': 'Under', 'price': 1.9, 'point': 2.5}]}]}]})
        return ev, {'x-requests-remaining': '480'}
    raise RuntimeError('url inesperada ' + url)

extras._http = fake
os.environ['API_FOOTBALL_KEY'] = 'x'; os.environ['ODDS_API_KEY'] = 'y'
out2 = tempfile.mkdtemp()
d3 = engine.main(raw, now, out2)
print('fuentes:', d3['src'])
sch = [m for m in d3['matches'] if m['s'] == 'scheduled']
print('con bajas', sum('inj' in m for m in sch), 'con córners', sum('cr' in m for m in sch), 'con cuotas', sum('od' in m for m in sch))
x = next(m for m in sch if 'cr' in m and 'od' in m)
print(x['cr'], x['od'])
assert any(m.get('inj', {}).get('h') for m in sch) and any('cr' in m for m in sch) and any('od' in m for m in sch)
assert d3['src']['af'].startswith('ok') and d3['src']['odds'].startswith('ok')
# segunda ejecución a la hora: las cuotas se reutilizan (no gasta créditos)
c0 = calls['odds']
d4 = engine.main(raw, now + timedelta(hours=1), out2)
assert calls['odds'] == c0, 'volvió a pedir cuotas'
print('cuotas reutilizadas:', d4['src']['odds'])
# error de plan en API-Football: no debe romper nada
def bad(url, headers=None, timeout=40):
    if 'api-sports' in url:
        return {'errors': {'plan': 'Free plans do not have access to this season'}, 'response': []}, {}
    return fake(url, headers, timeout)
extras._http = bad
d5 = engine.main(raw, now, tempfile.mkdtemp())
print('con plan sin acceso:', d5['src']['af'])
assert d5['src']['af'].startswith('error') and len(d5['matches']) > 0
print('OK extras')
