import uuid
from datetime import datetime, timezone
from app import db


class ClienteLead(db.Model):
    """Armazena os dados dos clientes interessados e o status comercial para o CRM."""

    __tablename__ = "clientes_leads"

    id = db.Column(db.Integer, primary_key=True)

    token_reconhecimento = db.Column(
        db.String(36),
        unique=True,
        nullable=False,
        default=lambda: str(uuid.uuid4()),
    )

    nome = db.Column(db.String(120), nullable=False)
    empresa = db.Column(db.String(150), nullable=False)
    cnpj = db.Column(db.String(20), nullable=True)
    endereco = db.Column(db.String(255), nullable=True)
    contato = db.Column(db.String(40), nullable=False)

    ultimo_interesse = db.Column(db.String(150), nullable=True)

    # Controle comercial (CRM): 'aberto' (amarelo), 'fechado' (verde), 'recusado' (vermelho)
    status = db.Column(db.String(20), nullable=False, default="aberto")
    observacao_interna = db.Column(db.Text, nullable=True)
    latitude = db.Column(db.Float, nullable=True)
    longitude = db.Column(db.Float, nullable=True)

    criado_em = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    atualizado_em = db.Column(
        db.DateTime,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    def to_dict(self):
        return {
            "id": self.id,
            "token": self.token_reconhecimento,
            "nome": self.nome,
            "empresa": self.empresa,
            "endereco": self.endereco or "",
            "contato": self.contato,
            "status": self.status,
            "latitude": self.latitude,
            "longitude": self.longitude,
        }

    def __repr__(self):
        return f"<ClienteLead {self.nome} - {self.empresa} ({self.status})>"