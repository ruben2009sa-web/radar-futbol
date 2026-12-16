"""Estadísticas por partido gratis y sin clave, de football-data.co.uk (CSV públicos).

De cada partido jugado saca córners, tarjetas (amarillas + rojas), tiros y tiros a puerta.
Con la media de cada equipo (a favor y en contra, últimos 10) y la media de la liga calcula lo esperado
en cada partido próximo. Solo biblioteca estándar. Si la descarga falla, el resto del motor sigue.
"""
import csv, io, urllib.request
from datetime import datetime

from extras import best, norm_name, nb_over, names

BASE = 'https://www.football-data.co.uk/mmz4281/{s}/{c}.csv'
CODES = {'EN': 'E0', 'EN2': 'E1', 'ES': 'SP1', 'DE': 'D1', 'IT': 'I1', 'FR': 'F1', 'NL': 'N1', 'PT': 'P1'}
LAST = 10      # partidos que cuentan por equipo
K = 3          # peso de la media de la liga para suavizar muestras pequeñas
VR = {'c': 1.3, 't': 1.2}
# métrica -> (columna local, columna visitante)
COLS = {'c': ('HC', 'AC'), 's': ('HS', 'AS'), 'sot': ('HST', 'AST')}


def seasons(now):
    y = now.year if now.month >= 7 else now.year - 1
    f = lambda a: f'{a % 100:02d}{(a + 1) % 100:02d}'
    return [f(y), f(y - 1)]


def _num(r, k):
    try:
        return float(r[k])
    except Exception:
        return None


def parse(text):
    """Lista de partidos con estadísticas, de más antiguo a más reciente."""
    out = []
    for r in csv.DictReader(io.StringIO(text.lstrip('﻿'))):
        h, a = r.get('HomeTeam'), r.get('AwayTeam')
        d = None
        for fmt in ('%d/%m/%Y', '%d/%m/%y'):
            try:
                d = datetime.strptime((r.get('Date') or '').strip(), fmt)
                break
            except Exception:
                pass
        if not (h and a and d):
            continue
        row = {'d': d, 'h': h, 'a': a}
        gh, ga_ = _num(r, 'FTHG'), _num(r, 'FTAG')
        if gh is None or ga_ is None:
            continue
        row['g'] = (gh, ga_)
        ok = True
        for k, (ch, ca) in COLS.items():
            vh, va = _num(r, ch), _num(r, ca)
            if vh is None or va is None:
                ok = False
                break
            row[k] = (vh, va)
        yh, ya, rh, ra = (_num(r, x) for x in ('HY', 'AY', 'HR', 'AR'))
        if not ok or None in (yh, ya):
            continue
        row['t'] = (yh + (rh or 0), ya + (ra or 0))
        out.append(row)
    out.sort(key=lambda x: x['d'])
    return out


def download(lg, now, get=None):
    get = get or (lambda u: urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0'}), timeout=40).read().decode('utf-8', 'ignore'))
    rows, cur = [], 0
    for i, s in enumerate(reversed(seasons(now))):
        try:
            p = parse(get(BASE.format(s=s, c=CODES[lg])))
        except Exception:
            continue
        rows += p
        cur = len(p)  # la última iteración es la temporada en curso
    return rows, cur


def build_table(rows):
    """Clasificación completa, forma y récord de local/visitante con los partidos de la temporada."""
    T = {}
    def rec(): return {'pl': 0, 'w': 0, 'd': 0, 'l': 0, 'gf': 0, 'ga': 0}
    for r in rows:
        for who, side, gf, ga in ((r['h'], 'h', r['g'][0], r['g'][1]), (r['a'], 'a', r['g'][1], r['g'][0])):
            t = T.setdefault(who, {'n': who, 'all': rec(), 'h': rec(), 'a': rec(), 'f': []})
            for k in ('all', side):
                x = t[k]
                x['pl'] += 1; x['gf'] += int(gf); x['ga'] += int(ga)
                x['w' if gf > ga else 'd' if gf == ga else 'l'] += 1
            t['f'].append('W' if gf > ga else 'D' if gf == ga else 'L')
    out = []
    for t in T.values():
        a = t['all']
        out.append({'n': t['n'], 'pl': a['pl'], 'w': a['w'], 'd': a['d'], 'l': a['l'], 'gf': a['gf'], 'ga': a['ga'],
                    'pts': 3 * a['w'] + a['d'], 'f': ''.join(t['f'][-5:]), 'hm': t['h'], 'aw': t['a']})
    out.sort(key=lambda x: (-x['pts'], -(x['gf'] - x['ga']), -x['gf']))
    for i, x in enumerate(out):
        x['pos'] = i + 1
    return out


def team_stats(rows, metric, tkey, lg_avg):
    """Media a favor y en contra, suavizada hacia la media de la liga, últimos LAST partidos."""
    lst = [(r[metric][0], r[metric][1]) if r['_h'] == tkey else (r[metric][1], r[metric][0]) for r in rows if tkey in (r['_h'], r['_a'])][-LAST:]
    n = len(lst)
    if not n:
        return None
    f = (sum(x[0] for x in lst) + K * lg_avg / 2) / (n + K)
    c = (sum(x[1] for x in lst) + K * lg_avg / 2) / (n + K)
    return f, c, n


def forecast(m, rows):
    pool = set()
    for r in rows:
        r['_h'], r['_a'] = norm_name(r['h']), norm_name(r['a'])
        pool.add(r['_h'])
        pool.add(r['_a'])
    keys = []
    for side in ('h', 'a'):
        k = None
        for nm in names(m, side):
            k = best(nm, pool)
            if k:
                break
        keys.append(k)
    if not all(keys) or keys[0] == keys[1]:
        return None
    res, nmin = {}, 99
    for met in ('c', 't', 's', 'sot'):
        lg = sum(r[met][0] + r[met][1] for r in rows) / len(rows)
        h, a = team_stats(rows, met, keys[0], lg), team_stats(rows, met, keys[1], lg)
        if not h or not a:
            return None
        lh, la = (h[0] + a[1]) / 2, (a[0] + h[1]) / 2
        e = {'h': round(lh, 2), 'a': round(la, 2), 'tot': round(lh + la, 2), 'lg': round(lg, 2),
             'fh': [round(h[0], 1), round(h[1], 1)], 'fa': [round(a[0], 1), round(a[1], 1)]}
        if met in VR:
            tot = lh + la
            base = int(tot - 0.5) + 0.5
            e['lines'] = {f'{ln:.1f}': round(nb_over(tot, ln, VR[met]), 4) for ln in (base - 1, base, base + 1)}
        res[met] = e
        nmin = min(nmin, h[2], a[2])
    res['n'] = nmin
    return res


def games(rows, key):
    out = []
    for r in rows:
        if r['_h'] == key:
            out.append({'d': r['d'], 'home': True, 'rv': r['a'], 'gf': int(r['g'][0]), 'ga': int(r['g'][1]), 'c': r['c'][0] + r['c'][1], 't': r['t'][0] + r['t'][1]})
        elif r['_a'] == key:
            out.append({'d': r['d'], 'home': False, 'rv': r['h'], 'gf': int(r['g'][1]), 'ga': int(r['g'][0]), 'c': r['c'][0] + r['c'][1], 't': r['t'][0] + r['t'][1]})
    return out


def trends(gs, nm, n=8):
    """Tendencias destacadas del equipo en sus últimos n partidos: lista de {t: texto, k: fuerza 0-1}."""
    g = gs[-n:]
    N = len(g)
    if N < 5:
        return []
    out = []
    def add(c, txt, hi=0.7):
        if c / N >= hi:
            out.append({'t': f'{txt} en {c} de sus últimos {N}', 'k': round(c / N, 2)})
    add(sum(x['gf'] + x['ga'] > 2 for x in g), 'Más de 2,5 goles')
    add(sum(x['gf'] + x['ga'] < 3 for x in g), 'Menos de 2,5 goles')
    add(sum(x['gf'] > 0 and x['ga'] > 0 for x in g), 'Ambos marcan')
    add(sum(x['ga'] == 0 for x in g), 'Portería a cero')
    add(sum(x['gf'] == 0 for x in g), 'Sin marcar', 0.5)
    add(sum(x['gf'] > 0 for x in g), 'Marca', 0.9)
    add(sum(x['c'] > 9 for x in g), 'Más de 9,5 córners')
    add(sum(x['t'] > 4 for x in g), 'Más de 4,5 tarjetas')
    run = 0
    for x in reversed(g):
        if x['gf'] > x['ga']:
            run += 1
        else:
            break
    if run >= 3:
        out.append({'t': f'Lleva {run} victorias seguidas', 'k': round(min(1, run / 5), 2)})
    run = 0
    for x in reversed(g):
        if x['gf'] >= x['ga']:
            run += 1
        else:
            break
    if run >= 5:
        out.append({'t': f'Invicto en sus últimos {run}', 'k': round(min(1, run / 8), 2)})
    run = 0
    for x in reversed(g):
        if x['gf'] < x['ga']:
            run += 1
        else:
            break
    if run >= 3:
        out.append({'t': f'Lleva {run} derrotas seguidas', 'k': round(min(1, run / 5), 2)})
    out.sort(key=lambda x: -x['k'])
    return [dict(o, tm=nm) for o in out[:5]]


def sstat(gs):
    n = len(gs)
    if not n:
        return None
    f = lambda k: sum(x[k] for x in gs) / n
    return {'n': n, 'gf': round(f('gf'), 2), 'ga': round(f('ga'), 2),
            'o25': round(sum(x['gf'] + x['ga'] > 2 for x in gs) / n, 2), 'bt': round(sum(x['gf'] > 0 and x['ga'] > 0 for x in gs) / n, 2),
            'cs': round(sum(x['ga'] == 0 for x in gs) / n, 2), 'fts': round(sum(x['gf'] == 0 for x in gs) / n, 2),
            'c': round(f('c'), 1), 't': round(f('t'), 1),
            'pts': round(sum(3 if x['gf'] > x['ga'] else 1 if x['gf'] == x['ga'] else 0 for x in gs) / n, 2)}


def lg_stat(rows):
    n = len(rows)
    if not n:
        return None
    return {'n': n, 'g': round(sum(r['g'][0] + r['g'][1] for r in rows) / n, 2),
            'o25': round(sum(r['g'][0] + r['g'][1] > 2 for r in rows) / n, 2),
            'bt': round(sum(r['g'][0] > 0 and r['g'][1] > 0 for r in rows) / n, 2),
            'c': round(sum(r['c'][0] + r['c'][1] for r in rows) / n, 1), 't': round(sum(r['t'][0] + r['t'][1] for r in rows) / n, 1)}


def attach(up, now, get=None, tables=None):
    """Añade m['st'] y m['tb'] (y m['cr'] si no lo puso API-Football). Devuelve el texto de estado."""
    by_lg = {}
    for m in up:
        if m['lg'] in CODES:
            by_lg.setdefault(m['lg'], []).append(m)
    if not by_lg:
        return 'sin partidos de ligas cubiertas'
    n_ok, errs = 0, []
    for lg, ms in by_lg.items():
        rows, cur = download(lg, now, get)
        if not rows:
            errs.append(lg)
            continue
        tab = build_table(rows[-cur:]) if cur >= 20 else []
        if tab and tables is not None:
            tables[lg] = [{k: v for k, v in x.items()} for x in tab]
        tpool = {norm_name(x['n']): x for x in tab}
        for m in ms:
            if tab:
                tb = {}
                for side in ('h', 'a'):
                    k = None
                    for nm in names(m, side):
                        k = best(nm, tpool)
                        if k:
                            break
                    if k:
                        tb[side] = tpool[k]['n']
                if len(tb) == 2:
                    m['tb'] = tb
            f = forecast(m, rows)
            if not f:
                continue
            kk = [None, None]
            for i, side in enumerate(('h', 'a')):
                for nm in names(m, side):
                    kk[i] = best(nm, {r['_h'] for r in rows} | {r['_a'] for r in rows})
                    if kk[i]:
                        break
            if all(kk):
                gh, ga_ = games(rows, kk[0]), games(rows, kk[1])
                m['rc'] = {side: [[x['d'].strftime('%d/%m'), 'L' if x['home'] else 'V', x['rv'], x['gf'], x['ga']] for x in g[-8:]] for side, g in (('h', gh), ('a', ga_))}
                m['tr'] = {'h': trends(gh, m['hn']), 'a': trends(ga_, m['an'])}
                cr_rows = rows[-cur:] if cur else []
                ch, ca = games(cr_rows, kk[0]), games(cr_rows, kk[1])
                m['pf'] = {'h': {'a': sstat(ch), 'v': sstat([g for g in ch if g['home']])},
                           'a': {'a': sstat(ca), 'v': sstat([g for g in ca if not g['home']])}, 'lg': lg_stat(cr_rows)}
            m['st'] = f
            n_ok += 1
            if not m.get('cr'):
                c = f['c']
                m['cr'] = {'lh': round(c['h'], 1), 'la': round(c['a'], 1), 'tot': round(c['tot'], 1), 'n': f['n'],
                           'lines': c['lines'], 'h': [c['fh'][0], c['fh'][1], f['n']], 'a': [c['fa'][0], c['fa'][1], f['n']]}
    s = f'ok · estadísticas en {n_ok} partidos'
    if errs:
        s += ' · sin datos de ' + ', '.join(errs)
    return s
