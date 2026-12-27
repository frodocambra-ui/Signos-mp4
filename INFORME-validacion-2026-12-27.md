# Informe índice Signos-mp4 — 27-12-2026 (sin subir nada)

Revisado contra GitHub `frodocambra-ui/Signos-mp4` main en
`f80f5db4b259596506d64e93664dde06da87bd88` (09:37 UTC, «Paraules LSC
lletra A, 9:16 blau marí») y los troceados locales de esta carpeta
(preparados 09:33 UTC). No se ha subido nada a GitHub ni tocado Lovable,
ni se ha lanzado ningún workflow.

## Conteos: dos ya no son los que se creían

| Trozo | Se creía | Índice troceado local | Carpeta real en main | Veredicto |
|---|---|---|---|---|
| lse-palabras | 901 | 920 | 920 MP4, conjunto idéntico | **901 ya no**: el bot regeneró `palabras.json` a las 09:22 y recuperó las 19 palabras con ñ (año, baño, cumpleaños, cuñada/o, decoracion-navideña, enseñar, mañana, montaña, nariz-aguileña, niño, ojos-pequeños, otoño, pañuelo, pequeño, pestañas-largas, reñir, soñar, sueño) que el índice de 901 había perdido |
| lse-frases | 304 | 304 | 304 MP4 (+ `frases.csv`, no vídeo) | sigue cierto |
| lsc-palabras | 1428 | 1428 | **1428 ya no**: hay 30 vídeos nuevos de la letra A subidos 09:36–09:37 que no están en el troceado ni en `palabras.json` | total exacto sin regenerar no se puede afirmar: la API de contenidos corta el listado en 1000 (devuelve a-… hasta `pages`), así que el conteo contra carpeta de LSC solo sale del checkout/workflow, no de la API |
| lsc-frases | 189 | 189 | 189 MP4, idéntico | sigue cierto |
| lsf-palabras | 105 | 105 | 105 MP4, idéntico | sigue cierto |
| lse-abecedario | 29 | 29 | 29 (A–Z + CH, LL, Ñ) | sigue cierto |
| lsc-abecedario | 29 | 29 | 29 (A–Z + LL, NY, Ç) | sigue cierto |
| lsf-abecedario | 25 | 25 | 25 (A–Z sin la X) | sigue cierto; falta la X si se quiere el alfabeto completo |
| nelson-palabras | — | 94 | 94 MP4, idéntico | — |
| nelson-lsc-palabras | — | 55 | 55 MP4, idéntico | — |

Las 30 LSC nuevas sin indexar (todas letra A): a-baix-avall, a-dalt-amunt,
accelerador, accessibilitat, accident-de-vehicle, accions-actes,
acte-public, actor, acupuntura, adequat, adjectiu, administratiu, adverbi,
afluent, africa, agent-rural, agressio, agressivitat, agricultura,
agulla-de-cosir, aigua-oxigenada, aixi, aixo-no, ajudes-tecniques,
al-final-al-fons, al-mig, alacant, alarma-lluminosa, albacete,
alcada-general. Si nadie borró nada en esos dos commits, LSC sería 1458,
pero eso hay que confirmarlo regenerando, no darlo por hecho.

En main hoy solo existe `indexes/palabras.json` (57.651 bytes, ya con las
19 de la ñ); los troceados y el manifest todavía no están subidos.

## Duplicados y nombres rotos

- Duplicados exactos, por mayúsculas o por acentos: **ninguno** en los 10
  trozos. Ñ/Ç no colisionan con N/C (letras propias del abecedario).
- Nombres rotos estructurales (espacios, guión bajo, puntos, guiones
  dobles/en extremos, mayúsculas fuera del abecedario, caracteres raros):
  **ninguno**. Listas ordenadas.
- No ASCII: 19 en lse-palabras y 20 en lse-frases (la ñ) + Ñ/Ç de
  abecedarios. No es un error, pero es justo lo que hizo perder 19
  palabras en el índice de 901: la app debe codificar la URL.
- A revisar a ojo (posibles erratas o variantes, no afirmo que estén mal):
  `zapatod-de-tacon` en LSE (¿zapato?), `hola-1`/`hola-2` y numéricos
  `2`/`25` en LSE, y mezcla de idioma: en LSF hay coche, correr, escuchar,
  hola, sed, yo (también avion/bien/cafe/dormir/mal/triste/tu/venir, que
  coinciden en francés); en LSC, `yo` y `padre`. Pueden ser variantes
  buscadas o restos; que lo confirme Frodo.

## Palabras críticas que faltan (aviso del validador)

- LSE: ninguna de hola, adios, gracias, por-favor, de-nada, ayuda,
  emergencia, espanol. (`susan` no existe como palabra LSE; sí hay frases
  hola-soy-susan-…; en LSC sí existen `susan` y `pol`.)
- LSC: **ajuda, emergencia** (confirmar grafía esperada: no hay ninguna
  variante parecida indexada) y las 6 de dentro de la app ya conocidas en
  cola: **velocitat, escanejar, traduir, cercar, pausa, tornar**.
- LSF: **de-rien** (ya conocido: se deletrea hasta crear el vídeo).
  bonjour, au-revoir, merci, s-il-vous-plait, aide, francais sí están.

## Vídeos que no sean la Susan oficial: cómo detectarlos sin inventar

Desde el índice o el nombre **no se puede saber quién signa**. Lo honesto
es marcar candidatos a revisión humana, y eso hace el validador con
`--probe --frames --hashes` sobre un checkout con `videos/`:

1. `--probe` (ffprobe): avisa si no es 720×1280 9:16, el formato oficial.
2. `--frames` (ffmpeg): avisa si las esquinas de un fotograma no son azul
   oscuro (fondo oficial). Un fondo distinto delata otro origen.
3. `--hashes`: avisa si el mismo vídeo exacto está con dos nombres
   (signo reutilizado, como pasó con el «Feliz Navidad» que era «hola»).
4. Nelson queda fuera de estas comprobaciones: Nelson no es Susan.

Ninguno de los tres prueba identidad: un vídeo 720×1280 azul puede ser de
otra persona y una Susan oficial antigua puede no cumplir el formato. La
confirmación sigue siendo mirar el vídeo (o una referencia facial
aprobada, que no se ha usado aquí). En esta revisión no se han descargado
los MP4, así que no hay lista de «no Susan»: hay el mecanismo para
generarla en el checkout/workflow.

## Workflow: huecos antes de subir los troceados

`.github/workflows/update-word-index.yml` en main:

- Solo se dispara con `videos/nelson/palabras/**`, `videos/lse/palabras/**`,
  el script y el propio yml. Subir vídeos LSC/LSF/frases/abecedarios (como
  las 30 de hoy) **no regenera el índice**.
- Solo hace `git add indexes/palabras.json`: si se sube el script nuevo que
  genera troceados, el bot no commiteará los troceados ni el manifest.
- El script preparado usa `rglob` sobre todo `videos/`: en el repo real
  crearía troceados extra que hoy no están en el manifest (p. ej.
  `asl-palabras` con 9 MP4, `nelson` suelto con 26, `nelson-cuentos`,
  `nelson-letras` y cada idioma futuro con vídeos). Hay que decidir:
  lista cerrada de 10 trozos o aceptar todos y que el manifest crezca.
  El validador avisa de cada carpeta con MP4 fuera de los 10 conocidos.
- 403: no se ha intentado lanzar el workflow, como se pidió. El último
  commit del bot (09:22 UTC) sí entró, así que ese día el push del bot
  funcionaba; si al integrarlo da 403, será de permisos del workflow
  (`contents: write` ya está declarado) o de protección de rama, y habrá
  que verlo en el log de esa ejecución, no antes.

Propuesta de integración (la hace el agente padre con aprobaciones):
subir troceados + manifest + `palabras.json` regenerado + validador +
tests, ampliar los `paths` del workflow a `videos/**`, `git add indexes/`
y correr `python3 scripts/validate-word-index.py --probe` antes de
commitear (sin `--strict` hasta que las críticas en cola existan, o los
avisos bloquearían cada subida).

## Archivos preparados en esta carpeta

- `scripts/validate-word-index.py` — validador (conteos manifest/trozos/
  carpetas/palabras.json, duplicados, nombres rotos, críticas, Susan
  formato/fondo/hash). Salida 0/1/2, `--json`, `--strict`.
- `tests/test_validate_word_index.py` — 12 tests, todos en verde
  (`python3 -m unittest discover -s tests -v`).
- `informe-validacion.json` — salida del validador sobre los troceados
  locales: 0 errores, 8 avisos (no ASCII x4, falta palabras.json junto a
  los troceados, críticas LSC, críticas LSF, sin carpeta videos/ local).
- Este informe. Los `indexes/*.json` y `scripts/update-word-index.py`
  preparados no se han modificado.
