"""Modelo de goles por equipo, elegido con pruebas sobre 8.371 partidos de 8 ligas (2023-2026).

- Usa la temporada en curso y las dos anteriores (los partidos viejos pesan menos).
- Cada resultado mezcla goles y tiros a puerta: los tiros dicen más del nivel que un marcador suelto.
- Cuando hay cuotas, manda el mercado: en las pruebas, mezclarlo con el modelo no lo mejoró con ningún peso.
Solo biblioteca estándar.
"""
import math
from collections import defaultdict

HL = 300.0      # días en los que un partido pierde la mitad de su peso
PRIOR = 3.0     # goles "ficticios" que acercan a cada equipo a la media
BETA = 0.5      # parte de cada resultado que viene de los tiros a puerta
NEWP = 0.12     # los recién ascendidos empiezan un 12 % por debajo
WINDOW = 800    # días de historia
RHO = -0.05
MIN_CUR = 50    # partidos de la temporada antes de empezar a predecir
T0, B0 = 1.2, 0.15   # calibración de partida (la que salió de las pruebas)
K0, Z0 = 0.9, 0.05
N = 10


def fit(rows, day, warm=None, iters=25):
    """rows: dicts con d (ordinal), s (temporada), h, a, g, sot. Solo usa partidos anteriores a day."""
    tr = [r for r in rows if day - WINDOW <= r['d'] < day]
    if not tr:
        return None
    cur = max(r['s'] for r in tr)
    W = [0.5 ** ((day - r['d']) / HL) for r in tr]
    gs = [0.0, 0.0]; ss = [0.0, 0.0]
    for r, w in zip(tr, W):
        if r.get('sot'):
            for i in (0, 1):
                gs[i] += w * r['g'][i]; ss[i] += w * r['sot'][i]
    conv = [gs[i] / ss[i] if ss[i] else 0 for i in (0, 1)]
    X = []
    for r, w in zip(tr, W):
        y = list(r['g'])
        if r.get('sot') and all(conv):
            y = [(1 - BETA) * r['g'][i] + BETA * conv[i] * r['sot'][i] for i in (0, 1)]
        X.append((r['h'], r['a'], w * y[0], w * y[1], w))
    act = {t for r in tr if r['s'] == cur for t in (r['h'], r['a'])}
    old = {t for r in tr if r['s'] < cur for t in (r['h'], r['a'])}
    teams = act | old
    pa = {t: 1 - NEWP if old and t not in old else 1.0 for t in teams}
    pd = {t: 1 + NEWP if old and t not in old else 1.0 for t in teams}
    att = {t: (warm or {}).get('att', {}).get(t, pa[t]) for t in teams}
    dfn = {t: (warm or {}).get('df', {}).get(t, pd[t]) for t in teams}
    sh = sum(x[2] for x in X); sa = sum(x[3] for x in X)
    n1 = {t: PRIOR * pa[t] for t in teams}; n2 = {t: PRIOR * pd[t] for t in teams}
    for h, a, yh, ya, w in X:
        n1[h] += yh; n1[a] += ya; n2[h] += ya; n2[a] += yh
    for _ in range(iters):
        mh = sh / sum(w * att[h] * dfn[a] for h, a, _1, _2, w in X)
        ma = sa / sum(w * att[a] * dfn[h] for h, a, _1, _2, w in X)
        d1 = dict.fromkeys(teams, PRIOR)
        for h, a, _1, _2, w in X:
            d1[h] += w * mh * dfn[a]; d1[a] += w * ma * dfn[h]
        att = {t: n1[t] / d1[t] for t in teams}
        m = sum(att[t] for t in act) / len(act)
        att = {t: v / m for t, v in att.items()}
        d2 = dict.fromkeys(teams, PRIOR)
        for h, a, _1, _2, w in X:
            d2[h] += w * ma * att[a]; d2[a] += w * mh * att[h]
        dfn = {t: n2[t] / d2[t] for t in teams}
        m = sum(dfn[t] for t in act) / len(act)
        dfn = {t: v / m for t, v in dfn.items()}
    c = [0, 0, 0]
    for r in tr:
        c[0 if r['g'][0] > r['g'][1] else 1 if r['g'][0] == r['g'][1] else 2] += 1
    return {'att': att, 'df': dfn, 'mh': mh, 'ma': ma, 'base': [x / len(tr) for x in c],
            'n': sum(1 for r in tr if r['s'] == cur)}


def _pois(l):
    p = [math.exp(-l)]
    for k in range(1, N + 1):
        p.append(p[-1] * l / k)
    return p


def raw(model, h, a):
    """Probabilidades sin calibrar: ([1, X, 2], más de 2,5)."""
    if h not in model['att'] or a not in model['att']:
        return None
    lh, la = model['mh'] * model['att'][h] * model['df'][a], model['ma'] * model['att'][a] * model['df'][h]
    ph, pa = _pois(lh), _pois(la)
    r = [0.0, 0.0, 0.0]; o = 0.0; tot = 0.0
    for i in range(N + 1):
        for j in range(N + 1):
            v = ph[i] * pa[j]
            if i < 2 and j < 2:
                v *= (1 - lh * la * RHO, 1 + lh * RHO, 1 + la * RHO, 1 - RHO)[2 * i + j]
            r[0 if i > j else 1 if i == j else 2] += v
            tot += v
            if i + j > 2:
                o += v
    return [x / tot for x in r], o / tot


def cal(p, T, b):
    q = [max(1e-9, x) ** T for x in p]
    q[1] *= math.exp(b)
    s = sum(q)
    return [x / s for x in q]


def cal2(p, k, z):
    p = min(1 - 1e-6, max(1e-6, p))
    return 1 / (1 + math.exp(-(k * math.log(p / (1 - p)) + z)))


def learn(E):
    """Calibración que mejor habría ido en los partidos E. Con pocos partidos, la de las pruebas."""
    if len(E) < 400:
        return T0, B0, K0, Z0
    def l1(T, b): return -sum(math.log(cal(e['raw'], T, b)[e['o']]) for e in E)
    def l2(k, z): return -sum(math.log(cal2(e['o25'], k, z) if e['y'] else 1 - cal2(e['o25'], k, z)) for e in E)
    T, b = min(((T / 20, b / 20) for T in range(14, 31) for b in range(-3, 7)), key=lambda x: l1(*x))
    k, z = min(((k / 10, z / 20) for k in range(3, 14) for z in range(-4, 5)), key=lambda x: l2(*x))
    return T, b, k, z


def fair(o):
    """Probabilidades de unas cuotas quitando el margen de la casa."""
    q = [1 / x for x in o]
    s = sum(q)
    return [x / s for x in q]


def backtest(rows, first):
    """Predice cada día desde la temporada `first` usando solo lo anterior."""
    out, warm = [], None
    per = defaultdict(int)
    days = defaultdict(list)
    for r in rows:
        days[r['d']].append(r)
    for d in sorted(days):
        s = days[d][0]['s']
        if s >= first and per[s] >= MIN_CUR:
            warm = fit(rows, d, warm, 6 if warm else 25)
            for r in days[d]:
                p = raw(warm, r['h'], r['a'])
                if p:
                    g = r['g']
                    out.append({'s': s, 'd': d, 'raw': p[0], 'o25': p[1], 'base': warm['base'], 'res': [int(g[0]), int(g[1])],
                                'o': 0 if g[0] > g[1] else 1 if g[0] == g[1] else 2, 'y': g[0] + g[1] > 2, 'od': r.get('od')})
        per[s] += len(days[d])
    return out


def versus(E, c):
    """El modelo contra las cuotas de una casa, en partidos con ambas cosas. c = calibración ya aprendida antes."""
    E = [e for e in E if e.get('od')]
    if len(E) < 50:
        return None
    br = lambda p, o: sum((p[i] - (i == o)) ** 2 for i in range(3))
    n = w = 0; pf = mb = kb = 0.0; mf = kf = 0
    for e in E:
        p, q = cal(e['raw'], c[0], c[1]), fair(e['od'])
        mb += br(p, e['o']); kb += br(q, e['o'])
        mf += p.index(max(p)) == e['o']; kf += q.index(max(q)) == e['o']
        for i in range(3):
            if p[i] * e['od'][i] >= 1.05:
                n += 1; hit = i == e['o']; w += hit; pf += e['od'][i] - 1 if hit else -1
    k = len(E)
    return {'n': k, 'model': round(mb / k, 4), 'market': round(kb / k, 4), 'fmodel': round(mf / k, 4), 'fmarket': round(kf / k, 4),
            'bets': n, 'won': w, 'roi': round(pf / n, 4) if n else None}


def matrix(lh, la, p):
    """Matriz de marcadores ajustada para que sume exactamente las probabilidades p (igual que la app)."""
    ph, pa = _pois(lh), _pois(la)
    s = [0.0, 0.0, 0.0]
    for i in range(N + 1):
        for j in range(N + 1):
            s[0 if i > j else 1 if i == j else 2] += ph[i] * pa[j]
    f = [p[k] / s[k] for k in range(3)]
    return [[ph[i] * pa[j] * f[0 if i > j else 1 if i == j else 2] for j in range(N + 1)] for i in range(N + 1)]


def goals(p, o25=None):
    """Goles esperados que encajan con p (y con más de 2,5). Devuelve (xg, g, marcador): todo sale de lo mismo."""
    F = {}
    def po(l):
        if l not in F:
            F[l] = _pois(l / 100)
        return F[l]
    def err(x, y):
        a, b = po(x), po(y)
        h = d = u = 0.0
        for i in range(N + 1):
            for j in range(N + 1):
                v = a[i] * b[j]
                if i > j: h += v
                elif i == j: d += v
                if i + j < 3: u += v
        # con las probabilidades 1X2 fijadas, lo que decide es la diferencia entre equipos y el total
        e = (h - p[0]) ** 2 + (1 - h - d - p[2]) ** 2 + 0.25 * (d - p[1]) ** 2
        return e + (1.5 * (1 - u - o25) ** 2 if o25 is not None else 0)
    x, y, st = 135, 115, 40
    best = err(x, y)
    while st >= 1:
        mv = min(((err(x + dx, y + dy), x + dx, y + dy) for dx in (-st, 0, st) for dy in (-st, 0, st) if x + dx >= 5 and y + dy >= 5 and x + dx <= 600 and y + dy <= 600))
        if mv[0] < best - 1e-12:
            best, x, y = mv
        else:
            st //= 2
    M = matrix(x / 100, y / 100, p)
    s = lambda f: sum(M[i][j] for i in range(N + 1) for j in range(N + 1) if f(i, j))
    g = {'o15': s(lambda i, j: i + j > 1), 'o25': s(lambda i, j: i + j > 2), 'o35': s(lambda i, j: i + j > 3), 'bt': s(lambda i, j: i and j)}
    ml = max(((M[i][j], i, j) for i in range(N + 1) for j in range(N + 1)))
    return [x / 100, y / 100], {k: round(v, 4) for k, v in g.items()}, [ml[1], ml[2]]
