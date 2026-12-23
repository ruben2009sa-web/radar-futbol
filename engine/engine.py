#!/usr/bin/env python3
"""Motor del Radar de fútbol. Solo usa la biblioteca estándar de Python.

Cada ejecución:
 1. baja de football-data.org los partidos de la temporada (5 ligas),
 2. ajusta un modelo de goles de Poisson por liga con los resultados reales,
 3. hace un backtest (predice cada jornada usando solo lo anterior) para medir si acierta,
 4. aprende un pequeño ajuste de calibración (T y b) con esos resultados,
 5. entrena un modelo propio (regresión logística sobre Elo, forma, diferencia de goles y descanso,
    apoyado en el Poisson) y SOLO lo usa si gana al Poisson en partidos que no vio al entrenar,
 6. congela las predicciones de los próximos partidos y apunta los resultados de los terminados.
"""
import json, math, os, sys, time, urllib.request, urllib.error
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import extras
import cups
import fdco
import modelo
from collections import defaultdict
from datetime import datetime, timedelta, timezone

API = 'https://api.football-data.org/v4'
COMPS = {'PL': 'EN', 'PD': 'ES', 'BL1': 'DE', 'SA': 'IT', 'FL1': 'FR', 'CL': 'CL', 'ELC': 'EN2', 'DED': 'NL', 'PPL': 'PT'}
HALF_LIFE = 150.0      # días: un partido pierde la mitad de peso cada 150 días
PRIOR = 1.5            # peso del "prior" que acerca a cada equipo a la media
RHO = -0.05            # corrección de Dixon-Coles para marcadores bajos
MAXG = 10
MIN_FIT = 50           # partidos previos mínimos para predecir en el backtest
MIN_CAL = 60           # partidos mínimos para aprender la calibración
MIN_ML = 150           # partidos mínimos para entrenar y evaluar el modelo propio
ML_GAIN = 0.0005       # mejora mínima de Brier en test para adoptarlo
FREEZE_H = 36          # se congela la predicción cuando faltan menos horas
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'docs')


def pdt(s):
    return datetime.fromisoformat(s.replace('Z', '+00:00'))


def fetch_all(token):
    out = {}
    for i, (code, lg) in enumerate(COMPS.items()):
        if i:
            time.sleep(7)  # el plan gratis permite 10 llamadas por minuto
        for attempt in range(3):
            req = urllib.request.Request(f'{API}/competitions/{code}/matches', headers={'X-Auth-Token': token})
            try:
                with urllib.request.urlopen(req, timeout=40) as r:
                    out[lg] = json.load(r)['matches']
                break
            except urllib.error.HTTPError as e:
                if e.code == 429 and attempt < 2:
                    time.sleep(65)
                    continue
                print(f'{code}: error HTTP {e.code}', file=sys.stderr)
                out[lg] = None
                break
            except Exception as e:  # red caída, JSON roto...
                print(f'{code}: {e}', file=sys.stderr)
                out[lg] = None
                break
    return out


CRESTS = {}   # escudos por nombre normalizado (football-data.org)


def norm(lg, m):
    ft = (m.get('score') or {}).get('fullTime') or {}
    h, a = m['homeTeam'], m['awayTeam']
    for t in (h, a):
        if t.get('crest'):
            for k in (t.get('name'), t.get('shortName')):
                if k:
                    CRESTS[extras.norm_name(k)] = t['crest']
    fin = m.get('status') == 'FINISHED' and ft.get('home') is not None and ft.get('away') is not None
    return {
        'id': f"{lg}{m['id']}", 'lg': lg, 't': pdt(m['utcDate']), 'status': m.get('status'),
        'hid': h.get('id'), 'aid': a.get('id'),
        'hn': h.get('shortName') or h.get('name') or '?', 'an': a.get('shortName') or a.get('name') or '?',
        'hf': h.get('name') or '', 'af': a.get('name') or '', 'hc': h.get('crest'), 'ac': a.get('crest'),
        'hg': ft.get('home') if fin else None, 'ag': ft.get('away') if fin else None, 'fin': fin,
    }


def fit(ms, now):
    """Ajusta ataque/defensa por equipo y la media de goles de local y visitante."""
    ws = [(m, 0.5 ** (max(0.0, (now - m['t']).total_seconds() / 86400.0) / HALF_LIFE)) for m in ms]
    teams = {m['hid'] for m in ms} | {m['aid'] for m in ms}
    att = {t: 1.0 for t in teams}
    dfn = {t: 1.0 for t in teams}
    sw = sum(w for _, w in ws)
    mu_h = max(0.3, sum(w * m['hg'] for m, w in ws) / sw)
    mu_a = max(0.3, sum(w * m['ag'] for m, w in ws) / sw)
    for _ in range(40):
        mu_h = max(0.3, sum(w * m['hg'] for m, w in ws) / sum(w * att[m['hid']] * dfn[m['aid']] for m, w in ws))
        mu_a = max(0.3, sum(w * m['ag'] for m, w in ws) / sum(w * att[m['aid']] * dfn[m['hid']] for m, w in ws))
        na = defaultdict(lambda: PRIOR); da = defaultdict(lambda: PRIOR)
        nd = defaultdict(lambda: PRIOR); dd = defaultdict(lambda: PRIOR)
        for m, w in ws:
            h, a = m['hid'], m['aid']
            na[h] += w * m['hg']; da[h] += w * mu_h * dfn[a]
            na[a] += w * m['ag']; da[a] += w * mu_a * dfn[h]
            nd[h] += w * m['ag']; dd[h] += w * mu_a * att[a]
            nd[a] += w * m['hg']; dd[a] += w * mu_h * att[h]
        att = {t: na[t] / da[t] for t in teams}
        dfn = {t: nd[t] / dd[t] for t in teams}
        ma = sum(att.values()) / len(att); md = sum(dfn.values()) / len(dfn)
        att = {t: v / ma for t, v in att.items()}
        dfn = {t: v / md for t, v in dfn.items()}
    n = len(ms)
    c = [0, 0, 0]
    for m in ms:
        c[0 if m['hg'] > m['ag'] else 2 if m['hg'] < m['ag'] else 1] += 1
    base = [x / n for x in c]
    return {'att': att, 'df': dfn, 'mu_h': mu_h, 'mu_a': mu_a, 'base': base, 'n': n}


def pois(l, k):
    return math.exp(-l) * l ** k / math.factorial(k)


def predict(model, hid, aid):
    if hid not in model['att'] or aid not in model['att']:
        return None
    lh = model['mu_h'] * model['att'][hid] * model['df'][aid]
    la = model['mu_a'] * model['att'][aid] * model['df'][hid]
    ph = [pois(lh, k) for k in range(MAXG + 1)]
    pa = [pois(la, k) for k in range(MAXG + 1)]
    P = [[ph[i] * pa[j] for j in range(MAXG + 1)] for i in range(MAXG + 1)]
    P[0][0] *= 1 - lh * la * RHO
    P[0][1] *= 1 + lh * RHO
    P[1][0] *= 1 + la * RHO
    P[1][1] *= 1 - RHO
    s = sum(map(sum, P))
    H = D = A = o15 = o25 = o35 = bt = 0.0
    best = (0.0, 0, 0)
    for i in range(MAXG + 1):
        for j in range(MAXG + 1):
            p = P[i][j] / s
            if i > j: H += p
            elif i == j: D += p
            else: A += p
            if i + j > 1.5: o15 += p
            if i + j > 2.5: o25 += p
            if i + j > 3.5: o35 += p
            if i > 0 and j > 0: bt += p
            if p > best[0]: best = (p, i, j)
    return {'raw': [H, D, A], 'g': {'o15': o15, 'o25': o25, 'o35': o35, 'bt': bt}, 'xg': [lh, la], 'ml': [best[1], best[2]]}


def calibrate(p, T, b):
    h, d, a = (max(1e-6, x) ** T for x in p)
    d *= math.exp(b)
    s = h + d + a
    return [h / s, d / s, a / s]


def outcome(hg, ag):
    return 0 if hg > ag else 2 if hg < ag else 1


def brier(p, o):
    return sum((p[i] - (1 if i == o else 0)) ** 2 for i in range(3))


def backtest(ms, feats=None):
    """Predice cada día usando solo los partidos anteriores. Devuelve entradas con el resultado real."""
    fin = sorted([m for m in ms if m['fin']], key=lambda m: m['t'])
    days = sorted({m['t'].date() for m in fin})
    out = []
    for d in days:
        start = datetime(d.year, d.month, d.day, tzinfo=timezone.utc)
        prev = [m for m in fin if m['t'] < start]
        if len(prev) < MIN_FIT:
            continue
        model = fit(prev, start)
        for m in fin:
            if m['t'].date() != d:
                continue
            pr = predict(model, m['hid'], m['aid'])
            if not pr:
                continue
            out.append({'id': m['id'], 't': m['t'].strftime('%Y-%m-%dT%H:%M:%SZ'), 'raw': pr['raw'], 'g': pr['g'],
                        'base': model['base'], 'res': [m['hg'], m['ag']], 'x': (feats or {}).get(m['id'])})
    return out


def learn_calibration(entries):
    """Busca T (nitidez) y b (empates) que minimizan el error de Brier en los partidos ya jugados."""
    if len(entries) < MIN_CAL:
        return 1.0, 0.0
    best = (1e9, 1.0, 0.0)
    for ti in range(14):
        T = 0.7 + 0.05 * ti
        for bi in range(9):
            b = -0.2 + 0.05 * bi
            s = sum(brier(calibrate(e['raw'], T, b), outcome(*e['res'])) for e in entries) / len(entries)
            if s < best[0] - 1e-9:
                best = (s, T, b)
    return round(best[1], 2), round(best[2], 2)


def build_features(ms):
    """Variables de cada partido con lo que se sabía ANTES de jugarse (Elo, forma, goles, descanso)."""
    elo = defaultdict(lambda: 1500.0)
    pts = defaultdict(list); gds = defaultdict(list); last = {}
    out = {}
    for m in sorted(ms, key=lambda x: x['t']):
        h, a = m['hid'], m['aid']
        def form(t):
            v = pts[t][-5:]
            return sum(v) / len(v) if v else 1.3
        def gd(t):
            v = gds[t][-5:]
            return sum(v) / len(v) if v else 0.0
        def rest(t):
            return min(10.0, (m['t'] - last[t]).total_seconds() / 86400.0) if t in last else 7.0
        out[m['id']] = [(elo[h] + 60 - elo[a]) / 400.0, (form(h) - form(a)) / 3.0,
                        (gd(h) - gd(a)) / 2.0, (rest(h) - rest(a)) / 7.0]
        if m['fin']:
            e = 1 / (1 + 10 ** (-(elo[h] + 60 - elo[a]) / 400.0))
            s_ = 1.0 if m['hg'] > m['ag'] else 0.5 if m['hg'] == m['ag'] else 0.0
            elo[h] += 20 * (s_ - e); elo[a] -= 20 * (s_ - e)
            ph, pa = (3, 0) if s_ == 1 else (1, 1) if s_ == .5 else (0, 3)
            pts[h].append(ph); pts[a].append(pa)
            gds[h].append(m['hg'] - m['ag']); gds[a].append(m['ag'] - m['hg'])
            last[h] = last[a] = m['t']
    return out, dict(elo)


def buckets(pairs):
    spec = [('menos de 60 %', 0, .6), ('60-70 %', .6, .7), ('70-80 %', .7, .8), ('80 % o más', .8, 1.01)]
    out = []
    for l, a, b in spec:
        sel = [(p, h) for p, h in pairs if a <= p < b]
        if sel:
            out.append({'l': l, 'n': len(sel), 'p': sum(p for p, _ in sel) / len(sel), 'h': sum(h for _, h in sel) / len(sel)})
    return out


def stats(entries, key='raw'):
    """entries: con 'res' y probabilidades en entry[key]."""
    L = [e for e in entries if e.get('res')]
    n = len(L)
    if not n:
        return {'n': 0}
    fav = dc = 0
    dcp = br = bb = 0.0
    pairs = []
    o25 = []
    for e in L:
        p = e[key]
        o = outcome(*e['res'])
        fi = 0 if (p[0] >= p[2] and p[0] >= p[1]) else 2 if (p[2] > p[0] and p[2] >= p[1]) else 1
        fav += fi == o
        home = p[0] >= p[2]
        pp = p[0] + p[1] if home else p[2] + p[1]
        hit = (o != 2) if home else (o != 0)
        dc += hit; dcp += pp
        pairs.append((pp, 1 if hit else 0))
        br += brier(p, o)
        bb += brier(e['base'], o) if e.get('base') else brier([1/3]*3, o)
        if e.get('g'):
            o25.append((e['g']['o25'], 1 if sum(e['res']) > 2.5 else 0))
    r = {'n': n, 'fav': fav / n, 'dc': dc / n, 'dcp': dcp / n, 'brier': br / n, 'base': bb / n, 'bk': buckets(pairs)}
    if o25:
        r['o25'] = {'p': sum(p for p, _ in o25) / len(o25), 'h': sum(h for _, h in o25) / len(o25)}
    r['wk'] = weekly([dict(e, raw=e[key]) for e in L])
    return r


def build_info(fin):
    """Resultados recientes, tabla y duelos directos de la propia competición."""
    rec = defaultdict(list)
    tab = defaultdict(lambda: {'pl': 0, 'pts': 0, 'gf': 0, 'ga': 0})
    for m in sorted(fin, key=lambda x: x['t']):
        for tid, gf, ga in ((m['hid'], m['hg'], m['ag']), (m['aid'], m['ag'], m['hg'])):
            L = 'W' if gf > ga else 'D' if gf == ga else 'L'
            rec[tid].append((m['t'], gf, ga, L))
            t = tab[tid]
            t['pl'] += 1; t['pts'] += 3 if L == 'W' else 1 if L == 'D' else 0; t['gf'] += gf; t['ga'] += ga
    order = sorted(tab, key=lambda i: (-tab[i]['pts'], -(tab[i]['gf'] - tab[i]['ga']), -tab[i]['gf']))
    return rec, tab, {i: k + 1 for k, i in enumerate(order)}


def team_d(tid, info, elo, at, with_pos):
    rec, tab, pos = info
    r = rec.get(tid, [])
    d = {'f': ''.join(x[3] for x in r[-5:])}
    if r:
        d['gf'] = round(sum(x[1] for x in r[-5:]) / len(r[-5:]), 1)
        d['ga'] = round(sum(x[2] for x in r[-5:]) / len(r[-5:]), 1)
        d['rd'] = round((at - r[-1][0]).total_seconds() / 86400.0, 1)
    if tid in elo:
        d['elo'] = round(elo[tid])
    if with_pos and tid in tab:
        d['pos'], d['pts'], d['pl'] = pos[tid], tab[tid]['pts'], tab[tid]['pl']
    return d


def h2h(fin, hid, aid):
    out = [{'t': m['t'].strftime('%Y-%m-%d'), 'h': m['hn'], 'a': m['an'], 's': [m['hg'], m['ag']]}
           for m in sorted(fin, key=lambda x: x['t'], reverse=True) if {m['hid'], m['aid']} == {hid, aid}]
    return out[:5]


def weekly(L):
    """Acierto acumulado por semana: sirve para ver si mejora con el tiempo."""
    L = sorted([e for e in L if e.get('t')], key=lambda e: e['t'])
    out, n, fav, dc = [], 0, 0, 0
    cur = None
    for e in L:
        p, o = e['raw'], outcome(*e['res'])
        fi = 0 if (p[0] >= p[2] and p[0] >= p[1]) else 2 if (p[2] > p[0] and p[2] >= p[1]) else 1
        home = p[0] >= p[2]
        n += 1; fav += fi == o; dc += (o != 2) if home else (o != 0)
        d = datetime.fromisoformat(e['t'].replace('Z', '+00:00')).date()
        wk = d - timedelta(days=d.weekday())
        row = {'l': wk.strftime('%d/%m'), 'n': n, 'fav': round(fav / n, 3), 'dc': round(dc / n, 3)}
        if cur == wk:
            out[-1] = row
        else:
            out.append(row)
        cur = wk
    return out[-20:]


def load(path, default):
    try:
        with open(path, encoding='utf-8') as f:
            return json.load(f)
    except Exception:
        return default


def model_for(lg, ms, now):
    """Modelo de la liga con tres temporadas. Devuelve (modelo, clave de cada equipo, filas) o None."""
    if lg not in fdco.CODES:
        return None
    rows, cur = fdco.download(lg, now)
    if not rows or cur < 20:
        return None
    R = [{'d': r['d'].toordinal(), 's': r['yr'], 'h': extras.norm_name(r['h']), 'a': extras.norm_name(r['a']),
          'g': r['g'], 'sot': r['sot'], 'od': r['od']} for r in rows]
    pool = {t for r in R if r['s'] == 2 for t in (r['h'], r['a'])}
    keys = {}
    for m in ms:
        for i, a, b in ((m['hid'], m['hn'], m['hf']), (m['aid'], m['an'], m['af'])):
            if i not in keys:
                keys[i] = extras.best(a, pool) or extras.best(b, pool)
    if len({k for k in keys.values() if k}) < sum(1 for k in keys.values() if k):
        print(lg, 'dos equipos emparejados con el mismo nombre', keys, file=sys.stderr)
        return None
    # resultados que football-data.org ya tiene y los CSV todavía no
    have = {(r['h'], r['a']) for r in R if r['s'] == 2}
    extra = 0
    for m in ms:
        h, a = keys.get(m['hid']), keys.get(m['aid'])
        if m['fin'] and h and a and (h, a) not in have:
            R.append({'d': m['t'].toordinal(), 's': 2, 'h': h, 'a': a, 'g': (m['hg'], m['ag']), 'sot': None, 'od': None})
            extra += 1
    R.sort(key=lambda r: r['d'])
    lost = [m['hn'] for m in ms if not keys.get(m['hid'])]
    print(f'{lg}: {len(R)} partidos, {extra} recientes añadidos, sin emparejar: {sorted(set(lost))}')
    nm = {i: n for m in ms for i, n in ((m['hid'], m['hn']), (m['aid'], m['an']))}
    print('   emparejados:', ', '.join(f'{nm[i]}={k}' for i, k in keys.items() if k and k != extras.norm_name(nm[i])))
    return modelo.fit(R, now.toordinal() + 1), keys, R


def main(raw_by_lg, now=None, out_dir=OUT):
    now = now or datetime.now(timezone.utc)
    hist_path = os.path.join(out_dir, 'history.json')
    hist = load(hist_path, [])
    by_id = {h['id']: h for h in hist}
    matches_out, ok_leagues, notes = [], [], {}
    models, new, E, old_bt = {}, {}, [], []
    for lg, raw in raw_by_lg.items():
        if not raw:
            notes[lg] = 'No se pudieron bajar los datos de esta liga hoy.'
            continue
        ms = [norm(lg, m) for m in raw if m.get('homeTeam', {}).get('id') and m.get('awayTeam', {}).get('id')]
        fin = [m for m in ms if m['fin']]
        if len(fin) < MIN_FIT:
            notes[lg] = 'Aún hay pocos partidos jugados para ajustar el modelo.'
            continue
        ok_leagues.append(lg)
        feats, elo = build_features(ms)
        models[lg] = (fit(fin, now), ms, feats, elo, build_info(fin), fin)
        try:
            new[lg] = model_for(lg, ms, now)
        except Exception as e:
            print(lg, 'modelo nuevo:', repr(e), file=sys.stderr)
            new[lg] = None
        if new[lg]:
            E += modelo.backtest(new[lg][2], 1)
        else:
            old_bt += backtest(ms)
    # la calibración que se usa sale de todo; la que se examina, solo de la temporada anterior
    c = modelo.learn(E)
    c0 = modelo.learn([e for e in E if e['s'] == 1])
    EV = [e for e in E if e['s'] == 2]
    epoch = datetime(1, 1, 1, tzinfo=timezone.utc)
    bt_all = [{'raw': modelo.cal(e['raw'], c0[0], c0[1]), 'g': {'o25': modelo.cal2(e['o25'], c0[2], c0[3])}, 'base': e['base'], 'res': e['res'],
               't': (epoch + timedelta(days=e['d'] - 1)).strftime('%Y-%m-%dT%H:%M:%SZ')} for e in EV]
    if not bt_all:
        bt_all = old_bt  # sin los CSV solo queda el modelo sencillo
    T, b = learn_calibration(old_bt)
    if len(old_bt) < 400:
        T, b = min(T, 0.8), max(b, 0.0)  # con una sola temporada el modelo antiguo peca de optimista

    def own(lg, hid, aid):
        """Lo que dice el modelo propio, ya calibrado: ([1, X, 2], más de 2,5) o None."""
        x = new.get(lg)
        if x:
            r = modelo.raw(x[0], x[1].get(hid), x[1].get(aid))
            if r:
                return modelo.cal(r[0], c[0], c[1]), modelo.cal2(r[1], c[2], c[3])
        pr = predict(models[lg][0], hid, aid)
        return (calibrate(pr['raw'], T, b), modelo.cal2(pr['g']['o25'], 0.4, 0.1)) if pr else None

    horizon = now + timedelta(days=8)
    for lg, (model, ms, feats, elo, info, fin_l) in models.items():
        for m in sorted(ms, key=lambda x: x['t']):
            if m['fin']:
                h = by_id.get(m['id'])
                if h is not None and not h.get('res'):
                    h['res'] = [m['hg'], m['ag']]
                if now - m['t'] <= timedelta(days=2):
                    matches_out.append({'id': m['id'], 'lg': lg, 'hn': m['hn'], 'an': m['an'], 't': m['t'].strftime('%Y-%m-%dT%H:%M:%SZ'), 's': 'final', 'sc': [m['hg'], m['ag']], 'hc': m.get('hc'), 'ac': m.get('ac')})
                continue
            if m['t'] > horizon or m['t'] < now - timedelta(hours=4):
                continue
            pm = own(lg, m['hid'], m['aid'])
            if not pm:
                continue
            xg, g, ml = modelo.goals(*pm)
            matches_out.append({'id': m['id'], 'lg': lg, 'hn': m['hn'], 'an': m['an'], 't': m['t'].strftime('%Y-%m-%dT%H:%M:%SZ'),
                                's': 'live' if m['status'] in ('IN_PLAY', 'PAUSED') else 'scheduled', 'p': [round(v, 4) for v in pm[0]], 'by': 'modelo',
                                'hc': m.get('hc'), 'ac': m.get('ac'), 'g': g, 'xg': [round(x, 2) for x in xg], 'ml': ml, '_o': pm[1],
                                'd': {'h': team_d(m['hid'], info, elo, m['t'], lg != 'CL'), 'a': team_d(m['aid'], info, elo, m['t'], lg != 'CL'),
                                      'h2h': h2h(fin_l, m['hid'], m['aid'])},
                                '_hf': m['hf'], '_af': m['af']})
    try:
        src = extras.enrich(matches_out, out_dir, now)
    except Exception as e:  # un fallo en los extras nunca debe tumbar la actualización
        src = {'af': 'error: ' + str(e)[:80], 'odds': 'error: ' + str(e)[:80]}
    okey_ = os.environ.get('ODDS_API_KEY', '').strip()
    if okey_:
        try:
            src['cups'] = cups.run(okey_, matches_out, models, now, out_dir, extras, own, team_d, CRESTS)
        except Exception as e:
            src['cups'] = 'error: ' + str(e)[:100]
    else:
        src['cups'] = 'no configurada'
    for lg_, rows_ in extras.TABLES.items():
        for r_ in rows_:
            k_ = extras.best(r_['n'], CRESTS.keys())
            if k_:
                r_['cr'] = CRESTS[k_]
    base = (E and [sum(e['base'][i] for e in EV or E) / len(EV or E) for i in range(3)]) or [0.44, 0.26, 0.30]
    for m in matches_out:
        for k in ('_hf', '_af', '_o', '_pm'):
            m.pop(k, None)
        t = pdt(m['t'])
        # se guarda la última predicción antes del pitido inicial; después ya no se toca
        if m['s'] == 'scheduled' and not m.get('cup') and now < t and t - now <= timedelta(hours=FREEZE_H):
            e = by_id.get(m['id'])
            if e is None:
                e = {'id': m['id']}
                hist.append(e); by_id[m['id']] = e
            e.update({'lg': m['lg'], 'h': m['hn'], 'a': m['an'], 't': m['t'], 'p': m['p'], 'src': m['by'], 'g': m['g'], 'base': [round(x, 4) for x in base]})
            e.pop('raw', None)
            if m.get('pm'):
                e['pm'] = m['pm']
            if m.get('od'):
                e['od'] = {k: v for k, v in m['od'].items() if k != 't'}
    hist = hist[-3000:]
    live = [h for h in hist if h.get('res') and h.get('p')]
    data = {
        'generated': now.strftime('%Y-%m-%dT%H:%M:%SZ'),
        'leagues': ok_leagues, 'notes': notes, 'model': {'v': 2, 'T': c[0], 'b': c[1], 'n_cal': len(E), 'vs': modelo.versus(EV, c0)}, 'src': src, 'tables': extras.TABLES, 'scorers': {k: v[:15] for k, v in extras.SCORERS.items()},
        'stats': {'backtest': stats(bt_all, 'raw'), 'live': stats([dict(h, raw=h['p']) for h in live], 'raw')},
        'matches': sorted(matches_out, key=lambda x: x['t']),
    }
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, 'data.json'), 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, separators=(',', ':'))
    with open(hist_path, 'w', encoding='utf-8') as f:
        json.dump(hist, f, ensure_ascii=False, separators=(',', ':'))
    return data


if __name__ == '__main__':
    token = os.environ.get('FOOTBALL_DATA_TOKEN', '').strip()
    if not token:
        sys.exit('Falta el secreto FOOTBALL_DATA_TOKEN (ver README).')
    raw = fetch_all(token)
    if not any(raw.values()):
        sys.exit('No se pudo bajar ninguna liga: no cambio nada.')
    d = main(raw)
    print(f"OK: {len(d['matches'])} partidos, ligas {d['leagues']}, calibración T={d['model']['T']} b={d['model']['b']}, contra el mercado: {d['model']['vs']}")
    print('fuentes', d['src'])
    print('prueba', {k: v for k, v in d['stats']['backtest'].items() if k not in ('wk', 'bk')})
    for m in d['matches']:
        if m['s'] != 'final':
            print(m['lg'], m['hn'], '-', m['an'], m['by'], m['p'], m.get('pm'), m['g'], m['xg'], m['ml'])
