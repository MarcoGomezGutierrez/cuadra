"""Un fichero por agregado. Importar aquí cada modelo nuevo: así quedan registrados en Base.metadata."""
from app.models.calendar import DayOff, SpecialPeriod
from app.models.project import Phase, Project, Source
from app.models.setting import Setting
from app.models.user import User
from app.models.worklog import SyncLog, Worklog

__all__ = ["DayOff", "Phase", "Project", "Setting", "Source", "SpecialPeriod", "SyncLog", "User", "Worklog"]
