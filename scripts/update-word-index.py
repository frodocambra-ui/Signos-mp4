#!/usr/bin/env python3
"""Regenera los índices de palabras sin depender de api.github.com.

- indexes/palabras.json: índice completo (compatibilidad).
- indexes/<lengua>-<categoría>.json: trozos por lengua/categoría
  (lse-palabras, lsc-palabras, lsf-palabras, lse-frases, lsc-frases,
  lse-abecedario, lsc-abecedario, lsf-abecedario, nelson-palabras,
  nelson-lsc-palabras lista cerrada de 10).
Así, al crecer LSE/LSC/LSF o entrar lenguas nuevas, la app pide solo su
trozo y ningún listado se corta en 1000 archivos. Incluye palabras, frases,
abecedarios y nombres completos (susan/pol en LSC) porque salen de las
carpetas reales de vídeos.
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
# Carpetas conocidas con su clave histórica en palabras.json.
known = {
    'nelson': root / 'nelson' / 'palabras',
    'nelson-lsc': root / 'nelson' / 'lsc' / 'palabras',
    'lse': root / 'lse' / 'palabras',
    'lsc': root / 'lsc' / 'palabras',
    'lsf': root / 'lsf' / 'palabras',
    'lse-frases': root / 'lse' / 'frases',
    'lsc-frases': root / 'lsc' / 'frases',
    'lse-abecedario': root / 'lse' / 'abecedario',
    'lsc-abecedario': root / 'lsc' / 'abecedario',
    'lsf-abecedario': root / 'lsf' / 'abecedario',
}
data = {key: names(folder) for key, folder in known.items()}
out_dir = Path('indexes')
out_dir.mkdir(parents=True, exist_ok=True)
(out_dir / 'palabras.json').write_text(
    json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')

# Trozos: lista cerrada de 10 (las que la app pide). Carpetas nuevas con
# MP4 las avisa scripts/validate-word-index.py; se añaden aquí a propósito,
# nunca solas, para que el manifest no crezca sin revisión.
split_folders = {
    'nelson-palabras': known['nelson'],
    'nelson-lsc-palabras': known['nelson-lsc'],
    'lse-palabras': known['lse'],
    'lsc-palabras': known['lsc'],
    'lsf-palabras': known['lsf'],
    'lse-frases': known['lse-frases'],
    'lsc-frases': known['lsc-frases'],
    'lse-abecedario': known['lse-abecedario'],
    'lsc-abecedario': known['lsc-abecedario'],
    'lsf-abecedario': known['lsf-abecedario'],
}
splits = {name: names(folder) for name, folder in split_folders.items()}
for name, found in splits.items():
    (out_dir / f'{name}.json').write_text(
        json.dumps(found, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
manifest = {name: len(found) for name, found in sorted(splits.items())}
(out_dir / 'manifest.json').write_text(
    json.dumps(manifest, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print(' '.join(f"{k}={len(v)}" for k, v in data.items()))
print('trozos:', ' '.join(f"{k}={v}" for k, v in manifest.items()))
