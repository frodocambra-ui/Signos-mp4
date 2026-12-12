# Escaneo de reconocimiento de signos — catalán (LSC)

Carpeta **solo de catalán / LSC**. No se mezcla con castellano (`escaneo/`, LSE) ni con ningún otro idioma.

Regla de uso (Alfredo, 12-12-2026): si el usuario elige **catalán**, el reconocimiento de signos carga solo esta carpeta; si elige **castellano**, solo `escaneo/`; cada idioma, su carpeta (`escaneo-<código>/`: `escaneo-lsc/`, y las que vengan).

## Contenido
- `indice.json` — lista de partes (`archivo`, `n`, `bytes`, `sha1` = primeros 12 caracteres del SHA-1 del archivo), igual que `escaneo/indice.json`.
- `<letra>.json` — `{"palabras":[{palabra, idioma:"lsc", explicacion:null, puntos:{fuente_plantilla, n_frames_original, fps_original, frames:{pose, mano_izq, mano_der, cara, blendshapes}, licencia, atribucion, signante, source, idioma}}]}`. Mismo formato de `puntos` que `escaneo/` (24 fotogramas como máximo, MediaPipe, centrado entre hombros, escala = anchura de hombros).
- `frases.json` — plantillas de frases (ver abajo). De momento vacío.
- Vídeos de origen: `videos/lsc/palabras/<palabra>.mp4` (nombre en catalán, sin prefijo `lsc-`).

## Frases (formato previsto, aún sin datos)
Hoy el reconocimiento (`signDecode`) parte el signado continuo en trozos y busca cada trozo entre las plantillas de palabra; **no hay plantillas de frase** ni en `escaneo/` ni aquí. Las frases en vídeo de LSE (`videos/lse/frases/`) existen, pero solo como vídeo para mostrar, sin escanear.
Formato para cuando crezca el vocabulario (mismo en cada carpeta de idioma):
```json
{"idioma":"lsc","frases":[{"frase":"texto en el idioma hablado","orden_signos":["palabra1","palabra2"],"gramatica":"nota del orden correcto de esa lengua de signos","video":"videos/lsc/frases/<archivo>.mp4","puntos":{ "…igual que una palabra…" }}]}
```
`orden_signos` usa nombres de palabra que existan en esa misma carpeta. El orden y la gramática de cada frase hay que validarlos con la lengua correspondiente (LSC o LSE) antes de escanearla. Para usar estas frases en el móvil hace falta cambiar el código de la app (no hecho).
