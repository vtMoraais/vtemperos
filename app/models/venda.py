from datetime import datetime, timezone
from app import db


class Venda(db.Model):
    """Registra lançamentos de vendas, cotações e controle de recompra."""

    __tablename__ = "vendas"

    id = db.Column(db.Integer, primary_key=True)
    cliente_nome = db.Column(db.String(150), nullable=False)
    contato_cliente = db.Column(db.String(40), nullable=True)
    descricao = db.Column(db.String(255), nullable=False)
    valor = db.Column(db.Float, nullable=False, default=0.0)

    # tipo: 'venda' ou 'orcamento'
    tipo = db.Column(db.String(20), nullable=False, default="venda")

    # status_pagamento: 'pago', 'pendente', 'cancelado'
    status_pagamento = db.Column(db.String(20), nullable=False, default="pago")

    # Alerta de recompra automática (ex: 15 ou 30 dias)
    dias_recompra = db.Column(db.Integer, nullable=True, default=0)
    proxima_recompra = db.Column(db.DateTime, nullable=True)

    criado_em = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    def __repr__(self):
        return f"<Venda {self.cliente_nome} - R$ {self.valor:.2f}>"