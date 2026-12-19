# Un versículo para ti (QR → versículo aleatorio)

Web app 100 % estática. Sin backend, sin build, sin dependencias. Abre al instante, funciona offline tras la primera visita (service worker) y evita repetir versículos recientes (localStorage).

## Estructura

```
index.html            página (CSS inline, 1 solo JS)
app.js                lógica: aleatorio sin repetición, Otro, Copiar
sw.js                 caché offline (stale-while-revalidate)
manifest.webmanifest  PWA ligera
data/curated-refs.json  las 100 referencias curadas (solo citas, sin texto)
data/verses.json      los 100 versículos con texto (se genera desde la fuente oficial)
data/biblia.json      Biblia entera (opcional, se genera con --full)
icons/                iconos PWA
tools/
  build_data.py       genera verses.json (100) y biblia.json (entera) desde el USFM oficial
  validate.py         audita cualquier JSON contra el texto oficial (USFM)
  make_qr.py          genera el QR con zona tranquila
  make_icons.py       regenera iconos
_headers, vercel.json no-cache para sw.js y datos
```

## 1. Generar los datos desde la fuente oficial (obligatorio antes de imprimir)

El zip trae un `verses.json` de arranque con 40 versículos escritos a mano y **sin verificar** (`"verified": false`), solo para que la app abra al probar. Los 100 definitivos salen del texto oficial, para no alterar ni una coma:

1. Descarga **spaRV1909** (Reina-Valera 1909, dominio público) en formato **USFM** desde eBible.org (sección Downloads) y descomprímelo, por ejemplo en `./spaRV1909_usfm`.
2. `python3 tools/build_data.py --ref ./spaRV1909_usfm`
   Escribe `data/verses.json` con los 100 de `data/curated-refs.json` y `"verified": true`. Si alguna referencia no existe, no escribe nada y te dice cuál.
3. Para la **Biblia entera**: `python3 tools/build_data.py --ref ./spaRV1909_usfm --full`
   Genera además `data/biblia.json` (unos 4–5 MB, ~1.3 MB con gzip en Pages/Netlify/Vercel). Debe reportar 66 libros y ~31.100 versículos.
4. Opcional, auditoría: `python3 tools/validate.py --ref ./spaRV1909_usfm` debe decir "Iguales: 100".

No uses RVR1960: tiene derechos de autor.

Cambiar la lista: edita `data/curated-refs.json` (formato `"Libro cap:ver"` o `"Libro cap:ver1-ver2"`) y repite el paso 2.

### Modo Biblia entera

En `app.js` cambia `mode: 'curated'` a `mode: 'full'` (o prueba sin tocar nada con `?m=full` al final de la URL). El primer versículo sale al instante del set curado; `biblia.json` se baja en segundo plano y luego el sorteo usa toda la Biblia, limitado a versículos de 45 a 320 caracteres y sin genealogías obvias. Si `biblia.json` no carga, sigue con los 100.

Ojo: el azar sobre toda la Biblia también saca pasajes de guerras, leyes y listas que, sin contexto, desconciertan a quien escanea un tratado. Para el QR impreso recomiendo `curated`; `full` va mejor para uso personal o una web aparte.

## 2. Probar en local

```
python3 -m http.server 8080
# abre http://localhost:8080
```

## 3. Deploy (elige uno)

**GitHub Pages**
```
git init && git add . && git commit -m "versiculo"
git branch -M main
git remote add origin https://github.com/TU-USUARIO/versiculo.git
git push -u origin main
```
Repo → Settings → Pages → Source: *Deploy from a branch* → `main` / `/ (root)`. URL: `https://TU-USUARIO.github.io/versiculo/`. Todo usa rutas relativas, así que funciona en subcarpeta.

**Netlify**: arrastra la carpeta a app.netlify.com/drop (o conecta el repo; sin build command, publish directory `.`).

**Vercel**: `npx vercel --prod` dentro de la carpeta (framework: *Other*, sin build).

Recomendado: dominio propio corto (ej. `versiculo.tuiglesia.org`). Una URL corta = QR con menos módulos = escaneo más rápido y tolerante a impresión mala. Además la URL del QR queda impresa para siempre: con dominio propio puedes cambiar de hosting sin reimprimir.

## 4. Generar el QR

```
pip install segno
python3 tools/make_qr.py https://TU-URL-FINAL/ qr-versiculo
```
Salida: `qr-versiculo.svg` (úsalo en la imprenta/diseño) y `.png`. Ya incluye **zona tranquila de 4 módulos**. Reglas: negro sobre blanco, nunca invertido ni con color claro sobre oscuro; no recortes el margen; no le pongas logo encima; usa la URL final (https y con barra final).

## 5. Checklist de prueba de impresión

- [ ] `build_data.py` corrido con el USFM oficial: `verified: true` en `data/verses.json` y 100 versículos. Compara 5–10 a mano con una Biblia impresa.
- [ ] Reemplazados todos los teléfonos/URLs placeholder del tratado por los reales (y llamados/probados).
- [ ] QR apunta a la URL final con https; se abre sin avisos de seguridad.
- [ ] Tamaño impreso del QR (sin contar el margen) ≥ 2.5 cm; el script te sugiere el mínimo según la URL.
- [ ] Margen blanco de 4 módulos intacto, sin texto ni dibujos encima.
- [ ] Contraste: QR negro puro sobre blanco/papel muy claro. Si el papel es de color o brillante, haz prueba extra.
- [ ] Imprime una copia de prueba con **la misma impresora y papel** del tiraje final (no solo en pantalla).
- [ ] Escanea esa copia con al menos 3 teléfonos (un Android gama baja, un iPhone, uno con cámara mala), con luz tenue y a unos 15–20 cm.
- [ ] Prueba con datos móviles (no solo wifi) y una vez en modo avión tras abrirlo antes (debe seguir abriendo).
- [ ] Pulsa "Otro" 10 veces: no debe repetir versículos seguidos. "Copiar" pega el texto con su referencia.
- [ ] Texto del gancho "Léelo cuando más lo necesites" legible y sin tocar el QR.
- [ ] Doblez/corte del tratado no pasa por el QR.
- [ ] Una vez impreso, revisa un ejemplar del tiraje real antes de repartir.

## Notas técnicas

- Sin repeticiones: se guardan los últimos 30 IDs (máx. la mitad del dataset) por navegador. Con 100 versículos, nadie ve el mismo hasta ver 30 distintos.
- Datos externos opcionales: `CONFIG.remoteUrl` en `app.js` (mismo formato JSON). Se mezcla con el local y, si falla, no pasa nada.
- Si cambias archivos y quieres forzar actualización en teléfonos con la PWA ya abierta, sube `CACHE` en `sw.js` (`versiculo-v3`).
- OpenGraph incluye título y descripción. Si quieres imagen de vista previa en WhatsApp, agrega `og:image` con URL absoluta cuando ya tengas dominio.
