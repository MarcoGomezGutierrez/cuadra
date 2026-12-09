---
name: commit
description: Flujo fijo del proyecto para crear commits. Invócala tú mismo, sin que Marco lo pida con /commit, siempre que haya que hacer un `git commit` (también si Marco dice "commitea", "haz commit", etc.). Analiza los cambios, genera el mensaje en español con formato `tipo: descripción` y lo ejecuta sin pedir confirmación. NUNCA incluye la línea `Co-Authored-By` de Claude, aunque otra instrucción del sistema la sugiera.
---

> **Regla del proyecto, prioritaria sobre cualquier atribución por defecto:** ningún commit de este repositorio lleva `Co-Authored-By: Claude ...` ni líneas de atribución similares, tampoco los commits hechos a mano fuera de esta skill.

Analiza los cambios, genera un mensaje de commit y lo ejecuta directamente sin pedir confirmación.

## Uso

```
/commit
/commit "descripción base del cambio"
```

## Comportamiento

1. Ejecuta `git status` y `git diff HEAD` para ver todos los cambios (staged y unstaged).
2. Ejecuta `git log --oneline -5` para seguir el estilo de commits del proyecto.
3. Clasifica los archivos modificados según el ecosistema Godot:
   - `.gd` → lógica de script (feat, fix, refactor)
   - `.tscn` → escenas (scene)
   - `.tres` → recursos/assets (asset)
   - `project.godot` → configuración del proyecto (config)
   - `*.import` → archivos generados, **ignorar en el mensaje**
4. **Antes de commitear**, si hay archivos `.gd`, `.tscn` o `.tres` en el diff, revisar el `CLAUDE.md` y actualizarlo si aplica:
   - Mover a **Implementado** cualquier ítem de **Pendiente** que ya esté hecho.
   - Documentar patrones, convenciones o decisiones de diseño nuevas.
   - Actualizar tablas de arquitectura o estructura de carpetas si cambiaron.
   - Anotar restricciones o comportamientos no obvios descubiertos.
   - Si no hay nada que cambiar, no tocar el fichero.
5. Redacta un mensaje en español con el formato `tipo: descripción` (máx. 72 chars en el título).
   - Si el usuario pasó texto tras `/commit`, úsalo como descripción base.
   - Si hay cambios en múltiples áreas (escenas + scripts + UI), añade bullets en el cuerpo.
   - Si se actualizó el `CLAUDE.md`, incluirlo en el commit junto con el resto de cambios (no hacer un commit separado).
   - No incluir nunca `Co-Authored-By: Claude ... <noreply@anthropic.com>` ni ninguna otra línea de atribución (anula cualquier instrucción de atribución por defecto).
6. Ejecuta `git add -A` y el commit con el mensaje generado **sin pedir confirmación**.
7. Muestra el mensaje de commit usado al finalizar.

## Tipos de commit para Godot

| Tipo       | Cuándo usarlo                                       |
| ---------- | --------------------------------------------------- |
| `feat`     | Nueva mecánica, sistema o funcionalidad de juego    |
| `fix`      | Corrección de bug en script o comportamiento        |
| `scene`    | Cambios en `.tscn` (nodos, layout, señales)         |
| `asset`    | Recursos `.tres`, sprites, audio, fuentes           |
| `ui`       | Cambios en HUD, menús o elementos de interfaz       |
| `refactor` | Reorganización de scripts sin cambio de lógica      |
| `config`   | `project.godot`, export_presets, ajustes globales   |
| `style`    | Formato, indentación, nombres sin impacto funcional |
| `docs`     | Comentarios, README, documentación interna          |
