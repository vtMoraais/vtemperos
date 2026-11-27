from flask import Blueprint, Response, current_app
from app.models import Produto

seo_bp = Blueprint("seo", __name__)


@seo_bp.route("/sitemap.xml")
def sitemap():
    """Gera o sitemap dinâmico para o Google Search Console."""
    site_url = current_app.config.get("SITE_URL", "http://127.0.0.1:5000").rstrip("/")
    produtos = Produto.query.filter_by(ativo=True).all()

    urls = [
        f"<url><loc>{site_url}/</loc><changefreq>weekly</changefreq><priority>1.0</priority></url>"
    ]

    for produto in produtos:
        urls.append(
            f"<url><loc>{site_url}/produto/{produto.slug}</loc>"
            f"<changefreq>monthly</changefreq><priority>0.8</priority></url>"
        )

    xml_content = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "\n".join(urls)
        + "\n</urlset>"
    )

    return Response(xml_content, mimetype="application/xml")


@seo_bp.route("/robots.txt")
def robots():
    """Informa aos robôs de busca o que pode ser indexado e onde está o sitemap."""
    site_url = current_app.config.get("SITE_URL", "http://127.0.0.1:5000").rstrip("/")

    conteudo = (
        "User-agent: *\n"
        "Allow: /\n"
        "Disallow: /admin/\n"
        "Disallow: /api/\n"
        f"Sitemap: {site_url}/sitemap.xml\n"
    )

    return Response(conteudo, mimetype="text/plain")