# Escaneo nuevo de castellano (LSE) — pendiente de fusionar

Solo **castellano / LSE** (vídeos de `videos/lse/palabras/` de Susan que aún no tenían escaneo de Susan en `escaneo/`, escaneados el 12-12-2026: 45 palabras, entre ellas `25`, `alumno`, `asco`). Mismo formato que `escaneo/` (ver `escaneo-lsc/LEEME.md`).

**No está en uso:** la app carga `escaneo/indice.json` y sus partes; esta carpeta no la lee nadie. Se deja aparte para no cambiar el reconocimiento en vivo sin probarlo. Para activarlo: `python3 scripts/fusionar-escaneo-lse.py` (añade las palabras nuevas a `escaneo/<letra>.json` y recalcula `escaneo/indice.json`), tras comprobar el reconocimiento.

Avisos del escaneo: `pantalon-corto` (30 % de fotogramas con manos) y `frio` (73 %) se detectaron peor que el resto (100 %).
Frases: ver sección «Frases» de `escaneo-lsc/LEEME.md`; en castellano irán en `escaneo/frases.json` (aún no existe) con orden LSE.
