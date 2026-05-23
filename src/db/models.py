"""SQLAlchemy ORM models."""

import json
from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, Float, Integer, String, Text, create_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, sessionmaker

from src.config.settings import get_settings


class Base(DeclarativeBase):
    """Declarative base for ORM models."""


class ListingRecord(Base):
    """Persisted property listing."""

    __tablename__ = "listings"

    id_anuncio: Mapped[str] = mapped_column(String, primary_key=True)
    link_anuncio: Mapped[str] = mapped_column(String, nullable=False)
    status_moradia: Mapped[str] = mapped_column(String, default="disponivel")
    valor_aluguel: Mapped[float] = mapped_column(Float, nullable=False)
    localizacao: Mapped[str] = mapped_column(Text, default="")
    data_primeira_captura: Mapped[datetime] = mapped_column(
        DateTime, default=lambda: datetime.now(timezone.utc)
    )
    data_ultima_atualizacao: Mapped[datetime] = mapped_column(
        DateTime, default=lambda: datetime.now(timezone.utc)
    )
    valor_anterior: Mapped[float | None] = mapped_column(Float, nullable=True)
    notificado: Mapped[bool] = mapped_column(Boolean, default=False)
    bairro_prioritario: Mapped[bool] = mapped_column(Boolean, default=False)
    bairro_detectado: Mapped[str | None] = mapped_column(String, nullable=True)
    outras_informacoes: Mapped[str] = mapped_column(Text, default="{}")
    fonte: Mapped[str] = mapped_column(String, default="")
    miss_count: Mapped[int] = mapped_column(Integer, default=0)

    def get_extra(self) -> dict:
        """Parse outras_informacoes JSON field."""
        try:
            return json.loads(self.outras_informacoes or "{}")
        except json.JSONDecodeError:
            return {}


_engine = None
_SessionLocal = None


def get_engine():
    """Create or return the SQLAlchemy engine."""
    global _engine, _SessionLocal
    if _engine is None:
        settings = get_settings()
        db_path = settings.data_dir / "listings.db"
        url = f"sqlite:///{db_path}"
        _engine = create_engine(url, echo=False)
        Base.metadata.create_all(_engine)
        _SessionLocal = sessionmaker(bind=_engine, expire_on_commit=False)
    return _engine


def get_session() -> Session:
    """Return a new database session."""
    get_engine()
    return _SessionLocal()
