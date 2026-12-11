from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    database_url: str = "postgresql://aegis:aegis@postgres:5432/aegis"
    prometheus_url: str = "http://prometheus:9090"
    ollama_url: str = "http://ollama:11434"
    
    jwt_secret_key: str = "aegis-super-secret-key-2024"
    
    smtp_host: str = "smtp.mailtrap.io"
    smtp_port: int = 587
    smtp_use_tls: bool = True
    smtp_user: str = ""
    smtp_password: str = ""
    email_from: str = "noreply@aegis-monitor.com"

    class Config:
        env_file = ".env"

settings = Settings()