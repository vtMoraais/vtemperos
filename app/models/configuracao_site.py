from app import db


class ConfiguracaoSite(db.Model):
    """Armazena configurações editáveis do site (chave -> valor) para o CMS no /admin."""

    __tablename__ = "configuracoes_site"

    id = db.Column(db.Integer, primary_key=True)
    chave = db.Column(db.String(80), unique=True, nullable=False)
    valor = db.Column(db.Text, nullable=True)

    @classmethod
    def obter_todas(cls):
        """Retorna um dicionário com todas as configurações salvas (com valores padrão)."""
        padroes = {
            "whatsapp_vendedor": "5511999999999",
            "hero_bg": "https://images.unsplash.com/photo-1596040033229-a9821ebd058d?auto=format&fit=crop&w=1920&q=80",
            "sobre_titulo": "A base secreta das melhores cozinhas da região",
            "sobre_texto_1": "A VTemperos nasceu com o propósito de entregar especiarias puras, frescas e com alto rendimento para quem vive da gastronomia e da revenda.",
            "sobre_texto_2": "Fornecemos os ingredientes ideais para você construir o seu próprio sabor — com estoque ágil em Taboão da Serra e condições pensadas para o atacado.",
            # Instagram (Manual + Feed Automático)
            "instagram_usuario": "@vtemperos.br",
            "instagram_url": "https://www.instagram.com/vtemperos.br/",
            "instagram_feed_url": "",
            "insta_post_1_img": "https://images.unsplash.com/photo-1596040033229-a9821ebd058d?auto=format&fit=crop&w=700&q=80",
            "insta_post_1_legenda": "Reposição semanal de especiarias selecionadas no atacado.",
            "insta_post_2_img": "https://images.unsplash.com/photo-1532336414038-cf19250c5757?auto=format&fit=crop&w=700&q=80",
            "insta_post_2_legenda": "Embalagens de 250g, 500g e 1kg prontas para o seu negócio.",
            "insta_post_3_img": "https://images.unsplash.com/photo-1509358271058-acd22cc93898?auto=format&fit=crop&w=700&q=80",
            "insta_post_3_legenda": "Padrão de cor e aroma que faz diferença no resultado final.",
            # Avaliações do Google (Widget Elfsight com limite automático mensal)
            "exibir_avaliacoes": "false",
            "google_avaliacoes_url": "https://share.google/9iFhdtTHsK4uIYy0l",
            "google_avaliacoes_widget": "",
            "widget_mes_atual": "",
            "widget_views_mes": "0",
        }

        salvas = {c.chave: c.valor for c in cls.query.all() if c.valor is not None}
        padroes.update(salvas)
        return padroes

    @classmethod
    def salvar(cls, chave, valor):
        """Cria ou atualiza uma chave de configuração."""
        registro = cls.query.filter_by(chave=chave).first()
        if registro:
            registro.valor = valor
        else:
            db.session.add(cls(chave=chave, valor=valor))