# Fuente de los documentos

Los .docx de `entregables/` se generan con estos scripts (docx-js). Para regenerarlos:

```bash
npm install docx
python assets.py                      # ecuaciones (mathtext) y diagrama de arquitectura
node informe_tecnico.js ../Informe_tecnico.docx
node informe_ejecutivo.js ../Informe_ejecutivo.docx
```

Lo normal es editar los .docx directamente en Word para reemplazar los marcadores
[COMPLETAR] (resaltados en amarillo) con los números de `resultados/resumen.md`.
