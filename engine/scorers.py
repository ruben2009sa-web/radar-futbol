"""Goleadores de cada competición (football-data.org, plan gratis) y probabilidad aproximada de marcar.

Se baja como mucho una vez cada 20 h y se guarda en docs/scorers.json. Solo biblioteca estándar.
La probabilidad de que un jugador marque es APROXIMADA: su ritmo de goles por partido ajustado por los
goles que se esperan de su equipo en este partido. No sabe si juega de titular ni si está lesionado.
"""
import json, math, os, time, urllib.request
from datetime import datetime, timezone

from extras import best, norm_name, names

API = 'https://api.football-data.org/v4'
CODES = {'EN': 'PL', 'ES': 'PD', 'DE': 'BL1', 'IT': 'SA', 'FR': 'FL1', 'CL': 'CL', 'EN2': 'ELC', 'NL': 'DED', 'PT': 'PPL'}
EVERY_H = 20
AVG_TEAM_GOALS = 1.4


def fetch(token, leagues, get=None):
    out = {}
    for i, lg in enumerate(leagues):
        if lg not in CODES:
            continue
        if out:
            time.sleep(7)
        try:
            if get:
                data = get(lg)
            else:
                req = urllib.request.Request(f"{API}/competitions/{CODES[lg]}/scorers?limit=40", headers={'X-Auth-Token': token})
                with urllib.request.urlopen(req, timeout=40) as r:
                    data = json.load(r)
            out[lg] = [{'n': s['player']['name'], 't': s['team'].get('shortName') or s['team']['name'], 'tf': s['team']['name'],
                        'g': s.get('goals') or 0, 'a': s.get('assists') or 0, 'p': s.get('penalties') or 0, 'pl': s.get('playedMatches') or 0}
                       for s in data.get('scorers', [])]
        except Exception:
            continue
    return out


def load(path):
    try:
        with open(path, encoding='utf-8') as f:
            return json.load(f)
    except Exception:
        return {}


def run(up, out_dir, now, get=None):
    """Devuelve (texto de estado, diccionario de goleadores por liga). Añade m['sc'] a los partidos."""
    token = os.environ.get('FOOTBALL_DATA_TOKEN', '').strip()
    path = os.path.join(out_dir, 'scorers.json')
    cache = load(path)
    fresh = cache.get('t') and (now - datetime.fromisoformat(cache['t'].replace('Z', '+00:00'))).total_seconds() < EVERY_H * 3600
    data = cache.get('d', {})
    if not fresh and (token or get):
        leagues = sorted({m['lg'] for m in up})
        if not get:
            time.sleep(10)
        new = fetch(token, leagues, get)
        if new:
            data = {**data, **new}
            with open(path, 'w', encoding='utf-8') as f:
                json.dump({'t': now.strftime('%Y-%m-%dT%H:%M:%SZ'), 'd': data}, f, ensure_ascii=False, separators=(',', ':'))
    if not data:
        return 'sin datos', {}
    n = 0
    for m in up:
        L = data.get(m['lg'])
        if not L or not m.get('xg'):
            continue
        res = {}
        for side, lam in (('h', m['xg'][0]), ('a', m['xg'][1])):
            pool = names(m, side)
            mine = []
            for s in L:
                if s['pl'] < 3:
                    continue
                if any(best(x, pool, 0.8) for x in (s['t'], s['tf'])):
                    rate = s['g'] / s['pl']
                    k = 0.5 + 0.5 * lam / AVG_TEAM_GOALS
                    p = 1 - math.exp(-rate * k)
                    mine.append({'n': s['n'], 'g': s['g'], 'pl': s['pl'], 'p': round(p, 3)})
            mine.sort(key=lambda x: -x['p'])
            res[side] = mine[:3]
        if res.get('h') or res.get('a'):
            m['sc'] = res
            n += 1
    return f'ok · goleadores en {n} partidos', data
