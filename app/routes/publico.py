import json
from datetime import datetime
from urllib.request import Request, urlopen
from flask import Blueprint, render_template, abort, redirect, url_for, session
from app import db
from app.models import Produto, Segmento, ConfiguracaoSite
from app.services.seo_service import gerar_schema_empresa_local, gerar_schema_produto

publico_bp = Blueprint("publico", __name__)

# Limite mensal seguro para o widget gratuito do Elfsight (200 views/mês)
LIMITE_MENSAL_WIDGET = 195


def obter_posts_instagram(config_site):
    """
    Busca automaticamente as 3 últimas postagens se houver um link de Feed JSON (ex: Behold.so).
    Caso esteja vazio ou ocorra erro de rede, retorna as 3 postagens manuais salvas no /admin.
    """
    feed_url = (config_site.get("instagram_feed_url") or "").strip()

    if feed_url.startswith("http"):
        try:
            req = Request(feed_url, headers={"User-Agent": "VTemperosWeb/1.0"})
            with urlopen(req, timeout=2.5) as resp:
                dados = json.loads(resp.read().decode("utf-8"))
                lista_bruta = dados.get("posts", dados) if isinstance(dados, dict) else dados

                posts_auto = []
                for item in lista_bruta[:3]:
                    img = item.get("thumbnailUrl") or item.get("mediaUrl") or item.get("media_url")
                    if not img:
                        continue
                    legenda = (item.get("caption") or "").strip()
                    if len(legenda) > 110:
                        legenda = legenda[:107].rstrip() + "..."
                    posts_auto.append({
                        "img": img,
                        "legenda": legenda or "Confira a novidade no nosso Instagram!",
                        "url": item.get("permalink") or config_site["instagram_url"],
                    })

                if posts_auto:
                    return posts_auto
        except Exception:
            pass

    return [
        {
            "img": config_site[f"insta_post_{i}_img"],
            "legenda": config_site[f"insta_post_{i}_legenda"],
            "url": config_site["instagram_url"],
        }
        for i in (1, 2, 3)
    ]


def verificar_limite_avaliacoes(config_site):
    """
    Controla o limite mensal de visualizações do widget gratuito do Elfsight.
    Oculta a seção automaticamente ao atingir LIMITE_MENSAL_WIDGET e zera no mês seguinte.
    """
    if config_site.get("exibir_avaliacoes") != "true":
        return False

    if not (config_site.get("google_avaliacoes_widget") or "").strip():
        return False

    mes_atual = datetime.now().strftime("%Y-%m")
    mes_salvo = config_site.get("widget_mes_atual", "")

    try:
        views_mes = int(config_site.get("widget_views_mes", "0"))
    except ValueError:
        views_mes = 0

    # Virou o mês -> zera o contador automaticamente
    if mes_salvo != mes_atual:
        views_mes = 0
        ConfiguracaoSite.salvar("widget_mes_atual", mes_atual)
        ConfiguracaoSite.salvar("widget_views_mes", "0")
        db.session.commit()

    # Atingiu o limite mensal -> oculta a seção automaticamente
    if views_mes >= LIMITE_MENSAL_WIDGET:
        return False

    # Não desconta visualizações enquanto o admin estiver logado testando o site
    if not session.get("admin_logado"):
        ConfiguracaoSite.salvar("widget_views_mes", str(views_mes + 1))
        db.session.commit()

    return True


@publico_bp.route("/home-2/")
@publico_bp.route("/home-2")
def redirecionar_legado():
    """Redireciona links antigos do site WordPress para a nova página inicial (SEO 301)."""
    return redirect(url_for("publico.index"), code=301)


@publico_bp.route("/")
def index():
    """Página inicial com conteúdo dinâmico gerenciado pelo /admin."""
    segmentos = Segmento.query.order_by(Segmento.nome.asc()).all()
    produtos = Produto.query.filter_by(ativo=True).order_by(Produto.nome.asc()).all()
    config_site = ConfiguracaoSite.obter_todas()
    posts_instagram = obter_posts_instagram(config_site)
    mostrar_avaliacoes = verificar_limite_avaliacoes(config_site)

    mais_pedidos = [p for p in produtos if p.eh_mais_pedido]
    novidades = [p for p in produtos if p.eh_novidade]

    return render_template(
        "index.html",
        segmentos=segmentos,
        produtos=produtos,
        mais_pedidos=mais_pedidos,
        novidades=novidades,
        config_site=config_site,
        posts_instagram=posts_instagram,
        mostrar_avaliacoes=mostrar_avaliacoes,
        schema_json=gerar_schema_empresa_local(),
    )


@publico_bp.route("/produto/<slug>")
def produto_detalhe(slug):
    """Página individual da especiaria com descrição completa e visualização 3D."""
    produto = Produto.query.filter_by(slug=slug, ativo=True).first()
    if not produto:
        abort(404)

    relacionados = (
        Produto.query.filter(Produto.id != produto.id, Produto.ativo.is_(True))
        .limit(3)
        .all()
    )

    return render_template(
        "produto_detalhe.html",
        produto=produto,
        relacionados=relacionados,
        schema_json=gerar_schema_produto(produto),
    )