# Cuadra

Planificador personal de horas por proyecto a partir de los worklogs de Jira.
Vite + React + TypeScript · FastAPI · PostgreSQL · Docker, solo en local.

## Instalar

1. Ten Docker Desktop instalado.
2. Doble clic en `install.cmd`. Genera `.env`, construye los contenedores y crea el acceso directo **Cuadra** en el escritorio.
3. Crea tu contraseña y sigue el **Tutorial** de la aplicación.

Dirección: http://localhost:8737. Después de cambiar código, vuelve a ejecutar `install.cmd`.

## Cálculo

- **Jornada de un día** = jornada semanal (o la del periodo especial) menos festivos, vacaciones y ausencias.
- **Asignado** = suma de la jornada de cada día por el porcentaje vigente ese día.
- **Balance** = asignado menos imputado, desde la primera fase hasta el lunes de la semana en curso.
- **Recomendado** = asignado de la semana más el balance, limitado por el ajuste máximo por proyecto.
  El total no supera lo asignado salvo que permitas horas extra.
- **Colores**: rojo si superas lo asignado, verde si no, ámbar si vas muy por debajo.

Las fechas de los worklogs se interpretan en horario de Madrid.

## Seguridad

- El puerto solo escucha en `127.0.0.1`; la base de datos no se publica.
- Contraseña con Argon2, sesión en cookie `HttpOnly` y `SameSite=Strict`.
- El token de Jira y el enlace ICS se cifran con la clave de `.env`.
- La aplicación solo lee de Jira, nunca escribe.

Guarda `.env` junto con tus copias: sin esa clave no se pueden descifrar los secretos, y sin su contraseña
la base de datos existente no admite la conexión. No lo subas a ningún repositorio.

## Copias de seguridad

`backup.cmd` deja un volcado SQL en `backups\`.
No uses `docker compose down -v`: borra la base de datos.

## Desarrollo

```
cd backend  && pip install -r requirements-dev.txt && pytest   # los de API necesitan un PostgreSQL de pruebas
cd frontend && npm ci && npm run dev
```

`tests/test_api.py` **borra las tablas** de la base indicada en `DATABASE_URL`: usa una de pruebas.

## Limitaciones

- Sin conexión directa con la API de Sesame: las vacaciones se importan por calendario ICS o a mano.
- No lee las horas fichadas en Sesame.
- No hay migraciones: si cambia el modelo de datos habrá que añadirlas (Alembic).
