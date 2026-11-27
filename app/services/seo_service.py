import json
from flask import current_app


def gerar_schema_empresa_local():
    """
    Retorna o JSON-LD (Schema.org) identificando a VTemperos como empresa local.
    Isso ajuda o Google a conectar o site ao endereço físico e ao Google Meu Negócio.
    """
    site_url = current_app.config.get("SITE_URL", "http://127.0.0.1:5000")

    dados = {
        "@context": "https://schema.org",
        "@type": "WholesaleStore",
        "name": "VTemperos",
        "description": "Fornecedor de temperos e especiarias no atacado e revenda (250g, 500g e 1kg) para restaurantes, pizzarias, casas de salgados e distribuidores.",
        "url": site_url,
        "address": {
            "@type": "PostalAddress",
            "streetAddress": "Avenida Brasil, 780",
            "addressLocality": "Taboão da Serra",
            "addressRegion": "SP",
            "postalCode": "06756-370",
            "addressCountry": "BR",
        },
        "areaServed": "Grande São Paulo e Brasil",
    }

    return json.dumps(dados, ensure_ascii=False)


def gerar_schema_produto(produto):
    """
    Retorna o JSON-LD individual de um tempero para melhorar a exibição
    da página do produto nos resultados de busca do Google.
    """
    site_url = current_app.config.get("SITE_URL", "http://127.0.0.1:5000")

    dados = {
        "@context": "https://schema.org",
        "@type": "Product",
        "name": produto.nome,
        "description": produto.descricao_curta,
        "brand": {
            "@type": "Brand",
            "name": "VTemperos",
        },
        "url": f"{site_url}/produto/{produto.slug}",
    }

    if produto.imagem_url:
        dados["image"] = f"{site_url}/static/{produto.imagem_url}"

    return json.dumps(dados, ensure_ascii=False)