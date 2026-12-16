"""Cálculo puro (sin base de datos) de la comparación entre lo fichado en Sesame y lo imputado en Jira.

Es un cálculo aparte del balance de jornada: aquí el punto de referencia es lo que realmente se trabajó (los fichajes
validados), no la jornada teórica. Reglas en docs/attendance-import.md.
"""
from collections import defaultdict
from datetime import date


def compare(sesame: dict[date, int], jira: dict[date, float], adjustments: dict[str, dict], threshold: int) -> dict:
    """sesame: minutos fichados por día (solo los días cubiertos por un mes validado). jira: minutos imputados por día.

    La diferencia es Jira menos Sesame: negativa = faltan horas por imputar en Jira. Un día es un desajuste cuando
    la diferencia supera el umbral (en minutos) en cualquiera de los dos sentidos.
    """
    per_month: dict[str, dict] = defaultdict(lambda: {"sesame": 0, "jira": 0})
    mismatches = []
    for day in sorted(sesame):
        worked, logged = sesame[day], round(jira.get(day, 0))
        month = per_month[day.strftime("%Y-%m")]
        month["sesame"] += worked
        month["jira"] += logged
        if abs(logged - worked) > threshold:
            mismatches.append({"date": day, "sesame": worked, "jira": logged, "difference": logged - worked})

    months, running, adjusted = [], 0, 0
    for key in sorted(per_month):
        fix = adjustments.get(key, {})
        difference = per_month[key]["jira"] - per_month[key]["sesame"]
        running += difference + fix.get("minutes", 0)
        adjusted += fix.get("minutes", 0)
        months.append({"month": key, **per_month[key], "difference": difference, "adjustment": fix.get("minutes", 0),
                       "note": fix.get("note", ""), "balance": running})
    return {
        "sesame": sum(m["sesame"] for m in months), "jira": sum(m["jira"] for m in months),
        "adjustment": adjusted, "balance": running, "threshold": threshold,
        "months": months, "mismatches": sorted(mismatches, key=lambda m: m["date"], reverse=True),
    }
