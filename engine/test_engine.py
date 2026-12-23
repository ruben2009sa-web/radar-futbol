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

# ---- extras con APIs simuladas (lesiones, córners, cuotas) ----
import urllib.parse as up
import extras
extras.PAUSE = 0
import fdco
fdco.GET = lambda u: ''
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


# ---------- camino completo: tres temporadas de CSV, cuotas y mercado ----------
import extras, fdco, modelo
random.seed(11)
nm = 'Almansa Burgos Cartagena Dudar Elche Fuenlabrada Getafe Huesca Ibiza Jerez Leganes Murcia Numancia Oviedo Ponferradina Villarreal'.split()
S_ = {t: (random.uniform(.7, 1.5), random.uniform(.7, 1.4)) for t in nm}
def csv_season(y, upto):
    L = ['Div,Date,HomeTeam,AwayTeam,FTHG,FTAG,HS,AS,HST,AST,HC,AC,HY,AY,HR,AR,B365H,B365D,B365A']
    t = datetime(y, 8, 15, tzinfo=timezone.utc); ps = [(h, a) for h in nm for a in nm if h != a]; random.shuffle(ps); out = []
    for i, (h, a) in enumerate(ps):
        d = t + timedelta(days=i // 8 * 7 if y < 2026 else i // 8 * 5)
        lh, la = 1.5 * S_[h][0] * S_[a][1], 1.15 * S_[a][0] * S_[h][1]
        q = modelo.fair([1 / x for x in _p(lh, la)])
        o = [round(max(1.02, 1 / (x * 1.05)), 2) for x in q]
        out.append((h, a, d, o))
        if d < upto:
            L.append(','.join(map(str, ['X', d.strftime('%d/%m/%Y'), h, a, poisson(lh), poisson(la), 12, 10, poisson(lh * 3), poisson(la * 3), poisson(5.5), poisson(4.5), poisson(2), poisson(2), 0, 0, *o])))
    return '\n'.join(L), out
def _p(lh, la):
    a, b = modelo._pois(lh), modelo._pois(la)
    return [sum(a[i] * b[j] for i in range(11) for j in range(11) if (i > j, i == j, i < j)[k]) for k in range(3)]
C = {'2627': csv_season(2026, now), '2526': csv_season(2025, now), '2425': csv_season(2024, now)}
fdco.ROWS.clear(); fdco.GET = lambda u: C[u.split('/')[-2]][0]
played = {tuple(r.split(',')[2:4]): r.split(',')[4:6] for r in C['2627'][0].split('\n')[1:]}
ids = {t: i + 1 for i, t in enumerate(nm)}
ev = []
raw = []
for i, (h, a, d, o) in enumerate(C['2627'][1]):
    r = played.get((h, a)); t = d + timedelta(hours=18)
    raw.append({'id': i, 'utcDate': t.strftime('%Y-%m-%dT%H:%M:%SZ'), 'status': 'FINISHED' if r else 'TIMED', 'homeTeam': {'id': ids[h], 'shortName': h, 'name': h + ' FC'},
                'awayTeam': {'id': ids[a], 'shortName': a, 'name': a + ' FC'}, 'score': {'fullTime': {'home': int(r[0]) if r else None, 'away': int(r[1]) if r else None}}})
    if not r and i % 2 == 0:
        ev.append({'lg': 'ES', 'h': h, 'a': a, 't': t.strftime('%Y-%m-%dT%H:%M:%SZ'), '1': o[0], 'X': o[1], '2': o[2], 'o25': 1.9, 'u25': 1.9})
os.environ['ODDS_API_KEY'] = 'prueba'
out = tempfile.mkdtemp()
st = now.strftime('%Y-%m-%dT%H:%M:%SZ')
json.dump({'t': st, 'ev': ev, 'rem': 100}, open(os.path.join(out, 'odds.json'), 'w'))
json.dump({'t': st, 'ev': [{'cp': 'CDR', 'h': 'Almansa', 'a': 'Burgos', 't': '2026-12-17T20:00:00Z', 'bk': [{'k': 'winamax_fr', '1': 2.0, 'X': 3.4, '2': 3.6}]},
                          {'cp': 'CDR', 'h': 'Pueblo', 'a': 'Burgos', 't': '2026-12-17T20:00:00Z', 'bk': [{'k': 'otra', '1': 9, 'X': 5, '2': 1.3}]}], 'rem': 100}, open(os.path.join(out, 'cups.json'), 'w'))
engine.FREEZE_H = 200
import time; t0 = time.time()
d = engine.main({'ES': raw}, now, out)
print('segundos', round(time.time() - t0, 1), d['src'], d['model'])
up = [m for m in d['matches'] if m['s'] == 'scheduled']
assert {'mercado', 'modelo'} <= {m['by'] for m in up}
for m in up:
    assert abs(sum(m['p']) - 1) < .001 and not [k for k in m if k[0] == '_'], m
    assert (m['by'] == 'mercado') == bool(m.get('od')) or m.get('cup')
    assert m['g']['o15'] > m['g']['o25'] > m['g']['o35']
assert len([m for m in up if m.get('cup')]) == 2 and d['stats']['backtest']['n'] > 50
s = d['stats']['backtest']; assert s['brier'] < s['base'], s
H1 = json.load(open(os.path.join(out, 'history.json'))); assert H1 and all('p' in h for h in H1)
print('OK camino completo:', len(up), 'partidos,', len(H1), 'en el historial')
