# Checklist del viernes

Todo el código, la app, los informes y la presentación ya están hechos. Faltan las fotos, correr el notebook y copiar los números.

## 1. Fotos (mañana / tarde / noche) — ~2 h en total

- [ ] Fotos de las **etiquetas** de las 5 piezas (no van al dataset).
- [ ] **S1** (mañana, mesa de madera, luz de ventana): 15 por pieza + 25 negativos. Grilla en `docs/protocolo_captura.md`.
- [ ] **S2** (fondo blanco, luz LED).
- [ ] **S3** (escritorio con cosas, lámpara cálida).
- [ ] **S4** (otro lugar, otro fondo, **otro celular** si es posible). No mirar estas fotos al configurar nada.
- [ ] Discos del trío **siempre a 20, 35 y 50 cm**, los tres por igual.
- [ ] Subir a `Mi unidad/Final_Vision/raw/<S1..S4>/<hdd25|hdd35|ssd25|ram_ddr3|psu|negativos>/`.

## 2. Fichas — 15 min

- [ ] Editar `web/public/fichas.json` (en GitHub: lápiz ✏️) y reemplazar cada `[COMPLETAR…]` con los datos de las etiquetas.
- [ ] Verificar si la RAM dice **PC3** (1.5 V) o **PC3L** (1.35 V), si es DIMM o SO-DIMM, y la potencia de la fuente.

## 3. Entrenamiento — ~15 min de máquina

- [ ] Abrir el notebook con el botón de Colab del README → GPU T4.
- [ ] *(Opcional)* Secreto `GITHUB_TOKEN` para que suba el modelo solo.
- [ ] **Ejecutar todas.** Revisar en la celda 1 que no haya avisos ⚠ ni duplicados entre splits.
- [ ] Si no usaste token: descargar `salidas/web_modelo/` de Drive → copiar a `web/public/modelo/` → commit y push.

## 4. Vercel — 5 min (una sola vez)

- [ ] vercel.com → Add New → Project → `Final_Vision` → **Root Directory: `web`** → Deploy.
- [ ] Abrir la URL en el celular, permitir la cámara y probar las 5 piezas.
- [ ] Abrir `URL/?diag=1` → Ejecutar pruebas → anotar la **paridad** (> 0.999) y la **latencia**. Repetir en un segundo celular si hay.

## 5. Completar los documentos — ~1 h

Todos los números están en `resultados/resumen.md` (o `salidas/resumen.md` en Drive) y las figuras en `resultados/figuras/`.

- [ ] `entregables/Informe_tecnico.docx`: buscar (Ctrl+B) `COMPLETAR`, reemplazar e insertar las figuras indicadas. Actualizar el índice (clic derecho → Actualizar campos).
- [ ] `entregables/Informe_ejecutivo.docx`: lo mismo. **Verificar que el cuerpo quede entre 3 y 5 páginas.**
- [ ] Presentación: reemplazar los recuadros amarillos `[__]`. Cambiar las capturas de la app por las reales.
- [ ] Reemplazar las capturas de la app en ambos informes por capturas con el modelo entrenado.

## 6. Ensayo

- [ ] Ensayar con cronómetro: **menos de 13 minutos** (pasarse de 15:00 anula 24 pts).
- [ ] Preparar piezas físicas para la demo + 1 objeto ajeno (cable o pendrive).
- [ ] Dejar la app cargada antes de empezar.
