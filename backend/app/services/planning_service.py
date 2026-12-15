"""Une la base de datos con el motor de cálculo y prepara lo que pinta la interfaz."""
from collections import defaultdict
from datetime import date, timedelta
from math import ceil

from sqlalchemy.orm import Session

from app.exceptions import AppError
from app.models import Project
from app.repository import (
    attendance_repository,
    calendar_repository,
    project_repository,
    worklog_repository,
)
from app.repository import setting_repository as settings
from app.services import engine, sesame_check_engine
from app.utils.i18n import tr


def calendar(db: Session) -> engine.Calendar:
    return engine.Calendar(
        tuple(settings.read(db, "workday")["week_template"]),
        tuple((s.start_date, s.end_date, s.minutes_per_day) for s in calendar_repository.list_periods(db)),
        {d.day: d.fraction for d in calendar_repository.list_days_off(db)},
    )


class Snapshot:
    def __init__(self, db: Session):
        self.db = db
        self.cal = calendar(db)
        self.projects = project_repository.list_by_name(db)
        self.worklogs = worklog_repository.list_all(db)
        self.cfg = settings.read(db, "planning")
        self.last_sync = worklog_repository.last_sync(db)
        per_project: dict[int | None, dict[date, float]] = defaultdict(lambda: defaultdict(float))
        for w in self.worklogs:
            per_project[w.project_id][w.day] += w.seconds / 60
        self.data = {
            p.id: engine.ProjectData(
                p.id, [engine.PhaseSpan(ph.start_date, ph.end_date, ph.percent) for ph in p.phases],
                dict(per_project.get(p.id, {})))
            for p in self.projects
        }
        self.unassigned = dict(per_project.get(None, {}))

    def sync_info(self):
        s = self.last_sync
        return None if s is None else {"at": s.at.isoformat(), "ok": s.ok, "message": s.message}

    @staticmethod
    def tally(worklogs) -> list[dict]:
        """Horas por tarea (de más a menos) de unos worklogs."""
        totals: dict[tuple[str, str], float] = defaultdict(float)
        for w in worklogs:
            totals[(w.issue_key, w.issue_summary)] += w.seconds / 60
        return [{"key": k, "summary": s, "minutes": round(m)} for (k, s), m in sorted(totals.items(), key=lambda x: -x[1])]

    def other_breakdown(self, start: date, end: date) -> list[dict]:
        """Horas fuera de los proyectos: un bloque por proyecto de Jira, con el desglose de sus tareas."""
        groups: dict[tuple[str, str], list] = defaultdict(list)
        for w in self.worklogs:
            if w.project_id is None and start <= w.day <= end:
                groups[(w.jira_project_key, w.jira_project_name)].append(w)
        rows = [{"key": k, "name": n, "minutes": round(sum(w.seconds for w in ws) / 60), "issues": self.tally(ws)}
                for (k, n), ws in groups.items()]
        return sorted(rows, key=lambda r: -r["minutes"])

    def issues(self, start: date, end: date, project_id: int | None) -> list[dict]:
        return self.tally(w for w in self.worklogs if w.project_id == project_id and start <= w.day <= end)

    def sesame_check(self, per_day: dict[date, float], since: date, until: date) -> dict | None:
        """Jira frente a los fichajes validados de Sesame, día a día. None si no hay ningún mes validado en el rango."""
        sesame: dict[date, int] = {}
        for month in attendance_repository.list_months(self.db):
            if month.status != "validated":
                continue
            worked = {d.day: d for d in month.days}
            for day in engine.days(max(month.period_start, since), min(month.period_end, until)):
                row = worked.get(day)
                if row is None or not row.open:  # un día sin cerrar no tiene un total fiable
                    sesame[day] = row.worked_minutes if row is not None and row.kind == "none" else 0
        if not sesame:
            return None
        cfg = settings.read(self.db, "sesame_check")
        return {**sesame_check_engine.compare(sesame, per_day, cfg["adjustments"], cfg["threshold_minutes"]),
                "clockwork_url": cfg["clockwork_url"]}

    def workday_balance(self, today: date) -> dict | None:
        """Horas imputadas (todas, también las internas) frente a la jornada, del 1 de enero hasta ayer.

        Es informativo: no influye en las recomendaciones por proyecto.
        """
        if not self.worklogs:
            return None  # sin leer Jira parecería que se debe todo el año
        since, until = date(today.year, 1, 1), today - timedelta(days=1)
        per_day: dict[date, float] = defaultdict(float)
        for w in self.worklogs:
            if since <= w.day <= until:
                per_day[w.day] += w.seconds / 60

        adjustments = settings.read(self.db, "balance")["adjustments"]
        months, running, adjusted = [], 0.0, 0
        first = since
        while first <= until:
            following = (first + timedelta(days=32)).replace(day=1)
            last = min(following - timedelta(days=1), until)
            capacity = self.cal.capacity_between(first, last)
            done = sum(per_day.get(d, 0) for d in engine.days(first, last))
            month = first.strftime("%Y-%m")
            fix = adjustments.get(month, {})
            running += done - capacity + fix.get("minutes", 0)
            adjusted += fix.get("minutes", 0)
            months.append({"month": month, "capacity": round(capacity), "logged": round(done),
                           "difference": round(done - capacity), "adjustment": fix.get("minutes", 0),
                           "note": fix.get("note", ""), "balance": round(running)})
            first = following

        # Días en los que repartir la compensación: lo que queda de semana (hoy incluido) o, si no queda, la siguiente.
        sunday = engine.monday_of(today) + timedelta(days=6)
        remaining = [d for d in engine.days(today, sunday) if self.cal.capacity(d) > 0]
        next_week = not remaining
        if next_week:
            remaining = [d for d in engine.days(sunday + timedelta(days=1), sunday + timedelta(days=7))
                         if self.cal.capacity(d) > 0]
        return {
            "since": since.isoformat(), "until": until.isoformat(),
            "capacity": round(self.cal.capacity_between(since, until)), "logged": round(sum(per_day.values())),
            "balance": round(running), "adjustment": adjusted, "months": months,
            "days_left": len(remaining), "next_week": next_week,
            "per_day": round(-running / len(remaining)) if remaining else None,
            "sesame": self.sesame_check(per_day, since, until),
        }

    def week(self, ref: date, today: date) -> dict:
        start = engine.monday_of(ref)
        end = start + timedelta(days=6)
        current = engine.monday_of(today)
        # En semanas pasadas todo está transcurrido; en la actual, hasta ayer.
        elapsed_end = end if start < current else today - timedelta(days=1)
        under = self.cfg["under_pct"]
        # En semanas pasadas se muestran también los proyectos que después se han finalizado.
        active = [p for p in self.projects if p.active or (start < current and (
            engine.logged(self.data[p.id], start, end) or engine.target(self.data[p.id], self.cal, start, end)))]
        data = [self.data[p.id] for p in active]
        recs = engine.recommend_week(data, self.cal, start, self.cfg["max_shift_pct"],
                                     self.cfg["max_extra_minutes"], debt_until=current)
        plan = engine.today_plan(recs, data, self.cal, today) if start == current else {}

        shift = sum(r.base for r in recs) * self.cfg["max_shift_pct"] / 100
        rows = []
        for project, pdata, rec in zip(active, data, recs):
            done = engine.logged(pdata, start, end)
            full = engine.target(pdata, self.cal, start, end)
            if full <= 0 and done <= 0 and abs(rec.debt) < 1:
                continue
            elapsed = engine.target(pdata, self.cal, start, elapsed_end) if elapsed_end >= start else 0
            rows.append({
                "id": project.id, "name": project.name, "color": project.color,
                "percent": round(full / self.cal.capacity_between(start, end) * 100, 1)
                           if self.cal.capacity_between(start, end) else 0,
                "target": round(full), "logged": round(done), "recommended": round(rec.recommended),
                "remaining": round(max(0, rec.recommended - done)),
                "today": round(plan.get(project.id, 0)),
                "logged_today": round(pdata.logged.get(today, 0)),
                "status": engine.status_for(done, full, elapsed, under),
                "debt": round(rec.debt),
                "weeks_left": None if rec.weeks_left is None else round(rec.weeks_left, 1),
                "needed_per_week": None if rec.needed_per_week is None else round(rec.needed_per_week),
                "residual": None if rec.residual_at_end is None else round(rec.residual_at_end),
                "outlook": rec.outlook,
                "weeks_to_balance": ceil(abs(rec.debt) / shift) if shift > 0 else None,
                "issues": self.issues(start, end, project.id),
            })

        shown = {p.id for p in active}
        hidden = [{"key": f"cuadra-{p.id}", "name": f"{p.name} " + tr("(finalizado)", "(finished)"),
                   "minutes": round(engine.logged(self.data[p.id], start, end)), "issues": self.issues(start, end, p.id)}
                  for p in self.projects if p.id not in shown and engine.logged(self.data[p.id], start, end)]
        others = self.other_breakdown(start, end) + hidden
        total = sum(w.seconds / 60 for w in self.worklogs if start <= w.day <= end)
        day_rows = []
        for d in engine.days(start, start + timedelta(days=4)):
            day_rows.append({"date": d.isoformat(), "capacity": round(self.cal.capacity(d)),
                             "logged": round(sum(w.seconds / 60 for w in self.worklogs if w.day == d))})
        capacity = self.cal.capacity_between(start, end)
        capacity_elapsed = self.cal.capacity_between(start, elapsed_end) if elapsed_end >= start else 0
        logged_elapsed = sum(w.seconds / 60 for w in self.worklogs if start <= w.day <= elapsed_end)
        return {
            "start": start.isoformat(), "end": end.isoformat(), "today": today.isoformat(),
            "is_current": start == current,
            "kpis": {
                "capacity": round(capacity), "logged": round(total),
                "recommended": round(sum(r["recommended"] for r in rows)),
                "other": sum(o["minutes"] for o in others),
                "remaining": round(max(0, capacity - total)),
                "missing_elapsed": round(max(0, capacity_elapsed - logged_elapsed)),
                "balance": round(sum(r["debt"] for r in rows)),
                "today_capacity": round(self.cal.capacity(today)),
                "today_logged": round(sum(w.seconds / 60 for w in self.worklogs if w.day == today)),
            },
            "projects": rows,
            "other": others,
            "days": day_rows,
            # Los siete días con su jornada y lo imputado, para explicar de dónde salen los KPIs.
            "calendar": [{"date": d.isoformat(), "capacity": round(self.cal.capacity(d)),
                          "logged": round(sum(w.seconds / 60 for w in self.worklogs if w.day == d)),
                          "elapsed": d <= elapsed_end}
                         for d in engine.days(start, end)],
            "workday_balance": self.workday_balance(today),
            "last_sync": self.sync_info(),
        }

    def report(self, start: date, end: date, today: date) -> dict:
        under = self.cfg["under_pct"]
        rows = []
        for p in self.projects:
            pdata = self.data[p.id]
            done = engine.logged(pdata, start, end)
            full = engine.target(pdata, self.cal, start, end)
            if full <= 0 and done <= 0:
                continue
            until = min(end, today - timedelta(days=1))
            elapsed = engine.target(pdata, self.cal, start, until) if until >= start else 0
            rows.append({"id": p.id, "name": p.name, "color": p.color, "active": p.active, "target": round(full),
                         "target_to_date": round(elapsed), "logged": round(done),
                         "status": engine.status_for(done, full, elapsed, under)})
        weeks = []
        monday = engine.monday_of(start)
        while monday <= end:
            a, b = max(monday, start), min(monday + timedelta(days=6), end)
            weeks.append({
                "start": monday.isoformat(), "capacity": round(self.cal.capacity_between(a, b)),
                "assigned": round(sum(engine.target(d, self.cal, a, b) for d in self.data.values())),
                "logged": round(sum(w.seconds / 60 for w in self.worklogs if a <= w.day <= b)),
            })
            monday += timedelta(days=7)
        return {
            "start": start.isoformat(), "end": end.isoformat(),
            "capacity": round(self.cal.capacity_between(start, end)),
            "logged": round(sum(w.seconds / 60 for w in self.worklogs if start <= w.day <= end)),
            "projects": rows, "other": self.other_breakdown(start, end), "weeks": weeks,
        }

    def history(self, project: Project, today: date) -> dict:
        pdata = self.data[project.id]
        phases = []
        for ph in project.phases:
            last = ph.end_date or today
            single = engine.ProjectData(project.id, [engine.PhaseSpan(ph.start_date, ph.end_date, ph.percent)], pdata.logged)
            phases.append({"start": ph.start_date.isoformat(), "end": ph.end_date and ph.end_date.isoformat(),
                           "percent": ph.percent,
                           "target": round(engine.target(single, self.cal, ph.start_date, last)) if last >= ph.start_date else 0,
                           "logged": round(engine.logged(pdata, ph.start_date, last))})
        months = []
        first = min([d for d in [pdata.start, min(pdata.logged, default=None)] if d], default=None)
        last = max([d for d in [max(pdata.logged, default=None), min(pdata.end or today, today)] if d], default=None)
        cursor = first.replace(day=1) if first else None
        while cursor and last and cursor <= last:
            following = (cursor + timedelta(days=32)).replace(day=1)
            end = following - timedelta(days=1)
            months.append({"month": cursor.strftime("%Y-%m"),
                           "target": round(engine.target(pdata, self.cal, cursor, min(end, today))),
                           "logged": round(engine.logged(pdata, cursor, end))})
            cursor = following
        return {"id": project.id, "name": project.name, "color": project.color, "active": project.active,
                "total_logged": round(sum(pdata.logged.values())), "phases": phases, "months": months}


def week(db: Session, day: date | None, today: date) -> dict:
    return Snapshot(db).week(day or today, today)


def report(db: Session, start: date, end: date, today: date) -> dict:
    if end < start or end - start > timedelta(days=400):
        raise AppError(422, tr("Rango de fechas no válido", "Invalid date range"))
    return Snapshot(db).report(start, end, today)
