"""Modelo de clasificación de residuos."""
from dataclasses import dataclass
from datetime import datetime
from typing import Optional


@dataclass
class Classification:
    id: str
    user_id: str
    imagen: str
    categoria: str
    confianza: float
    recomendacion: str = ""
    impacto: str = ""
    fecha: Optional[datetime] = None

    def __post_init__(self):
        if self.fecha is None:
            self.fecha = datetime.utcnow()

    def to_dict(self):
        return {
            "id": self.id,
            "user_id": self.user_id,
            "imagen": self.imagen,
            "categoria": self.categoria,
            "confianza": round(self.confianza * 100, 1),
            "recomendacion": self.recomendacion,
            "impacto": self.impacto,
            "fecha": self.fecha.isoformat() if self.fecha else None,
        }
