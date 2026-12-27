#!/usr/bin/env python3
"""Banco de pruebas automático del índice de palabras de Signos-mp4.

Comprueba, sin red y sin tocar nada:
  1. Conteo por idioma/categoría: manifest.json == trozos indexes/*.json
     == carpetas reales videos/... (si el checkout tiene videos/).
  2. indexes/palabras.json (compatibilidad) == trozos, si existe.
  3. Duplicados exactos, por mayúsculas y por normalización de acentos
     (la ñ y la ç cuentan como letras propias, no colisionan con n/c).
  4. Nombres rotos: vacíos, espacios, guiones dobles o en los extremos,
     guión bajo, puntos, mayúsculas fuera del abecedario, caracteres raros,
     lista sin ordenar. Los nombres no ASCII (ñ) se avisan, no se prohíben:
     ya causaron que LSE pasara de 920 a 901 en un índice.
  5. Palabras críticas que faltan (aviso, no error): saludos, ayuda,
     emergencia, nombre del idioma y las palabras de dentro de la app.
  6. Vídeos que quizá no son la Susan oficial SOLO como aviso de revisión
     (--probe / --frames / --hashes). Un nombre de archivo no prueba quién
     signa: esto detecta formato distinto (no 720x1280 9:16), fondo que no
     es azul oscuro en las esquinas y el mismo vídeo reutilizado con dos
     nombres. La identidad solo la confirma una persona mirando el vídeo.
     Las carpetas de Nelson quedan fuera: Nelson no es Susan.

Uso:
  python3 scripts/validate-word-index.py [--root .] [--indexes indexes]
      [--json informe.json] [--probe] [--frames] [--hashes] [--strict]

Salida: 0 = sin errores (puede haber avisos), 1 = errores (o avisos con
--strict), 2 = no se pudo ejecutar. Pensado para correr en el workflow
antes de commitear el índice regenerado.
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import json
import re
import shutil
import subprocess
import sys
import unicodedata
from pathlib import Path

# Trozo -> carpeta de vídeos y clave histórica en palabras.json.
KNOWN = {
    "nelson-palabras": ("videos/nelson/palabras", "nelson"),
    "nelson-lsc-palabras": ("videos/nelson/lsc/palabras", "nelson-lsc"),
    "lse-palabras": ("videos/lse/palabras", "lse"),
    "lsc-palabras": ("videos/lsc/palabras", "lsc"),
    "lsf-palabras": ("videos/lsf/palabras", "lsf"),
    "lse-frases": ("videos/lse/frases", "lse-frases"),
    "lsc-frases": ("videos/lsc/frases", "lsc-frases"),
    "lse-abecedario": ("videos/lse/abecedario", "lse-abecedario"),
    "lsc-abecedario": ("videos/lsc/abecedario", "lsc-abecedario"),
    "lsf-abecedario": ("videos/lsf/abecedario", "lsf-abecedario"),
}

# Si falta una de estas, la app deletrea o se queda sin saludo/ayuda.
# Es un aviso: algunas ya se sabe que faltan y están en cola de creación.
CRITICAL = {
    "lse-palabras": ["hola", "adios", "gracias", "por-favor", "de-nada",
                     "ayuda", "emergencia", "espanol"],
    "lsc-palabras": ["hola", "adeu", "gracies", "si-us-plau", "de-res",
                     "ajuda", "emergencia", "susan", "pol", "catala",
                     "velocitat", "escanejar", "traduir", "cercar",
                     "pausa", "tornar"],
    "lsf-palabras": ["bonjour", "au-revoir", "merci", "de-rien",
                     "s-il-vous-plait", "aide", "francais"],
}

# Formato oficial acordado para Susan: vertical 9:16, 720x1280, fondo azul.
OFFICIAL_SIZE = (720, 1280)

BROKEN_RE = re.compile(r"[^A-Za-zÀ-ÿ0-9\-']")


def normalize(name: str) -> str:
    """Minúsculas sin acentos, pero ñ/ç siguen siendo letras distintas."""
    protected = name.lower().replace("ñ", "\ue000").replace("ç", "\ue001")
    stripped = "".join(
        c for c in unicodedata.normalize("NFD", protected)
        if unicodedata.category(c) != "Mn"
    )
    return stripped.replace("\ue000", "ñ").replace("\ue001", "ç")


def check_names(split: str, names: list, report: dict) -> None:
    errors, warnings = report["errors"], report["warnings"]
    if not all(isinstance(n, str) for n in names):
        errors.append(f"{split}: hay entradas que no son texto")
        names = [n for n in names if isinstance(n, str)]
    for label, key in (("exactos", lambda n: n),
                       ("por mayúsculas", str.lower),
                       ("por acentos", normalize)):
        dup = [n for n, c in collections.Counter(map(key, names)).items() if c > 1]
        if dup:
            errors.append(f"{split}: duplicados {label}: {sorted(dup)}")
    if names != sorted(names, key=str.lower):
        warnings.append(f"{split}: la lista no está ordenada alfabéticamente")
    is_alphabet = split.endswith("-abecedario")
    for n in names:
        reasons = []
        if not n or n != n.strip():
            reasons.append("vacío o con espacios en los extremos")
        if " " in n:
            reasons.append("contiene espacios")
        if "_" in n:
            reasons.append("guión bajo (la convención es guión -)")
        if "." in n:
            reasons.append("contiene un punto (¿extensión pegada?)")
        if n.startswith("-") or n.endswith("-") or "--" in n:
            reasons.append("guión al principio/final o doble")
        if BROKEN_RE.search(n):
            reasons.append("caracteres fuera de letras/números/guión")
        if not is_alphabet and n != n.lower():
            reasons.append("mayúsculas fuera del abecedario")
        if reasons:
            errors.append(f"{split}: nombre roto {n!r}: {', '.join(reasons)}")
    non_ascii = [n for n in names if any(ord(c) > 127 for c in n)]
    if non_ascii:
        warnings.append(
            f"{split}: {len(non_ascii)} nombres no ASCII {non_ascii[:5]}"
            f"{'...' if len(non_ascii) > 5 else ''} (revisar que la URL se "
            "codifique bien; la ñ ya hizo perder 19 palabras una vez)")


def folder_stems(folder: Path) -> list[str]:
    return sorted(
        (p.stem for p in folder.iterdir()
         if p.is_file() and p.suffix.lower() == ".mp4"),
        key=str.lower)


def probe_video(path: Path) -> tuple[int, int, float] | None:
    if not shutil.which("ffprobe"):
        return None
    out = subprocess.run(
        ["ffprobe", "-v", "quiet", "-select_streams", "v:0",
         "-show_entries", "stream=width,height:format=duration",
         "-of", "json", str(path)],
        capture_output=True, text=True)
    try:
        data = json.loads(out.stdout)
        stream = data["streams"][0]
        return (int(stream["width"]), int(stream["height"]),
                float(data.get("format", {}).get("duration", 0)))
    except Exception:
        return None


def corner_color(path: Path) -> tuple[int, int, int] | None:
    """Color medio de las 4 esquinas de un fotograma (PPM vía ffmpeg)."""
    if not shutil.which("ffmpeg"):
        return None
    out = subprocess.run(
        ["ffmpeg", "-v", "quiet", "-i", str(path), "-frames:v", "1",
         "-vf", "scale=64:114", "-f", "image2pipe", "-vcodec", "ppm", "-"],
        capture_output=True)
    data = out.stdout
    try:
        header, _, pixels = data.partition(b"\n255\n")
        width, height = (int(x) for x in header.splitlines()[1].split())
        corners = [(0, 0), (width - 1, 0), (0, height - 1),
                   (width - 1, height - 1)]
        rgb = [0, 0, 0]
        for x, y in corners:
            i = (y * width + x) * 3
            for c in range(3):
                rgb[c] += pixels[i + c] // len(corners)
        return tuple(rgb)  # type: ignore[return-value]
    except Exception:
        return None


def check_susan_format(root: Path, split: str, folder_rel: str,
                       report: dict, probe: bool, frames: bool) -> None:
    """Avisos de revisión, nunca un veredicto de identidad."""
    if split.startswith("nelson"):
        return
    folder = root / folder_rel
    if not folder.is_dir():
        return
    for video in sorted(folder.glob("*.mp4")):
        if probe:
            info = probe_video(video)
            if info is None:
                report["warnings"].append(
                    f"{split}/{video.name}: ffprobe no lo pudo leer")
            elif (info[0], info[1]) != OFFICIAL_SIZE:
                report["warnings"].append(
                    f"{split}/{video.name}: {info[0]}x{info[1]}, no es el "
                    f"formato oficial {OFFICIAL_SIZE[0]}x{OFFICIAL_SIZE[1]} "
                    "9:16; revisar si es la Susan oficial")
        if frames:
            rgb = corner_color(video)
            if rgb is not None and not (rgb[2] > rgb[0] and rgb[2] > rgb[1]
                                        and sum(rgb) < 300):
                report["warnings"].append(
                    f"{split}/{video.name}: esquinas RGB{rgb}, no parece el "
                    "fondo azul oscuro oficial; revisar a ojo")


def validate(root: Path, indexes: Path, probe=False, frames=False,
             hashes=False) -> dict:
    report: dict = {"counts": {}, "errors": [], "warnings": [],
                    "critical_missing": {}, "folder_checked": False}
    errors, warnings = report["errors"], report["warnings"]

    manifest_path = indexes / "manifest.json"
    if not manifest_path.is_file():
        errors.append("falta indexes/manifest.json")
        manifest = {}
    else:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))

    splits: dict[str, list] = {}
    for path in sorted(indexes.glob("*.json")):
        if path.stem in ("manifest", "palabras"):
            continue
        data = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(data, list):
            errors.append(f"{path.name}: no es una lista")
            continue
        splits[path.stem] = data
        report["counts"][path.stem] = len(data)
        check_names(path.stem, data, report)

    for name, count in sorted(manifest.items()):
        if name not in splits:
            errors.append(f"manifest anuncia {name}={count} pero falta "
                          f"indexes/{name}.json")
        elif len(splits[name]) != count:
            errors.append(f"manifest {name}={count} pero el trozo tiene "
                          f"{len(splits[name])}")
    for name in sorted(set(splits) - set(manifest)):
        errors.append(f"indexes/{name}.json no está en manifest.json")

    palabras_path = indexes / "palabras.json"
    if palabras_path.is_file():
        palabras = json.loads(palabras_path.read_text(encoding="utf-8"))
        for split, (_, key) in KNOWN.items():
            if split in splits and palabras.get(key) != splits[split]:
                errors.append(
                    f"palabras.json[{key!r}] ({len(palabras.get(key, []))}) "
                    f"no coincide con {split}.json ({len(splits[split])})")
    else:
        warnings.append("no hay indexes/palabras.json junto a los trozos "
                        "(compatibilidad con la app antigua)")

    for split, words in CRITICAL.items():
        missing = [w for w in words if w not in splits.get(split, [])]
        if missing:
            report["critical_missing"][split] = missing
            warnings.append(f"{split}: faltan palabras críticas {missing} "
                            "(se deletrearán o no saldrán)")

    videos = root / "videos"
    if videos.is_dir():
        report["folder_checked"] = True
        for split, (folder_rel, _) in KNOWN.items():
            folder = root / folder_rel
            if split not in splits:
                continue
            if not folder.is_dir():
                errors.append(f"{split}: no existe la carpeta {folder_rel}")
                continue
            on_disk, indexed = set(folder_stems(folder)), set(splits[split])
            if on_disk - indexed:
                errors.append(f"{split}: vídeos sin indexar "
                              f"{sorted(on_disk - indexed)}")
            if indexed - on_disk:
                errors.append(f"{split}: indexadas sin vídeo "
                              f"{sorted(indexed - on_disk)}")
            check_susan_format(root, split, folder_rel, report, probe, frames)
        # Carpetas con MP4 que el script rglob convertiría en trozos nuevos
        # sin que estén en el manifest (asl, nelson suelto, cuentos...).
        known_folders = {rel for rel, _ in KNOWN.values()}
        for folder in sorted(p for p in videos.rglob("*") if p.is_dir()):
            rel = folder.relative_to(root).as_posix()
            if rel not in known_folders and folder_stems(folder):
                warnings.append(
                    f"{rel}: tiene MP4 y no es un trozo conocido; "
                    "update-word-index.py (rglob) crearía un índice nuevo "
                    "para ella y el manifest cambiaría")
        if hashes:
            seen: dict[str, str] = {}
            for split, (folder_rel, _) in KNOWN.items():
                folder = root / folder_rel
                if not folder.is_dir():
                    continue
                for video in sorted(folder.glob("*.mp4")):
                    digest = hashlib.sha256(video.read_bytes()).hexdigest()
                    label = f"{folder_rel}/{video.name}"
                    if digest in seen and seen[digest] != label:
                        warnings.append(
                            f"mismo vídeo con dos nombres: {seen[digest]} y "
                            f"{label}; revisar que no sea un signo reutilizado")
                    seen.setdefault(digest, label)
    else:
        warnings.append("sin carpeta videos/ en el root: no se ha podido "
                        "contrastar el índice contra las carpetas reales")
    return report


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--root", type=Path, default=Path("."))
    parser.add_argument("--indexes", type=Path, default=None,
                        help="por defecto <root>/indexes")
    parser.add_argument("--json", type=Path, default=None)
    parser.add_argument("--probe", action="store_true",
                        help="ffprobe: avisar si no es 720x1280")
    parser.add_argument("--frames", action="store_true",
                        help="ffmpeg: avisar si el fondo no es azul oscuro")
    parser.add_argument("--hashes", action="store_true",
                        help="avisar de vídeos idénticos con dos nombres")
    parser.add_argument("--strict", action="store_true",
                        help="los avisos también hacen fallar (salida 1)")
    args = parser.parse_args(argv)
    indexes = args.indexes or args.root / "indexes"
    if not indexes.is_dir():
        print(f"no existe {indexes}", file=sys.stderr)
        return 2
    report = validate(args.root, indexes, args.probe, args.frames,
                      args.hashes)
    print("conteos:", " ".join(f"{k}={v}" for k, v in
                               sorted(report["counts"].items())))
    for warning in report["warnings"]:
        print("AVISO:", warning)
    for error in report["errors"]:
        print("ERROR:", error)
    print(f"resultado: {len(report['errors'])} errores, "
          f"{len(report['warnings'])} avisos, carpetas contrastadas: "
          f"{'sí' if report['folder_checked'] else 'no'}")
    if args.json:
        args.json.write_text(json.dumps(report, ensure_ascii=False, indent=2)
                             + "\n", encoding="utf-8")
    if report["errors"] or (args.strict and report["warnings"]):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
