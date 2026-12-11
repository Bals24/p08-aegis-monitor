import asyncio
import logging
from datetime import UTC, datetime

import httpx
from prometheus_client import Counter, Gauge
from sqlalchemy.orm import Session

from app.database.models import MonitoredSite
from app.database.session import SessionLocal

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("aegis.probes")

AEGIS_SITE_UP = Gauge(
    "aegis_site_up", "1 si le site fonctionne, 0 sinon", ["url", "name"]
)
AEGIS_RESPONSE_TIME_SECONDS = Gauge(
    "aegis_response_time_seconds", "Temps de réponse", ["url", "name"]
)
AEGIS_PROBE_TOTAL = Counter("aegis_probe_total", "Total sondes", ["url", "name"])
AEGIS_PROBE_FAILURES_TOTAL = Counter(
    "aegis_probe_failures_total", "Total échecs", ["url", "name"]
)
AEGIS_MONITORING_SITES_TOTAL = Gauge("aegis_monitoring_sites_total", "Nombre de sites")


class SiteState:
    def __init__(
        self,
        url: str,
        name: str,
        owner_email: str = "",
        owner_username: str = "",
        method: str = "GET",
        expected_keyword: str = "",
    ):
        self.url = url
        self.name = name
        self.owner_email = owner_email
        self.owner_username = owner_username
        self.method = method
        self.expected_keyword = expected_keyword
        self.status = "UNKNOWN"
        self.http_status: int | None = None
        self.response_time_ms: float | None = None
        self.error: str | None = None
        self.consecutive_failures = 0
        self.last_checked_at: str | None = None
        self.diagnosis: str | None = None


TARGETS: list[SiteState] = []

HEADERS = {"User-Agent": "AegisMonitor/1.0"}


def load_sites_from_db() -> None:
    """Charge les sites depuis la BDD au démarrage."""
    db: Session = SessionLocal()
    try:
        sites = db.query(MonitoredSite).all()
        for site in sites:
            TARGETS.append(
                SiteState(
                    url=site.url,
                    name=site.name,
                    owner_email=site.owner_email,
                    owner_username=(
                        site.owner_username if hasattr(site, "owner_username") else ""
                    ),
                )
            )
        logger.info(f"📦 {len(TARGETS)} sites chargés depuis la BDD")
    except Exception as e:  # noqa: BLE001
        logger.error(f"❌ Erreur chargement sites BDD : {e}")
    finally:
        db.close()


def save_site_to_db(url: str, name: str, owner_email: str, owner_username: str) -> bool:
    """Sauvegarde un site dans la BDD."""
    db: Session = SessionLocal()
    try:
        existing = db.query(MonitoredSite).filter(MonitoredSite.url == url).first()
        if existing:
            return False

        new_site = MonitoredSite(
            url=url,
            name=name,
            owner_email=owner_email,
            owner_username=owner_username,
        )
        db.add(new_site)
        db.commit()
        logger.info(f" Site sauvegardé : {name} pour {owner_username}")
        return True
    except Exception as e:  # noqa: BLE001
        db.rollback()
        logger.error(f" Erreur sauvegarde BDD : {e}")
        return False
    finally:
        db.close()


def delete_site_from_db(url: str) -> bool:
    """Supprime un site de la BDD."""
    db: Session = SessionLocal()
    try:
        site = db.query(MonitoredSite).filter(MonitoredSite.url == url).first()
        if site:
            db.delete(site)
            db.commit()
            logger.info(f" Site supprimé : {url}")
            return True
        return False
    except Exception as e:  # noqa: BLE001
        db.rollback()
        logger.error(f" Erreur suppression BDD : {e}")
        return False
    finally:
        db.close()


async def check_site(state: SiteState) -> None:
    state.last_checked_at = datetime.now(UTC).isoformat()
    AEGIS_PROBE_TOTAL.labels(url=state.url, name=state.name).inc()

    try:
        start_time = asyncio.get_event_loop().time()
        async with httpx.AsyncClient(
            timeout=10.0, follow_redirects=True, headers=HEADERS
        ) as client:
            response = await client.request(state.method, state.url)
            latency = asyncio.get_event_loop().time() - start_time

            state.http_status = response.status_code
            state.response_time_ms = round(latency * 1000, 2)

            if response.status_code < 400:
                state.status = "UP"
                state.consecutive_failures = 0
                state.error = None
                AEGIS_SITE_UP.labels(url=state.url, name=state.name).set(1)
            else:
                state.status = "DOWN"
                state.error = f"HTTP {response.status_code}"
                state.consecutive_failures += 1
                AEGIS_PROBE_FAILURES_TOTAL.labels(url=state.url, name=state.name).inc()
                AEGIS_SITE_UP.labels(url=state.url, name=state.name).set(0)

    except httpx.TimeoutException:
        state.status = "DOWN"
        state.error = "Timeout"
        state.consecutive_failures += 1
        AEGIS_PROBE_FAILURES_TOTAL.labels(url=state.url, name=state.name).inc()
        AEGIS_SITE_UP.labels(url=state.url, name=state.name).set(0)

    except httpx.ConnectError:
        state.status = "DOWN"
        state.error = "DNS ou Connexion refusée"
        state.consecutive_failures += 1
        AEGIS_PROBE_FAILURES_TOTAL.labels(url=state.url, name=state.name).inc()
        AEGIS_SITE_UP.labels(url=state.url, name=state.name).set(0)

    except Exception as e:  # noqa: BLE001
        state.status = "DOWN"
        state.error = f"Erreur: {str(e)[:30]}"
        state.consecutive_failures += 1
        AEGIS_PROBE_FAILURES_TOTAL.labels(url=state.url, name=state.name).inc()
        AEGIS_SITE_UP.labels(url=state.url, name=state.name).set(0)

    if state.response_time_ms is not None:
        AEGIS_RESPONSE_TIME_SECONDS.labels(url=state.url, name=state.name).set(
            state.response_time_ms / 1000
        )


async def background_monitoring_task() -> None:
    load_sites_from_db()
    AEGIS_MONITORING_SITES_TOTAL.set(len(TARGETS))

    logger.info(" Moteur de surveillance démarré...")
    while True:
        tasks = [check_site(state) for state in TARGETS]
        await asyncio.gather(*tasks, return_exceptions=True)
        await asyncio.sleep(15)


def get_site_by_url(url: str) -> SiteState | None:
    for site in TARGETS:
        if site.url == url:
            return site
    return None
