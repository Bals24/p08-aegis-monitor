import httpx
import logging

logger = logging.getLogger("aegis.ai")

async def get_root_cause_analysis(site_name: str, error_msg: str, status_code: int | None) -> str:
    """Diagnostic IA avec Qwen 2.5 (3B) - Léger, rapide et intelligent."""
    
    prompt = f"""Tu es un expert SRE (Site Reliability Engineering). 
Analyse la panne suivante et donne un diagnostic technique précis en français.

RÈGLES STRICTES :
1. N'invente rien, base-toi UNIQUEMENT sur l'erreur fournie.
2. Ne copie jamais d'exemple.
3. Réponds en français, en exactement 2 lignes courtes.
4. Format OBLIGATOIRE :
   Cause : [une phrase technique]
   Action : [une phrase concrète]

--- PANNE À ANALYSER ---
Site : {site_name}
Erreur : {error_msg}
Code HTTP : {status_code if status_code else 'non reçu'}
--- FIN ---

Réponse :"""

    try:
        async with httpx.AsyncClient(timeout=120.0) as client:
            logger.info(f"🧠 Qwen analyse '{site_name}' (erreur: {error_msg})...")
            
            response = await client.post(
                "http://ollama:11434/api/generate",
                json={
                    "model": "qwen2.5:3b",
                    "prompt": prompt,
                    "stream": False,
                    "options": {
                        "num_predict": 150,
                        "temperature": 0.2,
                    },
                },
            )
            response.raise_for_status()
            data = response.json()
            raw = data.get("response", "").strip()
            
            # Nettoyage pour ne garder que Cause et Action
            lines = [l.strip() for l in raw.split("\n") if l.strip()]
            cause = next((l for l in lines if l.lower().startswith("cause")), "")
            action = next((l for l in lines if l.lower().startswith("action")), "")
            
            if cause and action:
                return f"{cause} | {action}"
            return raw[:200] if raw else "Analyse IA impossible."

    except Exception as e:
        logger.error(f"❌ Erreur IA : {e}")
        return f"Service IA indisponible."