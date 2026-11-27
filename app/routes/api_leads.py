import json
from urllib.parse import quote
from urllib.request import Request, urlopen
from flask import Blueprint, request, jsonify
from app import db
from app.models import ClienteLead, ConfiguracaoSite

api_leads_bp = Blueprint("api_leads", __name__)


def buscar_coordenadas_api(endereco):
    """Converte bairro/cidade em coordenadas para o mapa CRM (gratuito)."""
    if not endereco:
        return None, None
    try:
        url = f"https://nominatim.openstreetmap.org/search?format=json&limit=1&q={quote(endereco + ', Brasil')}"
        req = Request(url, headers={"User-Agent": "VTemperosWeb/1.0"})
        with urlopen(req, timeout=2.5) as resp:
            dados = json.loads(resp.read().decode("utf-8"))
            if dados:
                return float(dados[0]["lat"]), float(dados[0]["lon"])
    except Exception:
        pass
    return None, None


@api_leads_bp.route("/leads", methods=["POST"])
def registrar_lead():
    """Salva/atualiza o lead no CRM e retorna o link e o texto formatado do WhatsApp."""
    dados = request.get_json(silent=True) or request.form

    nome = (dados.get("nome") or "").strip()
    empresa = (dados.get("empresa") or "").strip()
    contato = (dados.get("contato") or "").strip()
    endereco = (dados.get("endereco") or "").strip()
    interesse = (dados.get("interesse") or dados.get("produto") or "Tabela de preços atacado").strip()

    if not nome or not empresa or not contato:
        return jsonify({"sucesso": False, "erro": "Preencha nome, empresa e WhatsApp."}), 400

    lead = ClienteLead.query.filter_by(contato=contato).first()
    if lead:
        lead.nome = nome
        lead.empresa = empresa
        lead.ultimo_interesse = interesse
        if endereco and endereco != lead.endereco:
            lead.endereco = endereco
            lat, lng = buscar_coordenadas_api(endereco)
            if lat and lng:
                lead.latitude = lat
                lead.longitude = lng
    else:
        lat, lng = buscar_coordenadas_api(endereco)
        lead = ClienteLead(
            nome=nome,
            empresa=empresa,
            contato=contato,
            endereco=endereco or None,
            ultimo_interesse=interesse,
            status="aberto",
            latitude=lat,
            longitude=lng,
        )
        db.session.add(lead)

    db.session.commit()

    config_site = ConfiguracaoSite.obter_todas()
    whatsapp_vendedor = config_site.get("whatsapp_vendedor") or "5511999999999"

    linhas_msg = [
        "Olá, equipe *VTemperos*! Gostaria de solicitar uma cotação.",
        "",
        f"*Nome:* {nome}",
        f"*Empresa:* {empresa}",
        f"*WhatsApp:* {contato}",
    ]
    if endereco:
        linhas_msg.append(f"*Local:* {endereco}")
    linhas_msg.append(f"*Interesse:* {interesse}")

    mensagem_texto = "\n".join(linhas_msg)
    whatsapp_url = f"https://wa.me/{whatsapp_vendedor}?text={quote(mensagem_texto)}"

    return jsonify({
        "sucesso": True,
        "whatsapp_url": whatsapp_url,
        "mensagem": mensagem_texto,
        "lead": {
            "nome": nome,
            "empresa": empresa,
            "contato": contato,
            "endereco": endereco,
        },
    })