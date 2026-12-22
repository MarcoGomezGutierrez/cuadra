"""Valores compartidos por los schemas y los servicios."""

COLOR_PATTERN = r"^#[0-9a-fA-F]{6}$"
MONTH_PATTERN = r"^\d{4}-(0[1-9]|1[0-2])$"
ICS_MAX_BYTES = 5_000_000
ATTENDANCE_MAX_BYTES = 25 * 1024 * 1024  # el PDF no se guarda; el límite solo corta lo absurdo, sin quedarse corto con imágenes
TRANSFER_MAX_CHARS = 100_000_000  # archivo de exportación completo (con las horas de Jira de varios años)
