"""Controladores HTTP. Cada fichero expone routers; aquí se listan para que main.py los registre.

Un controlador nuevo se añade en este fichero, no en main.py.
"""
from fastapi import APIRouter

from app.controllers import (
    attendance_controller,
    auth_controller,
    calendar_controller,
    health_controller,
    planning_controller,
    project_controller,
    settings_controller,
    telework_controller,
    transfer_controller,
    update_controller,
)

routers: list[APIRouter] = [
    health_controller.router,
    auth_controller.public,
    auth_controller.private,
    project_controller.router,
    planning_controller.router,
    settings_controller.router,
    calendar_controller.router,
    attendance_controller.router,
    telework_controller.router,
    transfer_controller.router,
    update_controller.router,
]
