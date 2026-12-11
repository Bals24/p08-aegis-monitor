import httpx
from datetime import UTC, datetime
from fastapi import APIRouter, Request

from app.ai.diagnostic import get_root_cause_analysis
from app.probes.monitor import get_site_by_url
from app.notifications.email import send_alert_email

router = APIRouter(prefix="/api/alerts", tags=["alerts"])
INCIDENT_HISTORY = []


@router.get("/history")
async def get_history():
    return INCIDENT_HISTORY[-50:]


@router.post("/webhook")
async def receive_prometheus_alert(request: Request):
    data = await request.json()
    for alert in data.get("alerts", []):
        if alert.get("status") == "firing":
            labels = alert.get("labels", {})
            annotations = alert.get("annotations", {})

            site_url = labels.get("url", "Unknown")
            site_name = labels.get("name", site_url)
            summary = annotations.get("summary", "No description")

            # 1. Diagnostic IA
            diagnosis = await get_root_cause_analysis(site_name, summary, None)

            # 2. Récupérer le propriétaire du site
            site_state = get_site_by_url(site_url)
            owner_email = site_state.owner_email if site_state else None

            # 3. Historique
            INCIDENT_HISTORY.append({
                "time": datetime.now(UTC).isoformat(),
                "status": "firing",
                "alert": labels.get("alertname", "Unknown"),
                "target": site_url,
                "summary": summary,
                "diagnosis": diagnosis,
            })

            # 4. ENVOI DU MAIL AU PROPRIÉTAIRE (quel qu'il soit)
            if owner_email:
                await send_alert_email(
                    user_email=owner_email,
                    site_name=site_name,
                    site_url=site_url,
                    error_msg=summary,
                    diagnosis=diagnosis,
                )
                print(f"📧 Alerte email envoyée à {owner_email} pour {site_name}")

    return {"status": "processed"}