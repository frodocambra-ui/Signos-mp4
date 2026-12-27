#!/usr/bin/env python3
"""Regenera indexes/palabras.json con todas las lenguas que usa la app.

Antes solo Nelson y LSE: LSC (1.413 palabras, con nombres completos como
susan.mp4 y pol.mp4) y LSF dependían de api.github.com, cuyo listado se
corta en 1000 archivos, y palabras que sí tienen vídeo se deletreaban.
El índice estático no usa la API ni tiene límite por IP.
"""
from pathlib import Path
import json


def names(folder: Path) -> list[str]:
    if not folder.is_dir():
        return []
    return sorted(
        (p.stem for p in folder.iterdir() if p.is_file() and p.suffix.lower() == '.mp4'),
        key=str.lower,
    )


root = Path('videos')
data = {
    'nelson': names(root / 'nelson' / 'palabras'),
    'nelson-lsc': names(root / 'nelson' / 'lsc' / 'palabras'),
    'lse': names(root / 'lse' / 'palabras'),
    'lsc': names(root / 'lsc' / 'palabras'),
    'lsf': names(root / 'lsf' / 'palabras'),
    'lse-frases': names(root / 'lse' / 'frases'),
    'lsc-frases': names(root / 'lsc' / 'frases'),
    'lse-abecedario': names(root / 'lse' / 'abecedario'),
    'lsc-abecedario': names(root / 'lsc' / 'abecedario'),
    'lsf-abecedario': names(root / 'lsf' / 'abecedario'),
}
out = Path('indexes/palabras.json')
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print(' '.join(f"{k}={len(v)}" for k, v in data.items()) + f" -> {out}")
