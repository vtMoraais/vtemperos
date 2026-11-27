from app import db

# Tabela auxiliar (Muitos-para-Muitos): um tempero pode servir para vários segmentos
# e um segmento pode ter vários temperos recomendados.
produto_segmento = db.Table(
    "produto_segmento",
    db.Column("produto_id", db.Integer, db.ForeignKey("produtos.id"), primary_key=True),
    db.Column("segmento_id", db.Integer, db.ForeignKey("segmentos.id"), primary_key=True),
)


class Segmento(db.Model):
    """Segmentos de negócio atendidos pela VTemperos (ex: Pizzarias, Restaurantes)."""

    __tablename__ = "segmentos"

    id = db.Column(db.Integer, primary_key=True)
    nome = db.Column(db.String(80), nullable=False, unique=True)
    slug = db.Column(db.String(80), nullable=False, unique=True)  # Ex: "pizzarias"
    descricao = db.Column(db.String(200), nullable=True)

    def __repr__(self):
        return f"<Segmento {self.nome}>"