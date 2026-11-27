from datetime import datetime, timezone
from app import db
from app.models.segmento import produto_segmento


class Produto(db.Model):
    """Representa uma especiaria ou tempero do catálogo da VTemperos."""

    __tablename__ = "produtos"

    id = db.Column(db.Integer, primary_key=True)
    nome = db.Column(db.String(120), nullable=False)
    slug = db.Column(db.String(140), unique=True, nullable=False)

    descricao_curta = db.Column(db.String(255), nullable=False)
    descricao_completa = db.Column(db.Text, nullable=True)

    pesos_disponiveis = db.Column(db.String(100), nullable=False, default="250g, 500g, 1kg")
    imagem_url = db.Column(db.String(255), nullable=True)

    eh_mais_pedido = db.Column(db.Boolean, default=False, nullable=False)
    eh_novidade = db.Column(db.Boolean, default=False, nullable=False)
    em_estoque = db.Column(db.Boolean, default=True, nullable=False)
    ativo = db.Column(db.Boolean, default=True, nullable=False)

    criado_em = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    segmentos = db.relationship(
        "Segmento",
        secondary=produto_segmento,
        backref=db.backref("produtos", lazy="dynamic"),
    )

    def lista_pesos(self):
        return [p.strip() for p in self.pesos_disponiveis.split(",") if p.strip()]

    def __repr__(self):
        return f"<Produto {self.nome}>"