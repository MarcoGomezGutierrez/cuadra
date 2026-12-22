"""Qué filas del archivo se añaden a lo que ya hay. Cálculo puro: sin base de datos."""
from dataclasses import dataclass, field

HANDLED = ("settings", "projects", "sources", "phases", "special_periods", "days_off", "telework_phases", "attendance_labels",
           "attendance_months", "attendance_days", "attendance_segments", "worklogs", "sync_log")


@dataclass
class Plan:
    rows: dict[str, list[dict]] = field(default_factory=lambda: {name: [] for name in HANDLED})
    skipped: dict[str, int] = field(default_factory=lambda: {name: 0 for name in HANDLED})


def plan(data: dict[str, list[dict]], current: dict[str, list[dict]], copy_log: bool) -> Plan:
    """Fusiona el archivo con lo actual sin pisar nada: lo que ya existe se queda como está y solo se añade lo nuevo.
    Con la base vacía (al reemplazar) todo es nuevo. Los identificadores se renumeran y las referencias los siguen."""
    result = Plan()
    file = {name: data.get(name, []) for name in HANDLED}
    have = {name: current.get(name, []) for name in HANDLED}
    last = {name: max((row["id"] for row in have[name]), default=0) for name in ("projects", "sources", "phases", "special_periods", "days_off", "telework_phases",
                                                                                "attendance_labels", "attendance_months", "attendance_days", "attendance_segments", "sync_log")}

    def new_id(table: str) -> int:
        last[table] += 1
        return last[table]

    def add(table: str, row: dict, **changes) -> dict:
        added = {**row, **changes}
        result.rows[table].append(added)
        return added

    def fresh(table: str, key) -> list[dict]:
        """Las filas del archivo cuya clave no existe ya (ni se ha añadido antes en este mismo archivo)."""
        known = {key(row) for row in have[table]}
        new = []
        for row in file[table]:
            if key(row) in known:
                result.skipped[table] += 1
            else:
                known.add(key(row))
                new.append(row)
        return new

    for row in fresh("settings", lambda r: r["key"]):
        add("settings", row)

    projects = {row["name"]: row["id"] for row in have["projects"]}
    project_ids: dict[int, int] = {}
    created: set[int] = set()
    for row in file["projects"]:
        if row["name"] in projects:
            project_ids[row["id"]] = projects[row["name"]]
            result.skipped["projects"] += 1
        else:
            project_ids[row["id"]] = projects[row["name"]] = new_id("projects")
            created.add(row["id"])
            add("projects", row, id=project_ids[row["id"]])

    used = {(row["kind"], row["value"]) for row in have["sources"]}
    for row in file["sources"]:
        key = (row["kind"], row["value"])
        if row["project_id"] not in created or key in used:
            result.skipped["sources"] += 1
            continue
        used.add(key)
        add("sources", row, id=new_id("sources"), project_id=project_ids[row["project_id"]])
    for row in file["phases"]:
        if row["project_id"] in created:
            add("phases", row, id=new_id("phases"), project_id=project_ids[row["project_id"]])
        else:
            result.skipped["phases"] += 1

    for table, key in (("special_periods", lambda r: (r["name"], r["start_date"], r["end_date"])), ("days_off", lambda r: r["day"]),
                       ("telework_phases", lambda r: r["start_date"]), ("attendance_labels", lambda r: (r["provider"], r["label"]))):
        for row in fresh(table, key):
            add(table, row, id=new_id(table))

    months = {(row["provider"], row["month"], row["status"]): row["id"] for row in have["attendance_months"]}
    month_ids: dict[int, int] = {}
    for row in file["attendance_months"]:
        key = (row["provider"], row["month"], row["status"])
        if key in months:
            result.skipped["attendance_months"] += 1
            continue
        months[key] = month_ids[row["id"]] = new_id("attendance_months")
        add("attendance_months", row, id=month_ids[row["id"]])
    day_ids: dict[int, int] = {}
    for row in file["attendance_days"]:
        if row["month_id"] in month_ids:
            day_ids[row["id"]] = new_id("attendance_days")
            add("attendance_days", row, id=day_ids[row["id"]], month_id=month_ids[row["month_id"]])
        else:
            result.skipped["attendance_days"] += 1
    for row in file["attendance_segments"]:
        if row["day_id"] in day_ids:
            add("attendance_segments", row, id=new_id("attendance_segments"), day_id=day_ids[row["day_id"]])
        else:
            result.skipped["attendance_segments"] += 1

    for row in fresh("worklogs", lambda r: r["id"]):
        add("worklogs", row, project_id=project_ids.get(row.get("project_id")))

    for row in file["sync_log"]:
        if copy_log and not have["sync_log"]:
            add("sync_log", row, id=new_id("sync_log"))
        else:
            result.skipped["sync_log"] += 1
    return result
