# cambiooficial

Tipo de cambio oficial SUNAT, actualizado solo todos los días.

- `fabrica.py`: lee el tipo de cambio SBS de la API pública del BCRP, calcula el tipo de cambio que publica SUNAT para cada día y fabrica la portada, una página por mes y una por día.
- `.github/workflows/actualizar.yml`: corre la fábrica todos los días a las 7:47 a. m. (hora de Lima) y publica en GitHub Pages.
- `plantilla/`: estilos y JavaScript de la página.
