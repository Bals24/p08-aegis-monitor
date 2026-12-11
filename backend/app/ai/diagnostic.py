import logging

import httpx

logger = logging.getLogger("aegis.ai")


async def get_root_cause_analysis(
    site_name: str, error_msg: str, status_code: int | None
) -> str:
    prompt = f"""Tu es un expert SRE. Analyse cette panne en français.

RÈGLES :
1. Base-toi UNIQUEMENT sur l'erreur fournie.
2. Réponds en exactement 2 lignes courtes.
3. Format OBLIGATOIRE :
   Cause : [phrase technique]
   Action : [action concrète]

--- PANNE ---
Site : {site_name}
Erreur : {error_msg}
Code HTTP : {status_code if status_code else 'non reçu'}
--- FIN ---

Réponse :"""

    try:
        async with httpx.AsyncClient(timeout=90.0) as client:
            logger.info(f"🧠 Qwen analyse '{site_name}'...")
            response = await client.post(
                "http://ollama:11434/api/generate",
                json={
                    "model": "qwen2.5:3b",
                    "prompt": prompt,
                    "stream": False,
                    "options": {"num_predict": 150, "temperature": 0.2},
                },
            )
            response.raise_for_status()
            data = response.json()
            raw = data.get("response", "").strip()
            lines = [l.strip() for l in raw.split("\n") if l.strip()]
            cause = next((l for l in lines if l.lower().startswith("cause")), "")
            action = next((l for l in lines if l.lower().startswith("action")), "")
            if cause and action:
                return f"{cause} | {action}"
            return raw[:200] if raw else "Analyse IA impossible."
    except httpx.HTTPError as e:
        logger.error(f"❌ Erreur IA : {e}")
        return "Service IA indisponible."
