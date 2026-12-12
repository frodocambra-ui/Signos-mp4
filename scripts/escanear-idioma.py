#!/workspace/escaner/venv/bin/python
"""Escanea vídeos de Susan (MediaPipe, mismo escáner que /workspace/escaner) y los guarda en el formato
de 'puntos' de Signos-mp4/escaneo/ (24 fotogramas máx., centrado en hombros), partido por letra inicial.
Uso: escanear_idioma.py <idioma lse|lsc> <carpeta_salida> <carpeta_videos> palabra1 palabra2 ...
Cada idioma va a SU carpeta de salida; nunca se mezclan."""
import sys, json, os, hashlib, unicodedata
sys.path.insert(0,'/workspace/escaner'); sys.path.insert(0,'/workspace/reco_calib')
from pathlib import Path
from escaner_lib import escanear_video, crear_landmarker
from lmconv import a_puntos
idioma, out, vdir, *palabras = sys.argv[1:]
out=Path(out); (out/'landmarks').mkdir(parents=True, exist_ok=True)
partes={}; fallos=[]
for w in palabras:
    rel=f'videos/{idioma}/palabras/{w}.mp4'
    lm=crear_landmarker()
    try: res=escanear_video(Path(vdir)/f'{w}.mp4', rel, None, landmarker=lm)
    finally: lm.close()
    if not res.get('ok') or not res.get('obj'): fallos.append(w); print('FALLO',w,flush=True); continue
    o=res['obj']; o['idioma']=idioma
    (out/'landmarks'/f'{w}.json').write_text(json.dumps(o,separators=(',',':'),ensure_ascii=False))
    p=a_puntos(o, f'susan/{w}.json', maxf=24, extra={'licencia':'Uso público libre. Citar SignoLand.','atribucion':f'SignoLand, vídeo de Susan en frodocambra-ui/Signos-mp4 ({rel})','signante':'Susan','source':'susan_github','idioma':idioma})
    if not p: fallos.append(w); print('SIN MANOS',w,flush=True); continue
    k=unicodedata.normalize('NFD',w[0]); k=''.join(c for c in k if not unicodedata.combining(c)); k=k if k.isalpha() else '0'
    partes.setdefault(k,[]).append({'palabra':w,'idioma':idioma,'explicacion':None,'puntos':p})
    print('ok',w,o['n_frames'],o['pct_manos'],flush=True)
info=[]
for k,pal in sorted(partes.items()):
    b=json.dumps({'palabras':pal},separators=(',',':'),ensure_ascii=False).encode()
    (out/f'{k}.json').write_bytes(b)
    info.append({'archivo':f'{k}.json','n':len(pal),'bytes':len(b),'sha1':hashlib.sha1(b).hexdigest()[:12]})
idx={'version':'2026-12-12','idioma':idioma,'formato':'palabras con puntos (pose, mano_izq, mano_der, cara, blendshapes) por fotograma, centrados entre hombros (igual que escaneo/ de LSE)','n_palabras':sum(i['n'] for i in info),'partes':info,'fallos':fallos}
(out/'indice.json').write_text(json.dumps(idx,ensure_ascii=False,indent=1))
print('TOTAL',idx['n_palabras'],'fallos',fallos)
