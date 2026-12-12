#!/usr/bin/env python3
"""Fusiona escaneo-lse-nuevos/ en escaneo/ (solo LSE). Ejecutar desde la raíz del repo. NO tocar escaneo-lsc/."""
import json, os, hashlib
SRC, DST = 'escaneo-lse-nuevos', 'escaneo'
idx = json.load(open(f'{DST}/indice.json'))
for f in sorted(os.listdir(SRC)):
    if not f.endswith('.json'): continue
    nuevo = json.load(open(f'{SRC}/{f}'))['palabras']
    p = f'{DST}/{f}'
    cur = json.load(open(p)) if os.path.exists(p) else {'palabras': []}
    by = {w['palabra']: w for w in cur['palabras']}
    for w in nuevo:
        w.pop('idioma', None)
        if w['palabra'] in by:
            by[w['palabra']].setdefault('puntos_adicionales', []).append(w['puntos'])
        else:
            cur['palabras'].append(w); by[w['palabra']] = w
    b = json.dumps(cur, separators=(',', ':'), ensure_ascii=False).encode()
    open(p, 'wb').write(b)
    e = {'archivo': f, 'n': len(cur['palabras']), 'bytes': len(b), 'sha1': hashlib.sha1(b).hexdigest()[:12]}
    idx['partes'] = [x for x in idx['partes'] if x['archivo'] != f] + [e]
idx['partes'].sort(key=lambda x: x['archivo'])
idx['n_palabras'] = sum(x['n'] for x in idx['partes'])
json.dump(idx, open(f'{DST}/indice.json', 'w'), ensure_ascii=False)
print('palabras en escaneo/:', idx['n_palabras'])
