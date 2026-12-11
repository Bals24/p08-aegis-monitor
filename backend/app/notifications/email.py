import logging
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from app.core.config import settings

logger = logging.getLogger("aegis.notifications")


async def send_alert_email(
    user_email: str,
    site_name: str,
    site_url: str,
    error_msg: str,
    diagnosis: str = "",
) -> bool:
    subject = f" Alerte : {site_name} est en panne"

    html_content = f"""
    <html>
    <body style="font-family: Arial, sans-serif; background-color: #f4f4f4; padding: 20px;">
        <div style="max-width: 600px; margin: 0 auto; background-color: white; padding: 30px; border-radius: 10px;">
            <h2 style="color: #dc2626;">🚨 Alerte de panne détectée</h2>
            <div style="background-color: #fef2f2; border-left: 4px solid #dc2626; padding: 15px; margin: 20px 0;">
                <p><strong>Site :</strong> {site_name}</p>
                <p><strong>URL :</strong> <a href="{site_url}">{site_url}</a></p>
                <p><strong>Erreur :</strong> {error_msg}</p>
            </div>
            {f'<div style="background-color: #fef3c7; border-left: 4px solid #f59e0b; padding: 15px; margin: 20px 0;"><p><strong>💡 Diagnostic IA :</strong> {diagnosis}</p></div>' if diagnosis else ''}
            <div style="margin-top: 30px; padding-top: 20px; border-top: 1px solid #e5e7eb;">
                <p style="color: #6b7280; font-size: 14px;">
                    Connectez-vous à votre tableau de bord :
                    <a href="http://localhost:8000" style="color: #2563eb;">http://localhost:8000</a>
                </p>
            </div>
        </div>
    </body>
    </html>
    """

    try:
        msg = MIMEMultipart("alternative")
        msg["Subject"] = subject
        msg["From"] = settings.email_from
        msg["To"] = user_email
        msg.attach(MIMEText(html_content, "html"))

        with smtplib.SMTP(settings.smtp_host, settings.smtp_port) as server:
            if settings.smtp_use_tls:
                server.starttls()
            if settings.smtp_user and settings.smtp_password:
                server.login(settings.smtp_user, settings.smtp_password)
            server.send_message(msg)

        logger.info(f" Email envoyé à {user_email}")
        return True
    except smtplib.SMTPException as e:
        logger.error(f" Erreur SMTP : {e}")
        return False
    except OSError as e:
        logger.error(f" Erreur réseau SMTP : {e}")
        return False
