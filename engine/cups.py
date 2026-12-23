"""Copas (Copa del Rey, Supercopa, FA Cup...) con The Odds API: partidos y cuotas.

football-data.org gratis no incluye copas, así que los partidos salen de The Odds API.
Las probabilidades salen de las cuotas de varias casas sin su margen. Si los dos equipos juegan en la misma
liga, se añade también lo que dice el modelo propio.
Una descarga cada 20 h como mucho; el descubrimiento de competiciones (/sports) no gasta créditos.
"""
import json, os, re, urllib.error, urllib.parse, urllib.request
from datetime import datetime, timedelta

import modelo

ODDS = 'https://api.the-odds-api.com/v4'
EVERY_H = 20
MIN_LEFT = 40
MAX_SPORTS = 6
# patrón en (clave + título) -> (código interno, nombre)
KNOWN = [
    (r'copa.?del.?rey', 'CDR', 'Copa del Rey'),
    (r'supercopa', 'SCE', 'Supercopa'),
    (r'fa.?cup', 'FAC', 'FA Cup'),
    (r'efl.?cup|league.?cup|carabao', 'EFL', 'Copa de la Liga'),
    (r'community.?shield', 'CSH', 'Community Shield'),
    (r'coppa.?italia', 'CIT', 'Coppa Italia'),
    (r'supercoppa', 'SCI', 'Supercoppa'),
    (r'dfb', 'DFB', 'DFB-Pokal'),
    (r'coupe.?de.?france', 'CFR', 'Copa de Francia'),
    (r'ta[cç]a.?de.?portugal|taca', 'TDP', 'Taça de Portugal'),
    (r'knvb|toto', 'KNV', 'Copa de Holanda'),
]
NAMES = {c: n for _, c, n in KNOWN}


def _http(url, timeout=40):
    with urllib.request.urlopen(urllib.request.Request(url), timeout=timeout) as r:
        return json.load(r), {k.lower(): v for k, v in r.headers.items()}


def discover(key):
    data, _ = _http(f'{ODDS}/sports/?' + urllib.parse.urlencode({'apiKey': key}))
    out = []
    for s in data:
        if not s.get('active') or 'soccer' not in s.get('key', ''):
            continue
        txt = (s.get('key', '') + ' ' + s.get('title', '')).lower()
        for pat, code, name in KNOWN:
            if re.search(pat, txt):
                out.append((s['key'], code))
                break
    return out[:MAX_SPORTS]


def fetch(key, prev, now):
    try:
        t0 = datetime.fromisoformat(prev['t'].replace('Z', '+00:00'))
        if now - t0 < timedelta(hours=EVERY_H):
            return prev.get('ev', []), 'reutilizadas', prev.get('rem'), prev.get('t'), False
    except Exception:
        pass
    try:
        sports = discover(key)
    except Exception as e:
        return prev.get('ev', []), 'error: ' + str(e)[:80], prev.get('rem'), prev.get('t'), False
    ev, rem = [], None
    for sk, code in sports:
        if rem is not None and rem < MIN_LEFT:
            break
        url = f'{ODDS}/sports/{sk}/odds/?' + urllib.parse.urlencode(
            {'apiKey': key, 'regions': 'eu', 'markets': 'h2h,totals', 'oddsFormat': 'decimal'})
        try:
            data, h = _http(url)
        except Exception:
            continue
        try:
            rem = float(h.get('x-requests-remaining'))
        except Exception:
            pass
        for e in data:
            row = {'cp': code, 'h': e['home_team'], 'a': e['away_team'], 't': e['commence_time'], 'bk': []}
            for b in e.get('bookmakers', []):
                r = {'k': b['key']}
                for mk in b.get('markets', []):
                    if mk['key'] == 'h2h':
                        for o in mk['outcomes']:
                            if o['name'] == e['home_team']: r['1'] = o['price']
                            elif o['name'] == e['away_team']: r['2'] = o['price']
                            elif o['name'].lower() == 'draw': r['X'] = o['price']
                    elif mk['key'] == 'totals':
                        for o in mk['outcomes']:
                            if o.get('point') == 2.5:
                                r['o25' if o['name'] == 'Over' else 'u25'] = o['price']
                if '1' in r and '2' in r and 'X' in r:
                    row['bk'].append(r)
            if row['bk']:
                ev.append(row)
    return ev, f'ok · {len(sports)} competiciones · {len(ev)} partidos', rem, now.strftime('%Y-%m-%dT%H:%M:%SZ'), True


def market_probs(bks):
    """Probabilidades 1X2 medias sin margen de la casa."""
    acc = [0.0, 0.0, 0.0]
    n = 0
    for b in bks:
        inv = [1 / b['1'], 1 / b['X'], 1 / b['2']]
        s = sum(inv)
        for i in range(3):
            acc[i] += inv[i] / s
        n += 1
    return [x / n for x in acc] if n else None


def run(key, matches_out, models, now, out_dir, extras, own, team_d, crests=None):
    """Añade los partidos de copas a matches_out. models: liga -> (modelo, ms, feats, elo, info, fin)."""
    path = os.path.join(out_dir, 'cups.json')
    try:
        with open(path, encoding='utf-8') as f:
            prev = json.load(f)
    except Exception:
        prev = {}
    ev, status, rem, stamp, fresh = fetch(key, prev, now)
    if fresh:
        with open(path, 'w', encoding='utf-8') as f:
            json.dump({'t': stamp, 'ev': ev, 'rem': rem}, f, ensure_ascii=False, separators=(',', ':'))
    if status.startswith('error'):
        return status
    teams = {}
    for lg, (model, ms, feats, elo, info, fin) in models.items():
        d = {}
        for m in ms:
            for id_, a, f in ((m['hid'], m['hn'], m['hf']), (m['aid'], m['an'], m['af'])):
                d[id_] = (a, f)
        teams[lg] = d
    horizon = now + timedelta(days=8)
    n = nm = 0
    for e in ev:
        try:
            t = datetime.fromisoformat(e['t'].replace('Z', '+00:00'))
        except Exception:
            continue
        if t > horizon or t < now - timedelta(hours=4):
            continue
        found = None
        for lg, d in teams.items():
            if lg == 'CL':
                continue
            pool = {extras.norm_name(x): i for i, af in d.items() for x in af if x}
            hid, aid = pool.get(extras.best(e['h'], pool)), pool.get(extras.best(e['a'], pool))
            if hid is not None and aid is not None and hid != aid:
                found = (lg, hid, aid)
                break
        wm = next((x for x in e['bk'] if x['k'] == 'winamax_fr'), None)
        mp = market_probs(e['bk'])
        row = {'id': f"{e['cp']}{t.strftime('%y%m%d')}{extras.norm_name(e['h'])[:6]}{extras.norm_name(e['a'])[:6]}".replace(' ', ''),
               'lg': e['cp'], 'hn': e['h'], 'an': e['a'], 't': t.strftime('%Y-%m-%dT%H:%M:%SZ'),
               's': 'live' if t < now else 'scheduled', 'cup': 1}
        pm = ov25 = None
        if found:
            lg, hid, aid = found
            model, ms, feats, elo, info, fin = models[lg]
            pm = own(lg, hid, aid)
        if not (pm or mp):
            continue
        ov = [modelo.fair([x['o25'], x['u25']])[0] for x in e['bk'] if 'o25' in x and 'u25' in x]
        o25 = sum(ov) / len(ov) if ov else pm[1] if pm else None
        p = mp or pm[0]
        row['p'] = [round(v, 4) for v in p]
        row['by'] = 'mercado' if mp else 'modelo'
        if pm:
            row['pm'] = [round(v, 4) for v in pm[0]]
            row['d'] = {'h': team_d(hid, info, elo, t, False), 'a': team_d(aid, info, elo, t, False), 'h2h': []}
            n += 1
        else:
            row['d'] = {'h': {}, 'a': {}, 'h2h': []}
            nm += 1
        row['mk'] = 0 if pm else 1
        xg, row['g'], row['ml'] = modelo.goals(p, o25)
        row['xg'] = [round(x, 2) for x in xg]
        if wm:
            row['od'] = {k: wm[k] for k in ('1', 'X', '2', 'o25', 'u25') if k in wm}
            row['od']['t'] = stamp
        if crests:
            for side, nm_ in (('hc', e['h']), ('ac', e['a'])):
                k_ = extras.best(nm_, crests.keys())
                if k_:
                    row[side] = crests[k_]
        matches_out.append(row)
    return f'{status} · modelo propio en {n}, por cuotas en {nm}' + (f' · créditos {rem:g}' if rem is not None else '')
