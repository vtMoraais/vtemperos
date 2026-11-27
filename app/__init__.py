import os
from flask import Flask, render_template
from flask_sqlalchemy import SQLAlchemy
from config import config_map

# Instância global do banco de dados (será conectada ao app dentro da factory)
db = SQLAlchemy()


def create_app(env_name=None):
    """Cria e configura a instância principal da aplicação Flask."""
    app = Flask(__name__)

    # Se não for informado manualmente, lê FLASK_ENV do .env (padrão: development)
    ambiente = env_name or os.environ.get("FLASK_ENV", "development")
    app.config.from_object(config_map.get(ambiente, config_map["development"]))

    # Garante que a pasta instance/ exista antes de criar o arquivo .db do SQLite
    os.makedirs(app.instance_path, exist_ok=True)

    # Inicializa o banco de dados com o app
    db.init_app(app)

    # Registra os Blueprints (módulos de rotas separados por responsabilidade)
    from app.routes.publico import publico_bp
    from app.routes.api_leads import api_leads_bp
    from app.routes.seo import seo_bp
    from app.routes.admin import admin_bp

    app.register_blueprint(publico_bp)
    app.register_blueprint(api_leads_bp, url_prefix="/api")
    app.register_blueprint(seo_bp)
    app.register_blueprint(admin_bp, url_prefix="/admin")

    # Headers de Segurança HTTP em todas as respostas
    @app.after_request
    def adicionar_headers_seguranca(response):
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "SAMEORIGIN"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        return response

    # Páginas de erro limpas (sem expor código interno)
    @app.errorhandler(404)
    def pagina_nao_encontrada(e):
        return render_template("erro.html", codigo=404, mensagem="Página não encontrada."), 404

    @app.errorhandler(500)
    def erro_interno(e):
        return render_template(
            "erro.html",
            codigo=500,
            mensagem="Ocorreu um erro interno. Tente novamente em instantes.",
        ), 500

    # Cria as tabelas no banco automaticamente se ainda não existirem
    with app.app_context():
        from app import models  # noqa: F401
        db.create_all()

    return app