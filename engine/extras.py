"""Módulos OPCIONALES del motor: lesiones y córners (API-Football) y cuotas de Winamax (The Odds API).

Solo se activan si existen las claves como secretos de GitHub (API_FOOTBALL_KEY y ODDS_API_KEY).
Si una fuente falla, el resto sigue: el estado de cada una se guarda en data.json y la app lo muestra.
Solo biblioteca estándar.
"""
import json, math, os, re, time, unicodedata, urllib.error, urllib.parse, urllib.request
from datetime import datetime, timedelta, timezone
from difflib import SequenceMatcher

AF = 'https://v3.football.api-sports.io'
ODDS = 'https://api.the-odds-api.com/v4'
AF_IDS = {'EN': 39, 'ES': 140, 'DE': 78, 'IT': 135, 'FR': 61, 'CL': 2, 'EN2': 40, 'NL': 88, 'PT': 94}
ODDS_SPORTS = {'EN': 'soccer_epl', 'ES': 'soccer_spain_la_liga', 'DE': 'soccer_germany_bundesliga',
               'IT': 'soccer_italy_serie_a', 'FR': 'soccer_france_ligue_one', 'CL': 'soccer_uefa_champs_league',
               'EN2': 'soccer_efl_champ', 'NL': 'soccer_netherlands_eredivisie', 'PT': 'soccer_portugal_primeira_liga'}
PAUSE = 2.3            # API-Football gratis: 30 peticiones por minuto
AF_BUDGET = int(os.environ.get('AF_BUDGET', '45'))   # peticiones por ejecución (el plan gratis da 100 al día)
ODDS_EVERY_H = 20      # las cuotas se bajan como mucho una vez cada 20 h (500 créditos al mes)
ODDS_MIN_LEFT = 15     # si quedan menos créditos, no se pide más
CORNER_PRIOR = 5.1     # córners medios por equipo y partido, para suavizar muestras pequeñas
CORNER_VR = 1.3        # varianza = 1,3 × media (los córners se dispersan más que Poisson)

SCORERS = {}  # goleadores por liga (los rellena scorers)
TABLES = {}   # clasificaciones completas (las rellena fdco); el motor las vuelca en data.json

STOP = {'fc', 'cf', 'afc', 'sc', 'ud', 'cd', 'sv', 'vfl', 'vfb', 'fsv', 'fk', 'ac', 'as', 'ss', 'ssc', 'us', 'club', 'de',
        'the', 'calcio', '1899', '1907', '04', '05', '09', '1846', '1900'}
ALIAS = {'spurs': 'tottenham', 'wolves': 'wolverhampton', 'man utd': 'manchester united', 'man united': 'manchester united',
         'man city': 'manchester city',
         # así escribe football-data.co.uk a equipos que si no se confunden con otros
         'ath madrid': 'atletico madrid', 'atleti': 'atletico madrid', 'ath bilbao': 'athletic', 'athletic club': 'athletic', 'athletic bilbao': 'athletic',
         'paris sg': 'paris saint germain', 'stade rennais': 'rennes', 'stade rennais fc 1901': 'rennes', 'sp lisbon': 'sporting', 'sporting cp': 'sporting', 'sporting lisbon': 'sporting',
         'sporting clube de portugal': 'sporting', 'sp gijon': 'sporting gijon', 'sp braga': 'braga', 'sporting clube de braga': 'braga',
         'guimaraes': 'vitoria', 'vitoria sc': 'vitoria', 'vitoria guimaraes': 'vitoria', 'nijmegen': 'nec', 'nec nijmegen': 'nec', 'nottm forest': 'nottingham forest', 'psg': 'paris saint germain'}


def _http(url, headers=None, timeout=40):
    req = urllib.request.Request(url, headers=headers or {})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r), {k.lower(): v for k, v in r.headers.items()}


# ---------- emparejar nombres de equipos entre fuentes ----------
def norm_name(s):
    s = unicodedata.normalize('NFKD', str(s or '')).encode('ascii', 'ignore').decode().lower().replace('&', ' and ')
    s = re.sub(r'[^a-z0-9]+', ' ', s).strip()
    s = ALIAS.get(s, s)
    return ' '.join(t for t in s.split() if t not in STOP) or s


def score(a, b):
    if a == b:
        return 1.0
    ta, tb = a.split(), b.split()
    if not ta or not tb:
        return 0.0
    sh, lo = (ta, tb) if len(ta) <= len(tb) else (tb, ta)
    ok = all(any(x == y or (min(len(x), len(y)) >= 3 and (x.startswith(y) or y.startswith(x))) for y in lo) for x in sh)
    if ok:
        return 1.0 if len(sh) == len(lo) else 0.9
    sm = SequenceMatcher(None, a, b)
    if sm.real_quick_ratio() < .7 or sm.quick_ratio() < .7:
        return 0.0
    return sm.ratio()


def best(name, pool, thr=0.8):
    """pool: iterable de nombres ya normalizados. Devuelve el más parecido o None."""
    n = norm_name(name)
    top, key = 0.0, None
    for p in pool:
        s = score(n, p)
        if s > top:
            top, key = s, p
    return key if top >= thr else None


def names(m, side):
    """Nombres normalizados posibles de un equipo de nuestro partido."""
    return {norm_name(m.get('_' + side + 'f')), norm_name(m.get(side + 'n'))} - {''}


# ---------- API-Football ----------
class AFApi:
    def __init__(self, key, budget):
        self.key, self.left, self.used, self.err = key, budget, 0, None

    def get(self, path, params):
        if self.err or self.left <= 0:
            return None
        if self.used:
            time.sleep(PAUSE)
        try:
            data, h = _http(AF + path + '?' + urllib.parse.urlencode(params), {'x-apisports-key': self.key})
        except urllib.error.HTTPError as e:
            self.err = f'HTTP {e.code}'
            return None
        except Exception as e:
            self.err = str(e)[:100]
            return None
        self.left -= 1
        self.used += 1
        rem = str(h.get('x-ratelimit-requests-remaining', ''))
        if rem.isdigit() and int(rem) <= 3:
            self.left = 0
        er = data.get('errors')
        if er:
            self.err = '; '.join(str(v) for v in (er.values() if isinstance(er, dict) else er))[:160]
            return None
        return data.get('response') or []


def nb_over(mean, line, vr=CORNER_VR):
    """P(córners totales > línea) con binomial negativa."""
    var = mean * vr
    p, r = mean / var, mean * mean / (var - mean)
    k_max = int(math.floor(line))
    cdf = 0.0
    for k in range(k_max + 1):
        cdf += math.exp(math.lgamma(k + r) - math.lgamma(r) - math.lgamma(k + 1) + r * math.log(p) + k * math.log(1 - p))
    return max(0.0, min(1.0, 1 - cdf))


def af_injuries(api, dates):
    by = {}
    for d in dates:
        resp = api.get('/injuries', {'date': d})
        if resp is None:
            break
        for it in resp:
            tn = (it.get('team') or {}).get('name')
            pl = it.get('player') or {}
            if tn and pl.get('name'):
                by.setdefault(norm_name(tn), {})[pl['name']] = {'n': pl['name'], 't': 'dud' if 'quest' in str(pl.get('type', '')).lower() else 'out',
                                                                 'r': str(pl.get('reason') or '')[:40]}
    return {k: list(v.values()) for k, v in by.items()}


def af_corners(api, matches, cache, now):
    """Baja las estadísticas de córners de partidos recientes de los equipos que juegan pronto (con presupuesto)."""
    leagues = sorted({m['lg'] for m in matches if m['lg'] in AF_IDS})
    wanted = set()
    for m in matches:
        wanted |= names(m, 'h') | names(m, 'a')
    season = now.year if now.month >= 7 else now.year - 1
    d1, d2 = (now - timedelta(days=45)).strftime('%Y-%m-%d'), now.strftime('%Y-%m-%d')
    pending = []
    for lg in leagues:
        resp = api.get('/fixtures', {'league': AF_IDS[lg], 'season': season, 'from': d1, 'to': d2, 'status': 'FT'})
        if resp is None:
            break
        for it in resp:
            fid = str((it.get('fixture') or {}).get('id'))
            if fid in cache:
                continue
            t = (it.get('fixture') or {}).get('date') or ''
            hn, an = it['teams']['home']['name'], it['teams']['away']['name']
            if best(hn, wanted) or best(an, wanted):
                pending.append((t, fid, hn, an, lg))
    for t, fid, hn, an, lg in sorted(pending, reverse=True):
        resp = api.get('/fixtures/statistics', {'fixture': fid})
        if resp is None:
            break
        vals = {}
        for e in resp:
            for s in e.get('statistics') or []:
                if s.get('type') == 'Corner Kicks' and isinstance(s.get('value'), int):
                    vals[(e.get('team') or {}).get('name')] = s['value']
        if hn in vals and an in vals:
            cache[fid] = {'t': t, 'h': hn, 'a': an, 'hc': vals[hn], 'ac': vals[an], 'lg': lg}
    cut = (now - timedelta(days=150)).strftime('%Y-%m-%d')
    for k in [k for k, v in cache.items() if v['t'][:10] < cut]:
        del cache[k]


def corner_forecast(m, cache, memo):
    """Media de córners a favor y en contra de cada equipo (últimos 8) y probabilidades por línea."""
    def stats_for(side):
        pool = names(m, side)
        out = []
        for v in sorted(cache.values(), key=lambda x: x['t'], reverse=True):
            for who, f, c in ((v['h'], v['hc'], v['ac']), (v['a'], v['ac'], v['hc'])):
                if who not in memo:
                    memo[who] = norm_name(who)
                if any(score(memo[who], p) >= 0.8 for p in pool):
                    out.append((f, c))
        out = out[:8]
        n = len(out)
        if n < 3:
            return None
        f = (sum(x[0] for x in out) + 4 * CORNER_PRIOR) / (n + 4)
        c = (sum(x[1] for x in out) + 4 * CORNER_PRIOR) / (n + 4)
        return f, c, n
    h, a = stats_for('h'), stats_for('a')
    if not h or not a:
        return None
    lh, la = (h[0] + a[1]) / 2, (a[0] + h[1]) / 2
    tot = lh + la
    base = math.floor(tot - 0.5) + 0.5
    lines = {}
    for ln in (base - 1, base, base + 1):
        lines[f'{ln:.1f}'] = round(nb_over(tot, ln), 4)
    return {'lh': round(lh, 1), 'la': round(la, 1), 'tot': round(tot, 1), 'n': min(h[2], a[2]), 'lines': lines,
            'h': [round(h[0], 1), round(h[1], 1), h[2]], 'a': [round(a[0], 1), round(a[1], 1), a[2]]}


# ---------- The Odds API (Winamax) ----------
def fetch_odds(key, leagues, prev, now):
    """Una descarga por día como mucho. Devuelve (eventos, estado, créditos restantes)."""
    t0 = None
    try:
        t0 = datetime.fromisoformat(prev['t'].replace('Z', '+00:00'))
    except Exception:
        pass
    if t0 and (now - t0) < timedelta(hours=ODDS_EVERY_H):
        return prev.get('ev', []), 'ok (reutilizadas, de hace %d h)' % round((now - t0).total_seconds() / 3600), prev.get('rem')
    ev, rem, err, got = [], None, None, 0
    for lg in leagues:
        sk = ODDS_SPORTS.get(lg)
        if not sk:
            continue
        if rem is not None and rem < ODDS_MIN_LEFT:
            err = f'quedan solo {rem:g} créditos este mes'
            break
        url = f'{ODDS}/sports/{sk}/odds/?' + urllib.parse.urlencode(
            {'apiKey': key, 'bookmakers': 'winamax_fr', 'markets': 'h2h,totals', 'oddsFormat': 'decimal'})
        try:
            data, h = _http(url)
        except urllib.error.HTTPError as e:
            if e.code in (401, 403):
                err = 'clave no válida o sin créditos'
                break
            if e.code == 429:
                err = 'límite de peticiones'
                break
            continue
        except Exception as e:
            err = str(e)[:80]
            break
        try:
            rem = float(h.get('x-requests-remaining'))
        except Exception:
            pass
        got += 1
        for e in data:
            bk = next((b for b in e.get('bookmakers', []) if b.get('key') == 'winamax_fr'), None)
            if not bk:
                continue
            row = {'lg': lg, 'h': e['home_team'], 'a': e['away_team'], 't': e['commence_time']}
            for mk in bk.get('markets', []):
                if mk['key'] == 'h2h':
                    for o in mk['outcomes']:
                        if o['name'] == e['home_team']: row['1'] = o['price']
                        elif o['name'] == e['away_team']: row['2'] = o['price']
                        elif o['name'].lower() == 'draw': row['X'] = o['price']
                elif mk['key'] == 'totals':
                    for o in mk['outcomes']:
                        if o.get('point') == 2.5:
                            row['o25' if o['name'] == 'Over' else 'u25'] = o['price']
            if len(row) > 4:
                ev.append(row)
    if not got:
        return prev.get('ev', []), 'error: ' + (err or 'sin respuesta'), prev.get('rem')
    return ev, 'ok' + (f' (aviso: {err})' if err else ''), rem


def attach_odds(matches, ev, stamp):
    import modelo
    for m in matches:
        if m['s'] == 'final':
            continue
        mt = datetime.fromisoformat(m['t'].replace('Z', '+00:00'))
        hs, as_ = names(m, 'h'), names(m, 'a')
        for e in ev:
            if e['lg'] != m['lg']:
                continue
            try:
                if abs((datetime.fromisoformat(e['t'].replace('Z', '+00:00')) - mt).total_seconds()) > 6 * 3600:
                    continue
            except Exception:
                continue
            if best(e['h'], hs) and best(e['a'], as_):
                m['od'] = {k: e[k] for k in ('1', 'X', '2', 'o25', 'u25') if k in e}
                m['od']['t'] = stamp
                o = m['od']
                if all(o.get(k, 0) > 1 for k in ('1', 'X', '2')) and m.get('p'):
                    # hay cuotas: manda el mercado sin su margen y lo del modelo queda como segunda opinión
                    m['pm'] = m['p']
                    p = modelo.fair([o['1'], o['X'], o['2']])
                    o25 = modelo.fair([o['o25'], o['u25']])[0] if o.get('o25', 0) > 1 and o.get('u25', 0) > 1 else m.get('_o')
                    xg, m['g'], m['ml'] = modelo.goals(p, o25)
                    m['p'], m['xg'], m['by'] = [round(v, 4) for v in p], [round(x, 2) for x in xg], 'mercado'
                break


# ---------- punto de entrada ----------
def load_json(p, d):
    try:
        with open(p, encoding='utf-8') as f:
            return json.load(f)
    except Exception:
        return d


def enrich(matches, out_dir, now):
    """Añade lesiones, córners y cuotas a los partidos próximos. Devuelve el estado de cada fuente."""
    st = {'af': 'no configurada', 'odds': 'no configurada', 'fd': 'sin datos'}
    up = [m for m in matches if m['s'] != 'final' and datetime.fromisoformat(m['t'].replace('Z', '+00:00')) < now + timedelta(days=4)]
    key = os.environ.get('API_FOOTBALL_KEY', '').strip()
    if key and up:
        api = AFApi(key, AF_BUDGET)
        cpath = os.path.join(out_dir, 'corners.json')
        cache = load_json(cpath, {})
        dates = sorted({m['t'][:10] for m in up})[:4]
        inj = af_injuries(api, dates)
        n_inj = n_cr = 0
        if not api.err:
            af_corners(api, up, cache, now)
        if cache:
            with open(cpath, 'w', encoding='utf-8') as f:
                json.dump(cache, f, ensure_ascii=False, separators=(',', ':'))
        memo = {}
        for m in up:
            lst = []
            for side in ('h', 'a'):
                key_ = best(m['hn' if side == 'h' else 'an'], inj) or best(m.get('_' + side + 'f') or '', inj) if inj else None
                lst.append(inj.get(key_, []) if key_ else [])
            if inj:
                m['inj'] = {'h': lst[0], 'a': lst[1]}
                n_inj += bool(lst[0] or lst[1])
            if cache:
                c = corner_forecast(m, cache, memo)
                if c:
                    m['cr'] = c
                    n_cr += 1
        if api.err and not (n_inj or n_cr):
            st['af'] = 'error: ' + api.err
        else:
            st['af'] = f'ok · {api.used} peticiones · bajas en {n_inj} partidos · córners en {n_cr}' + (f' · aviso: {api.err}' if api.err else '')
    if up:
        try:
            import fdco
            st['fd'] = fdco.attach([m for m in matches if m['s'] != 'final'], now, tables=TABLES)
        except Exception as e:
            st['fd'] = 'error: ' + str(e)[:100]
    okey = os.environ.get('ODDS_API_KEY', '').strip()
    if okey and up:
        opath = os.path.join(out_dir, 'odds.json')
        prev = load_json(opath, {})
        soon = sorted({m['lg'] for m in up if datetime.fromisoformat(m['t'].replace('Z', '+00:00')) < now + timedelta(days=3)})
        ev, s, rem = fetch_odds(okey, soon, prev, now)
        if not s.startswith('error'):
            stamp = prev['t'] if s.startswith('ok (reutilizadas') and prev.get('t') else now.strftime('%Y-%m-%dT%H:%M:%SZ')
            if not s.startswith('ok (reutilizadas'):
                with open(opath, 'w', encoding='utf-8') as f:
                    json.dump({'t': stamp, 'ev': ev, 'rem': rem}, f, ensure_ascii=False, separators=(',', ':'))
            attach_odds(up, ev, stamp)
        n = sum(1 for m in up if m.get('od'))
        st['odds'] = (s if s.startswith('error') else f'{s} · cuotas en {n} partidos' + (f' · créditos restantes {rem:g}' if rem is not None else ''))
    if up:
        try:
            import scorers
            st['sc'], sd = scorers.run([m for m in matches if m['s'] != 'final'], out_dir, now)
            SCORERS.update(sd)
        except Exception as e:
            st['sc'] = 'error: ' + str(e)[:100]
    return st
