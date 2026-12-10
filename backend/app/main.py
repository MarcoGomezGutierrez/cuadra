import pathlib
import threading
from contextlib import asynccontextmanager
from datetime import date, datetime, timedelta
from typing import Literal
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, FastAPI, HTTPException, Path, Request, Response
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel, Field, model_validator
from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from starlette.middleware.trustedhost import TrustedHostMiddleware

from . import i18n, ics, jira, migrations, planning, security, settings_store
from .i18n import tr
from .config import env
from .db import engine, get_db
from .models import DayOff, Phase, Project, Source, SpecialPeriod, User, Worklog

COLOR = r"^#[0-9a-fA-F]{6}$"


def today() -> date:
    return datetime.now(ZoneInfo(env().timezone)).date()


# ---------- esquemas ----------
class PasswordIn(BaseModel):
    password: str = Field(min_length=8, max_length=200)


class PasswordChange(BaseModel):
    current: str
    new: str = Field(min_length=8, max_length=200)


class SourceIn(BaseModel):
    kind: Literal["project", "board", "epic", "issue", "jql"]
    value: str = Field(min_length=1, max_length=500)


class PhaseIn(BaseModel):
    start_date: date
    end_date: date | None = None
    percent: float = Field(gt=0, le=100)

    @model_validator(mode="after")
    def ordered(self):
        if self.end_date and self.end_date < self.start_date:
            raise ValueError(tr("La fecha de fin es anterior a la de inicio", "The end date is before the start date"))
        if self.start_date.year < 2015 or (self.end_date and self.end_date.year > 2100):
            raise ValueError(tr("Fecha fuera de rango", "Date out of range"))
        return self


class ProjectIn(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    color: str = Field(pattern=COLOR)
    active: bool = True
    sources: list[SourceIn] = []
    phases: list[PhaseIn] = []

    @model_validator(mode="after")
    def no_overlap(self):
        ordered = sorted(self.phases, key=lambda p: p.start_date)
        for previous, following in zip(ordered, ordered[1:]):
            if previous.end_date is None or previous.end_date >= following.start_date:
                raise ValueError(tr("Las fases de un proyecto no pueden solaparse: cierra la anterior antes de abrir otra", "A project's phases cannot overlap: close the previous one before opening another"))
        return self


class Workday(BaseModel):
    week_template: list[int] = Field(min_length=5, max_length=5)

    @model_validator(mode="after")
    def in_range(self):
        if any(not 0 <= m <= 960 for m in self.week_template):
            raise ValueError(tr("Cada día debe estar entre 0 y 16 horas", "Each day must be between 0 and 16 hours"))
        return self


class Planning(BaseModel):
    under_pct: int = Field(ge=0, le=100)
    max_shift_pct: int = Field(ge=0, le=100)
    max_extra_minutes: int = Field(ge=0, le=1200)


class Preferences(BaseModel):
    theme: Literal["light", "dark"]
    accent: str = Field(pattern=COLOR)
    sidebar: str = Field(pattern=COLOR)
    language: Literal["", "es", "en"] = ""  # vacío = el del navegador


class BalanceAdjustment(BaseModel):
    minutes: int = Field(ge=-20000, le=20000)  # 0 = quitar el ajuste
    note: str = Field(default="", max_length=200)


class JiraIn(BaseModel):
    base_url: str
    email: str = Field(min_length=3, max_length=200)
    token: str = Field(default="", max_length=1000)  # vacío = conservar el guardado


class PeriodIn(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    start_date: date
    end_date: date
    minutes_per_day: int = Field(ge=0, le=960)

    @model_validator(mode="after")
    def ordered(self):
        if self.end_date < self.start_date or (self.end_date - self.start_date).days > 370:
            raise ValueError(tr("Rango de fechas no válido", "Invalid date range"))
        return self


class DaysOffIn(BaseModel):
    start_date: date
    end_date: date
    kind: Literal["holiday", "vacation", "absence"]
    name: str = Field(default="", max_length=120)
    fraction: Literal[0.5, 1.0] = 1.0

    @model_validator(mode="after")
    def ordered(self):
        if self.end_date < self.start_date or (self.end_date - self.start_date).days > 370:
            raise ValueError(tr("Rango de fechas no válido", "Invalid date range"))
        return self


class CalendarImport(BaseModel):
    url: str = Field(default="", max_length=2000)
    content: str = Field(default="", max_length=ics.MAX_BYTES)
    keywords: list[str] = Field(min_length=1, max_length=20)


# ---------- aplicación ----------
@asynccontextmanager
async def lifespan(_: FastAPI):
    migrations.prepare(engine)
    yield


app = FastAPI(title="Cuadra", docs_url=None, redoc_url=None, openapi_url=None, lifespan=lifespan)
app.add_middleware(TrustedHostMiddleware, allowed_hosts=env().allowed_hosts.split(","))


@app.middleware("http")
async def require_app_header(request: Request, call_next):
    i18n.use(request.headers.get("x-lang"))
    # Un formulario de otra web no puede añadir esta cabecera: protege frente a CSRF.
    if request.method not in ("GET", "HEAD", "OPTIONS") and request.headers.get("x-cuadra") != "1":
        return JSONResponse({"detail": tr("Petición no permitida", "Request not allowed")}, status_code=403)
    response = await call_next(request)
    response.headers["Cache-Control"] = "no-store"
    response.headers["Content-Security-Policy"] = "default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; frame-ancestors 'none'"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "no-referrer"
    return response


public = APIRouter(prefix="/api")
private = APIRouter(prefix="/api", dependencies=[Depends(security.current_user)])
sync_lock = threading.Lock()


@public.get("/health")
def health():
    return {"ok": True, "schema": migrations.latest()}  # el lanzador lo usa para reconocer esta versión


@public.get("/auth/state")
def auth_state(request: Request, db: Session = Depends(get_db)):
    configured = db.scalars(select(User)).first() is not None
    try:
        security.current_user(db, request.cookies.get(security.COOKIE))
        logged_in = True
    except HTTPException:
        logged_in = False
    return {"configured": configured, "logged_in": logged_in}


@public.post("/auth/setup")
def setup(body: PasswordIn, response: Response, db: Session = Depends(get_db)):
    if db.scalars(select(User)).first():
        raise HTTPException(409, tr("La aplicación ya tiene contraseña", "The app already has a password"))
    user = User(id=1, password_hash=security.hash_password(body.password))
    db.add(user)
    db.commit()
    security.start_session(response, user)
    return {"ok": True}


@public.post("/auth/login")
def login(body: PasswordIn, response: Response, db: Session = Depends(get_db)):
    user = db.scalars(select(User)).first()
    if not user or not security.check_password(body.password, user.password_hash):
        raise HTTPException(401, tr("Contraseña incorrecta", "Wrong password"))
    security.start_session(response, user)
    return {"ok": True}


@public.post("/auth/logout")
def logout(response: Response):
    response.delete_cookie(security.COOKIE, path="/api")
    return {"ok": True}


@private.post("/auth/password")
def change_password(body: PasswordChange, response: Response, db: Session = Depends(get_db),
                    user: User = Depends(security.current_user)):
    if not security.check_password(body.current, user.password_hash):
        raise HTTPException(400, tr("La contraseña actual no es correcta", "The current password is not correct"))
    user.password_hash = security.hash_password(body.new)
    user.session_version += 1
    db.commit()
    security.start_session(response, user)
    return {"ok": True}


# ---------- proyectos ----------
def project_out(p: Project) -> dict:
    return {"id": p.id, "name": p.name, "color": p.color, "active": p.active,
            "sources": [{"kind": s.kind, "value": s.value} for s in p.sources],
            "phases": [{"start_date": f.start_date.isoformat(), "end_date": f.end_date and f.end_date.isoformat(),
                        "percent": f.percent} for f in p.phases]}


def save_project(db: Session, project: Project, body: ProjectIn) -> dict:
    sources = {(s.kind, jira.parse_source(s.kind, s.value)) for s in body.sources}
    for kind, value in sources:
        clash = db.scalars(select(Source).where(Source.kind == kind, Source.value == value)).first()
        if clash and clash.project_id != project.id:
            raise HTTPException(409, tr(f"El origen {kind} '{value}' ya está en otro proyecto", f"The {kind} source '{value}' already belongs to another project"))
    project.name, project.color, project.active = body.name.strip(), body.color, body.active
    project.sources.clear()
    project.phases.clear()
    db.add(project)
    try:
        db.flush()
        project.sources.extend(Source(kind=k, value=v) for k, v in sorted(sources))
        project.phases.extend(Phase(**f.model_dump()) for f in body.phases)
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(409, tr("Ya existe un proyecto con ese nombre", "A project with that name already exists")) from exc
    db.refresh(project)
    return project_out(project)


def find_project(db: Session, project_id: int) -> Project:
    project = db.get(Project, project_id)
    if not project:
        raise HTTPException(404, tr("Proyecto no encontrado", "Project not found"))
    return project


@private.get("/projects")
def list_projects(db: Session = Depends(get_db)):
    return [project_out(p) for p in db.scalars(select(Project).order_by(Project.name))]


@private.post("/projects")
def create_project(body: ProjectIn, db: Session = Depends(get_db)):
    return save_project(db, Project(), body)


@private.put("/projects/{project_id}")
def update_project(project_id: int, body: ProjectIn, db: Session = Depends(get_db)):
    return save_project(db, find_project(db, project_id), body)


@private.delete("/projects/{project_id}")
def delete_project(project_id: int, db: Session = Depends(get_db)):
    project = find_project(db, project_id)
    for log in db.scalars(select(Worklog).where(Worklog.project_id == project_id)):
        log.project_id = None
    db.delete(project)
    db.commit()
    return {"ok": True}


@private.get("/projects/{project_id}/history")
def project_history(project_id: int, db: Session = Depends(get_db)):
    project = find_project(db, project_id)
    return planning.Snapshot(db).history(project, today())


# ---------- planificación ----------
@private.get("/planning/week")
def week(day: date | None = None, db: Session = Depends(get_db)):
    now = today()
    return planning.Snapshot(db).week(day or now, now)


@private.get("/planning/report")
def report(start: date, end: date, db: Session = Depends(get_db)):
    if end < start or end - start > timedelta(days=400):
        raise HTTPException(422, tr("Rango de fechas no válido", "Invalid date range"))
    return planning.Snapshot(db).report(start, end, today())


@private.put("/planning/balance-adjustments/{month}")
def put_balance_adjustment(body: BalanceAdjustment, month: str = Path(pattern=r"^\d{4}-(0[1-9]|1[0-2])$"),
                           db: Session = Depends(get_db)):
    """Corrige el balance de jornada de un mes (horas mal imputadas que ya no se pueden cambiar en Jira)."""
    adjustments = dict(settings_store.read(db, "balance")["adjustments"])
    if body.minutes:
        adjustments[month] = {"minutes": body.minutes, "note": body.note.strip()}
    else:
        adjustments.pop(month, None)
    settings_store.write(db, "balance", {"adjustments": adjustments})
    return {"ok": True}


@private.post("/sync")
def run_sync(db: Session = Depends(get_db)):
    if not sync_lock.acquire(blocking=False):
        raise HTTPException(409, tr("Ya hay una sincronización en curso", "A sync is already running"))
    try:
        return {"message": jira.sync(db, jira.client(db), today())}
    finally:
        sync_lock.release()


# ---------- configuración ----------
def settings_out(db: Session) -> dict:
    j = settings_store.read(db, "jira")
    c = settings_store.read(db, "calendar")
    return {
        "workday": settings_store.read(db, "workday"),
        "planning": settings_store.read(db, "planning"),
        "preferences": settings_store.read(db, "preferences"),
        "jira": {"base_url": j["base_url"], "email": j["email"], "has_token": bool(j["token"]),
                 "account_name": j["account_name"]},
        "calendar": {"has_url": bool(c["url"]), "keywords": c["keywords"]},
    }


@private.get("/settings")
def get_settings(db: Session = Depends(get_db)):
    return settings_out(db)


@private.put("/settings/workday")
def put_workday(body: Workday, db: Session = Depends(get_db)):
    settings_store.write(db, "workday", body.model_dump())
    return settings_out(db)


@private.put("/settings/planning")
def put_planning(body: Planning, db: Session = Depends(get_db)):
    settings_store.write(db, "planning", body.model_dump())
    return settings_out(db)


@private.put("/settings/preferences")
def put_preferences(body: Preferences, db: Session = Depends(get_db)):
    settings_store.write(db, "preferences", body.model_dump())
    return settings_out(db)


@private.put("/settings/jira")
def put_jira(body: JiraIn, db: Session = Depends(get_db)):
    current = settings_store.read(db, "jira")
    base_url = body.base_url.strip().rstrip("/")
    # Si cambia el sitio o el email hay que escribir el token otra vez: nunca se reenvía a otro destino.
    same = base_url == current["base_url"] and body.email.strip() == current["email"]
    token = body.token.strip() or (security.decrypt(current["token"]) if current["token"] and same else "")
    if not token:
        raise HTTPException(422, tr("Introduce el API token", "Enter the API token"))
    me = jira.Jira(base_url, body.email.strip(), token).myself()
    settings_store.write(db, "jira", {"base_url": base_url, "email": body.email.strip(),
                                      "token": security.encrypt(token), "account_id": me["accountId"],
                                      "account_name": me.get("displayName", "")})
    return settings_out(db)


# ---------- calendario laboral ----------
@private.get("/calendar")
def get_calendar(db: Session = Depends(get_db)):
    return {
        "periods": [{"id": s.id, "name": s.name, "start_date": s.start_date.isoformat(),
                     "end_date": s.end_date.isoformat(), "minutes_per_day": s.minutes_per_day}
                    for s in db.scalars(select(SpecialPeriod).order_by(SpecialPeriod.start_date))],
        "days_off": [{"id": d.id, "day": d.day.isoformat(), "kind": d.kind, "name": d.name,
                      "fraction": d.fraction, "origin": d.origin}
                     for d in db.scalars(select(DayOff).order_by(DayOff.day))],
    }


@private.post("/calendar/periods")
def add_period(body: PeriodIn, db: Session = Depends(get_db)):
    overlap = db.scalars(select(SpecialPeriod).where(SpecialPeriod.start_date <= body.end_date,
                                                     SpecialPeriod.end_date >= body.start_date)).first()
    if overlap:
        raise HTTPException(409, tr(f"Se solapa con el periodo '{overlap.name}'", f"It overlaps with the period '{overlap.name}'"))
    db.add(SpecialPeriod(**body.model_dump()))
    db.commit()
    return get_calendar(db)


@private.delete("/calendar/periods/{period_id}")
def delete_period(period_id: int, db: Session = Depends(get_db)):
    db.execute(delete(SpecialPeriod).where(SpecialPeriod.id == period_id))
    db.commit()
    return get_calendar(db)


@private.post("/calendar/days-off")
def add_days_off(body: DaysOffIn, db: Session = Depends(get_db)):
    day = body.start_date
    while day <= body.end_date:
        if day.weekday() < 5:
            row = db.scalars(select(DayOff).where(DayOff.day == day)).first() or DayOff(day=day)
            row.kind, row.name, row.fraction, row.origin = body.kind, body.name, body.fraction, "manual"
            db.add(row)
        day += timedelta(days=1)
    db.commit()
    return get_calendar(db)


@private.delete("/calendar/days-off/{day_id}")
def delete_day_off(day_id: int, db: Session = Depends(get_db)):
    db.execute(delete(DayOff).where(DayOff.id == day_id))
    db.commit()
    return get_calendar(db)


@private.post("/calendar/import")
def import_calendar(body: CalendarImport, db: Session = Depends(get_db)):
    stored = settings_store.read(db, "calendar")["url"]
    url = body.url.strip() or (security.decrypt(stored) if stored and not body.content else "")
    if not url and not body.content:
        raise HTTPException(422, tr("Indica un enlace ICS o sube un fichero .ics", "Provide an ICS link or upload an .ics file"))
    found = ics.days_off(body.content or ics.download(url), body.keywords)
    # Sustituye lo importado antes; lo introducido a mano manda.
    db.execute(delete(DayOff).where(DayOff.origin == "calendar"))
    manual = set(db.scalars(select(DayOff.day)))
    added = 0
    for day, (kind, name) in found.items():
        if day.weekday() < 5 and day not in manual:
            db.add(DayOff(day=day, kind=kind, name=name, origin="calendar"))
            added += 1
    db.commit()
    changes: dict = {"keywords": body.keywords}
    if url and not body.content:
        changes["url"] = security.encrypt(ics.check_url(url))
    settings_store.write(db, "calendar", changes)
    return {"imported": added, **get_calendar(db)}


app.include_router(public)
app.include_router(private)


# ---------- web compilada ----------
def mount_web(application: FastAPI, directory: str) -> None:
    web = pathlib.Path(directory).resolve()

    @application.get("/{path:path}", include_in_schema=False)
    def web_file(path: str):
        if path == "api" or path.startswith("api/"):
            raise HTTPException(404, "Not found")
        file = (web / path).resolve()
        if path and file.is_file() and web in file.parents:
            return FileResponse(file)
        return FileResponse(web / "index.html")  # las rutas de la web las resuelve React


# En la app instalada la sirve esta misma aplicación; en desarrollo la sirve Vite y WEB_DIR queda vacío.
if env().web_dir:
    mount_web(app, env().web_dir)
