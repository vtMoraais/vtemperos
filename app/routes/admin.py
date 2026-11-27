import os
import re
import io
import csv
import time
import uuid
import json
from datetime import datetime, timedelta, timezone
from functools import wraps
from urllib.parse import quote
from urllib.request import Request, urlopen
from werkzeug.utils import secure_filename
from flask import (
    Blueprint,
    render_template,
    request,
    redirect,
    url_for,
    session,
    flash,
    current_app,
    Response,
    send_file,
)
from app import db
from app.models import Produto, Segmento, ClienteLead, ConfiguracaoSite, Venda

admin_bp = Blueprint("admin", __name__)

EXTENSOES_IMAGEM = {"png", "jpg", "jpeg", "webp"}

# Controle simples contra força bruta: máx. 5 tentativas erradas = bloqueio de 5 min
_TENTATIVAS_LOGIN = {}
MAX_TENTATIVAS = 5
TEMPO_BLOQUEIO_SEG = 300


def login_obrigatorio(func):
    """Decorator para proteger as rotas do painel administrativo."""
    @wraps(func)
    def wrapper(*args, **kwargs):
        if not session.get("admin_logado"):
            return redirect(url_for("admin.login"))
        return func(*args, **kwargs)
    return wrapper


def gerar_slug(texto):
    """Converte um texto em URL limpa."""
    texto = texto.lower().strip()
    mapa_acentos = str.maketrans("áàâãéèêíìîóòôõúùûç", "aaaaeeeiiioooouuuc")
    texto = texto.translate(mapa_acentos)
    texto = re.sub(r"[^a-z0-9]+", "-", texto)
    return texto.strip("-")


def salvar_upload(arquivo, extensoes_permitidas, subpasta="uploads"):
    """Salva um arquivo enviado pelo formulário dentro de app/static/<subpasta>/."""
    if not arquivo or not arquivo.filename:
        return None

    nome_seguro = secure_filename(arquivo.filename)
    ext = nome_seguro.rsplit(".", 1)[-1].lower() if "." in nome_seguro else ""
    if ext not in extensoes_permitidas:
        return None

    pasta_destino = os.path.join(current_app.root_path, "static", subpasta)
    os.makedirs(pasta_destino, exist_ok=True)

    nome_final = f"{uuid.uuid4().hex[:10]}_{nome_seguro}"
    caminho_completo = os.path.join(pasta_destino, nome_final)
    arquivo.save(caminho_completo)

    return f"{subpasta}/{nome_final}"


def buscar_coordenadas(endereco):
    """Converte bairro/cidade em latitude e longitude via OpenStreetMap (gratuito)."""
    if not endereco:
        return None, None
    try:
        url = f"https://nominatim.openstreetmap.org/search?format=json&limit=1&q={quote(endereco + ', Brasil')}"
        req = Request(url, headers={"User-Agent": "VTemperosWeb/1.0"})
        with urlopen(req, timeout=3) as resp:
            dados = json.loads(resp.read().decode("utf-8"))
            if dados:
                return float(dados[0]["lat"]), float(dados[0]["lon"])
    except Exception:
        pass
    return None, None


# ==========================================
# AUTENTICAÇÃO & BACKUP
# ==========================================

@admin_bp.route("/login", methods=["GET", "POST"])
def login():
    if session.get("admin_logado"):
        return redirect(url_for("admin.dashboard"))

    ip = request.headers.get("X-Forwarded-For", request.remote_addr or "desconhecido").split(",")[0].strip()
    agora = time.time()
    registro_ip = _TENTATIVAS_LOGIN.get(ip, {"erros": 0, "bloqueado_ate": 0})

    if agora < registro_ip["bloqueado_ate"]:
        minutos = int((registro_ip["bloqueado_ate"] - agora) // 60) + 1
        flash(f"Muitas tentativas incorretas. Aguarde {minutos} minuto(s).", "erro")
        return render_template("admin/login.html"), 429

    if request.method == "POST":
        usuario = request.form.get("usuario", "").strip()
        senha = request.form.get("senha", "").strip()

        if (
            usuario == current_app.config["ADMIN_USER"]
            and senha == current_app.config["ADMIN_PASSWORD"]
        ):
            _TENTATIVAS_LOGIN.pop(ip, None)
            session["admin_logado"] = True
            return redirect(url_for("admin.dashboard"))

        registro_ip["erros"] += 1
        if registro_ip["erros"] >= MAX_TENTATIVAS:
            registro_ip["bloqueado_ate"] = agora + TEMPO_BLOQUEIO_SEG
            registro_ip["erros"] = 0
        _TENTATIVAS_LOGIN[ip] = registro_ip
        flash("Usuário ou senha inválidos.", "erro")

    return render_template("admin/login.html")


@admin_bp.route("/logout")
def logout():
    session.pop("admin_logado", None)
    return redirect(url_for("admin.login"))


@admin_bp.route("/backup")
@login_obrigatorio
def baixar_backup():
    """Baixa uma cópia segura do banco de dados SQLite (vtemperos.db)."""
    caminho_db = os.path.join(current_app.root_path, "..", "instance", "vtemperos.db")
    if not os.path.exists(caminho_db):
        flash("Arquivo de banco de dados não encontrado.", "erro")
        return redirect(url_for("admin.site_editor"))

    nome_arquivo = f"backup_vtemperos_{datetime.now().strftime('%Y-%m-%d')}.db"
    return send_file(caminho_db, as_attachment=True, download_name=nome_arquivo)


# ==========================================
# 1. DASHBOARD + CRM + MAPA + ALERTAS DE RECOMPRA
# ==========================================

@admin_bp.route("/")
@login_obrigatorio
def dashboard():
    leads = ClienteLead.query.order_by(ClienteLead.atualizado_em.desc()).all()
    vendas_pagas = Venda.query.filter_by(tipo="venda", status_pagamento="pago").all()
    total_produtos = Produto.query.count()

    total_leads = len(leads)
    fechados = sum(1 for l in leads if l.status == "fechado")
    abertos = sum(1 for l in leads if l.status == "aberto")
    recusados = sum(1 for l in leads if l.status == "recusado")
    taxa_conversao = round((fechados / total_leads) * 100, 1) if total_leads > 0 else 0
    faturamento_total = sum(v.valor for v in vendas_pagas)

    limite_alerta = datetime.now(timezone.utc).replace(tzinfo=None) + timedelta(days=3)
    alertas_recompra = (
        Venda.query.filter(
            Venda.tipo == "venda",
            Venda.proxima_recompra.isnot(None),
            Venda.proxima_recompra <= limite_alerta,
        )
        .order_by(Venda.proxima_recompra.asc())
        .all()
    )

    leads_mapa = [
        {
            "id": l.id,
            "nome": l.nome,
            "empresa": l.empresa,
            "contato": l.contato,
            "endereco": l.endereco or "Sem endereço",
            "status": l.status,
            "interesse": l.ultimo_interesse or "-",
            "lat": l.latitude,
            "lng": l.longitude,
        }
        for l in leads
        if l.latitude is not None and l.longitude is not None
    ]

    return render_template(
        "admin/dashboard.html",
        leads=leads,
        leads_mapa=leads_mapa,
        alertas_recompra=alertas_recompra,
        kpis={
            "total_leads": total_leads,
            "fechados": fechados,
            "abertos": abertos,
            "recusados": recusados,
            "taxa_conversao": taxa_conversao,
            "faturamento_total": faturamento_total,
            "total_produtos": total_produtos,
        },
    )


@admin_bp.route("/leads/novo", methods=["POST"])
@login_obrigatorio
def criar_lead_manual():
    nome = request.form.get("nome", "").strip()
    empresa = request.form.get("empresa", "").strip()
    contato = request.form.get("contato", "").strip()
    endereco = request.form.get("endereco", "").strip()
    status = request.form.get("status", "aberto")
    observacao = request.form.get("observacao_interna", "").strip()

    if not nome or not empresa or not contato:
        flash("Nome, empresa e contato são obrigatórios.", "erro")
        return redirect(url_for("admin.dashboard"))

    lat, lng = buscar_coordenadas(endereco)

    novo_lead = ClienteLead(
        nome=nome,
        empresa=empresa,
        contato=contato,
        endereco=endereco or None,
        status=status if status in ("aberto", "fechado", "recusado") else "aberto",
        observacao_interna=observacao or None,
        ultimo_interesse="Cadastro manual",
        latitude=lat,
        longitude=lng,
    )
    db.session.add(novo_lead)
    db.session.commit()

    if endereco and not lat:
        flash(f"Cliente '{empresa}' salvo, mas o endereço não foi localizado no mapa. Tente informar 'Bairro, Cidade - SP'.", "erro")
    else:
        flash(f"Cliente '{empresa}' adicionado ao CRM!", "sucesso")

    return redirect(url_for("admin.dashboard"))


@admin_bp.route("/leads/<int:lead_id>/status", methods=["POST"])
@login_obrigatorio
def atualizar_lead(lead_id):
    lead = ClienteLead.query.get_or_404(lead_id)
    novo_status = request.form.get("status", lead.status)
    nova_obs = request.form.get("observacao_interna", "").strip()
    novo_endereco = request.form.get("endereco", "").strip()

    if novo_status in ("aberto", "fechado", "recusado"):
        lead.status = novo_status

    lead.observacao_interna = nova_obs or None

    if novo_endereco and (novo_endereco != lead.endereco or lead.latitude is None):
        lead.endereco = novo_endereco
        lat, lng = buscar_coordenadas(novo_endereco)
        if lat and lng:
            lead.latitude = lat
            lead.longitude = lng

    db.session.commit()
    flash(f"Status de '{lead.empresa}' atualizado!", "sucesso")
    return redirect(url_for("admin.dashboard"))


@admin_bp.route("/leads/<int:lead_id>/excluir", methods=["POST"])
@login_obrigatorio
def excluir_lead(lead_id):
    lead = ClienteLead.query.get_or_404(lead_id)
    db.session.delete(lead)
    db.session.commit()
    flash(f"Cliente '{lead.empresa}' removido.", "sucesso")
    return redirect(url_for("admin.dashboard"))


# ==========================================
# 2. CATÁLOGO, EDIÇÃO, ESTOQUE & PDF
# ==========================================

@admin_bp.route("/catalogo")
@login_obrigatorio
def catalogo():
    produtos = Produto.query.order_by(Produto.criado_em.desc()).all()
    segmentos = Segmento.query.order_by(Segmento.nome.asc()).all()
    return render_template("admin/catalogo.html", produtos=produtos, segmentos=segmentos)


@admin_bp.route("/catalogo/pdf")
@login_obrigatorio
def catalogo_pdf():
    """Gera versão pronta para impressão/PDF do catálogo completo atualizado."""
    produtos = Produto.query.filter_by(ativo=True).order_by(Produto.nome.asc()).all()
    config_site = ConfiguracaoSite.obter_todas()
    data_geracao = datetime.now().strftime("%d/%m/%Y")
    return render_template(
        "admin/catalogo_pdf.html",
        produtos=produtos,
        config_site=config_site,
        data_geracao=data_geracao,
    )


@admin_bp.route("/produtos/novo", methods=["POST"])
@login_obrigatorio
def criar_produto():
    nome = request.form.get("nome", "").strip()
    descricao_curta = request.form.get("descricao_curta", "").strip()
    descricao_completa = request.form.get("descricao_completa", "").strip()
    pesos = request.form.get("pesos_disponiveis", "250g, 500g, 1kg").strip()
    eh_mais_pedido = request.form.get("eh_mais_pedido") == "on"
    eh_novidade = request.form.get("eh_novidade") == "on"
    segmentos_ids = request.form.getlist("segmentos")

    if not nome or not descricao_curta:
        flash("Nome e descrição curta são obrigatórios.", "erro")
        return redirect(url_for("admin.catalogo"))

    slug = gerar_slug(nome)
    if Produto.query.filter_by(slug=slug).first():
        flash("Já existe um produto cadastrado com esse nome.", "erro")
        return redirect(url_for("admin.catalogo"))

    imagem_url = salvar_upload(request.files.get("imagem_arquivo"), EXTENSOES_IMAGEM) or (
        request.form.get("imagem_url", "").strip() or None
    )

    novo_produto = Produto(
        nome=nome,
        slug=slug,
        descricao_curta=descricao_curta,
        descricao_completa=descricao_completa,
        pesos_disponiveis=pesos,
        imagem_url=imagem_url,
        eh_mais_pedido=eh_mais_pedido,
        eh_novidade=eh_novidade,
        em_estoque=True,
    )

    if segmentos_ids:
        novo_produto.segmentos = Segmento.query.filter(Segmento.id.in_(segmentos_ids)).all()

    db.session.add(novo_produto)
    db.session.commit()
    flash(f"Tempero '{nome}' adicionado ao catálogo!", "sucesso")
    return redirect(url_for("admin.catalogo"))


@admin_bp.route("/produtos/<int:produto_id>/editar", methods=["GET", "POST"])
@login_obrigatorio
def editar_produto(produto_id):
    """Tela e ação para editar todos os dados de um tempero já cadastrado."""
    produto = Produto.query.get_or_404(produto_id)
    segmentos = Segmento.query.order_by(Segmento.nome.asc()).all()

    if request.method == "POST":
        nome = request.form.get("nome", "").strip()
        descricao_curta = request.form.get("descricao_curta", "").strip()
        descricao_completa = request.form.get("descricao_completa", "").strip()
        pesos = request.form.get("pesos_disponiveis", "250g, 500g, 1kg").strip()

        if not nome or not descricao_curta:
            flash("Nome e descrição curta são obrigatórios.", "erro")
            return redirect(url_for("admin.editar_produto", produto_id=produto.id))

        novo_slug = gerar_slug(nome)
        conflito = Produto.query.filter(Produto.slug == novo_slug, Produto.id != produto.id).first()
        if conflito:
            flash("Já existe outro produto cadastrado com esse nome.", "erro")
            return redirect(url_for("admin.editar_produto", produto_id=produto.id))

        produto.nome = nome
        produto.slug = novo_slug
        produto.descricao_curta = descricao_curta
        produto.descricao_completa = descricao_completa
        produto.pesos_disponiveis = pesos
        produto.eh_mais_pedido = request.form.get("eh_mais_pedido") == "on"
        produto.eh_novidade = request.form.get("eh_novidade") == "on"
        produto.em_estoque = request.form.get("em_estoque") == "on"

        nova_foto = salvar_upload(request.files.get("imagem_arquivo"), EXTENSOES_IMAGEM)
        link_foto = request.form.get("imagem_url", "").strip()

        if nova_foto:
            if produto.imagem_url and produto.imagem_url.startswith("uploads/"):
                caminho_antigo = os.path.join(current_app.root_path, "static", produto.imagem_url)
                if os.path.exists(caminho_antigo):
                    os.remove(caminho_antigo)
            produto.imagem_url = nova_foto
        elif link_foto:
            produto.imagem_url = link_foto

        segmentos_ids = request.form.getlist("segmentos")
        produto.segmentos = (
            Segmento.query.filter(Segmento.id.in_(segmentos_ids)).all() if segmentos_ids else []
        )

        db.session.commit()
        flash(f"Tempero '{produto.nome}' atualizado com sucesso!", "sucesso")
        return redirect(url_for("admin.catalogo"))

    return render_template("admin/editar_produto.html", produto=produto, segmentos=segmentos)


@admin_bp.route("/produtos/<int:produto_id>/estoque", methods=["POST"])
@login_obrigatorio
def alternar_estoque(produto_id):
    """Alterna entre Em Estoque e Sob Encomenda sem apagar o produto do site."""
    produto = Produto.query.get_or_404(produto_id)
    produto.em_estoque = not produto.em_estoque
    db.session.commit()
    estado = "Em estoque" if produto.em_estoque else "Sob encomenda / Em falta"
    flash(f"'{produto.nome}' marcado como: {estado}.", "sucesso")
    return redirect(url_for("admin.catalogo"))


@admin_bp.route("/produtos/<int:produto_id>/excluir", methods=["POST"])
@login_obrigatorio
def excluir_produto(produto_id):
    produto = Produto.query.get_or_404(produto_id)
    if produto.imagem_url and produto.imagem_url.startswith("uploads/"):
        caminho = os.path.join(current_app.root_path, "static", produto.imagem_url)
        if os.path.exists(caminho):
            os.remove(caminho)

    db.session.delete(produto)
    db.session.commit()
    flash(f"Produto '{produto.nome}' removido.", "sucesso")
    return redirect(url_for("admin.catalogo"))


@admin_bp.route("/segmentos/novo", methods=["POST"])
@login_obrigatorio
def criar_segmento():
    nome = request.form.get("nome", "").strip()
    if not nome:
        flash("Informe o nome do segmento.", "erro")
        return redirect(url_for("admin.catalogo"))

    slug = gerar_slug(nome)
    if Segmento.query.filter_by(slug=slug).first():
        flash("Esse segmento já existe.", "erro")
        return redirect(url_for("admin.catalogo"))

    db.session.add(Segmento(nome=nome, slug=slug))
    db.session.commit()
    flash(f"Segmento '{nome}' criado!", "sucesso")
    return redirect(url_for("admin.catalogo"))


@admin_bp.route("/segmentos/<int:segmento_id>/excluir", methods=["POST"])
@login_obrigatorio
def excluir_segmento(segmento_id):
    seg = Segmento.query.get_or_404(segmento_id)
    db.session.delete(seg)
    db.session.commit()
    flash(f"Segmento '{seg.nome}' removido.", "sucesso")
    return redirect(url_for("admin.catalogo"))


# ==========================================
# 3. EDITOR DO SITE (CMS)
# ==========================================

@admin_bp.route("/site")
@login_obrigatorio
def site_editor():
    config_site = ConfiguracaoSite.obter_todas()
    return render_template("admin/site_editor.html", config_site=config_site)


@admin_bp.route("/configuracoes", methods=["POST"])
@login_obrigatorio
def salvar_configuracoes():
    campos_texto = [
        "sobre_titulo",
        "sobre_texto_1",
        "sobre_texto_2",
        "instagram_usuario",
        "instagram_url",
        "instagram_feed_url",
        "insta_post_1_legenda",
        "insta_post_2_legenda",
        "insta_post_3_legenda",
        "google_avaliacoes_url",
        "google_avaliacoes_widget",
    ]

    for campo in campos_texto:
        valor = request.form.get(campo, "").strip()
        ConfiguracaoSite.salvar(campo, valor)

    whatsapp_raw = re.sub(r"\D", "", request.form.get("whatsapp_vendedor", ""))
    if whatsapp_raw:
        if len(whatsapp_raw) in (10, 11):
            whatsapp_raw = "55" + whatsapp_raw
        ConfiguracaoSite.salvar("whatsapp_vendedor", whatsapp_raw)

    exibir_avaliacoes = "true" if request.form.get("exibir_avaliacoes") == "on" else "false"
    ConfiguracaoSite.salvar("exibir_avaliacoes", exibir_avaliacoes)

    campos_imagem = [
        ("hero_bg_arquivo", "hero_bg"),
        ("insta_post_1_arquivo", "insta_post_1_img"),
        ("insta_post_2_arquivo", "insta_post_2_img"),
        ("insta_post_3_arquivo", "insta_post_3_img"),
    ]

    for campo_file, chave_config in campos_imagem:
        caminho_salvo = salvar_upload(request.files.get(campo_file), EXTENSOES_IMAGEM)
        if caminho_salvo:
            ConfiguracaoSite.salvar(chave_config, caminho_salvo)

    db.session.commit()
    flash("Alterações do site salvas com sucesso!", "sucesso")
    return redirect(url_for("admin.site_editor"))


# ==========================================
# 4. FINANCEIRO (MÚLTIPLOS PRODUTOS, AUTOCOMPLETE, RECOMPRA, PDF & PLANILHA)
# ==========================================

@admin_bp.route("/financeiro")
@login_obrigatorio
def financeiro():
    registros = Venda.query.order_by(Venda.criado_em.desc()).all()
    leads = ClienteLead.query.order_by(ClienteLead.empresa.asc()).all()
    produtos = Produto.query.order_by(Produto.nome.asc()).all()

    total_recebido = sum(r.valor for r in registros if r.tipo == "venda" and r.status_pagamento == "pago")
    total_a_receber = sum(r.valor for r in registros if r.tipo == "venda" and r.status_pagamento == "pendente")
    total_orcamentos = sum(r.valor for r in registros if r.tipo == "orcamento" and r.status_pagamento != "cancelado")

    clientes_json = [
        {"empresa": l.empresa, "nome": l.nome, "contato": l.contato}
        for l in leads
    ]
    produtos_json = [p.nome for p in produtos]

    return render_template(
        "admin/financeiro.html",
        registros=registros,
        clientes_json=clientes_json,
        produtos_json=produtos_json,
        resumo={
            "recebido": total_recebido,
            "a_receber": total_a_receber,
            "orcamentos": total_orcamentos,
        },
    )


@admin_bp.route("/financeiro/novo", methods=["POST"])
@login_obrigatorio
def criar_venda():
    cliente_nome = request.form.get("cliente_nome", "").strip()
    contato_cliente = request.form.get("contato_cliente", "").strip()
    valor_raw = request.form.get("valor", "0").replace(",", ".").strip()
    tipo = request.form.get("tipo", "venda")
    status_pagamento = request.form.get("status_pagamento", "pago")
    dias_recompra_raw = request.form.get("dias_recompra", "0").strip()

    cadastrar_novo_cliente = request.form.get("cadastrar_novo_cliente") == "sim"
    cadastrar_novo_produto = request.form.get("cadastrar_novo_produto") == "sim"

    # Lê múltiplos itens enviados na venda/orçamento
    nomes_itens = request.form.getlist("item_produto[]")
    qtds_itens = request.form.getlist("item_qtd[]")
    subtotais_itens = request.form.getlist("item_subtotal[]")

    partes_descricao = []
    soma_subtotais = 0.0
    produtos_novos_para_cadastrar = []

    for idx, prod_raw in enumerate(nomes_itens):
        prod = prod_raw.strip()
        qtd = qtds_itens[idx].strip() if idx < len(qtds_itens) else ""
        sub_raw = subtotais_itens[idx].replace(",", ".").strip() if idx < len(subtotais_itens) else ""

        if not prod and not qtd:
            continue

        sub_val = 0.0
        if sub_raw:
            try:
                sub_val = float(sub_raw)
                soma_subtotais += sub_val
            except ValueError:
                pass

        texto_item = prod or "Item"
        if qtd:
            texto_item += f" ({qtd})"
        if sub_val > 0:
            texto_item += f" - R$ {sub_val:.2f}".replace(".", ",")

        partes_descricao.append(texto_item)

        if prod:
            produtos_novos_para_cadastrar.append(prod)

    descricao_final = " | ".join(partes_descricao)

    try:
        valor = float(valor_raw)
    except ValueError:
        valor = 0.0

    if valor <= 0 and soma_subtotais > 0:
        valor = soma_subtotais

    try:
        dias_recompra = int(dias_recompra_raw)
    except ValueError:
        dias_recompra = 0

    if not cliente_nome or not descricao_final or valor <= 0:
        flash("Preencha cliente, ao menos um produto e um valor total maior que zero.", "erro")
        return redirect(url_for("admin.financeiro"))

    # Cadastro automático de cliente novo no CRM se confirmado
    if cadastrar_novo_cliente:
        ja_existe = ClienteLead.query.filter(
            db.func.lower(ClienteLead.empresa) == cliente_nome.lower()
        ).first()
        if not ja_existe:
            db.session.add(
                ClienteLead(
                    nome=cliente_nome,
                    empresa=cliente_nome,
                    contato=contato_cliente or "Não informado",
                    status="fechado" if tipo == "venda" else "aberto",
                    ultimo_interesse=descricao_final[:250],
                )
            )

    # Cadastro automático dos produtos novos no Catálogo se confirmado
    if cadastrar_novo_produto and produtos_novos_para_cadastrar:
        for nome_prod in set(produtos_novos_para_cadastrar):
            slug_prod = gerar_slug(nome_prod)
            if slug_prod and not Produto.query.filter_by(slug=slug_prod).first():
                db.session.add(
                    Produto(
                        nome=nome_prod,
                        slug=slug_prod,
                        descricao_curta=f"{nome_prod} — especiaria selecionada VTemperos.",
                        pesos_disponiveis="250g, 500g, 1kg",
                        em_estoque=True,
                    )
                )

    proxima_recompra = None
    if tipo == "venda" and dias_recompra > 0:
        proxima_recompra = datetime.now(timezone.utc).replace(tzinfo=None) + timedelta(days=dias_recompra)

    novo = Venda(
        cliente_nome=cliente_nome,
        contato_cliente=contato_cliente or None,
        descricao=descricao_final,
        valor=valor,
        tipo=tipo if tipo in ("venda", "orcamento") else "venda",
        status_pagamento=status_pagamento if status_pagamento in ("pago", "pendente", "cancelado") else "pendente",
        dias_recompra=dias_recompra,
        proxima_recompra=proxima_recompra,
    )
    db.session.add(novo)
    db.session.commit()
    flash("Lançamento registrado com sucesso!", "sucesso")
    return redirect(url_for("admin.financeiro"))


@admin_bp.route("/financeiro/exportar")
@login_obrigatorio
def exportar_financeiro():
    """Gera planilha oficial (.csv compatível com Excel PT-BR) dos últimos 30 dias ou período personalizado."""
    periodo = request.args.get("periodo", "30d")
    data_inicio_str = request.args.get("inicio", "").strip()
    data_fim_str = request.args.get("fim", "").strip()

    query = Venda.query
    agora = datetime.now(timezone.utc).replace(tzinfo=None)
    nome_periodo = "ultimos_30_dias"

    if periodo == "personalizado" and data_inicio_str and data_fim_str:
        try:
            dt_inicio = datetime.strptime(data_inicio_str, "%Y-%m-%d")
            dt_fim = datetime.strptime(data_fim_str, "%Y-%m-%d") + timedelta(days=1)
            query = query.filter(Venda.criado_em >= dt_inicio, Venda.criado_em < dt_fim)
            nome_periodo = f"{data_inicio_str}_a_{data_fim_str}"
        except ValueError:
            pass
    else:
        dt_30d = agora - timedelta(days=30)
        query = query.filter(Venda.criado_em >= dt_30d)

    registros = query.order_by(Venda.criado_em.desc()).all()

    output = io.StringIO()
    output.write("\ufeff")
    writer = csv.writer(output, delimiter=";")

    writer.writerow(["RELATÓRIO FINANCEIRO - VTEMPEROS ESPECIARIAS"])
    writer.writerow([f"Gerado em: {datetime.now().strftime('%d/%m/%Y %H:%M')}", f"Período: {nome_periodo}"])
    writer.writerow([])
    writer.writerow(["ID", "Data", "Cliente / Empresa", "Contato", "Descrição / Produtos", "Tipo", "Status", "Valor (R$)", "Próx. Recompra"])

    total_pago = 0.0
    total_pendente = 0.0

    for r in registros:
        if r.tipo == "venda" and r.status_pagamento == "pago":
            total_pago += r.valor
        elif r.tipo == "venda" and r.status_pagamento == "pendente":
            total_pendente += r.valor

        writer.writerow([
            r.id,
            r.criado_em.strftime("%d/%m/%Y"),
            r.cliente_nome,
            r.contato_cliente or "-",
            r.descricao,
            "Venda" if r.tipo == "venda" else "Orçamento",
            r.status_pagamento.capitalize(),
            f"{r.valor:.2f}".replace(".", ","),
            r.proxima_recompra.strftime("%d/%m/%Y") if r.proxima_recompra else "-",
        ])

    writer.writerow([])
    writer.writerow(["RESUMO DO PERÍODO", "", "", "", "", "", "Total Recebido (Pago)", f"{total_pago:.2f}".replace(".", ",")])
    writer.writerow(["", "", "", "", "", "", "Total a Receber (Pendente)", f"{total_pendente:.2f}".replace(".", ",")])

    nome_arquivo = f"financeiro_vtemperos_{nome_periodo}.csv"
    return Response(
        output.getvalue(),
        mimetype="text/csv; charset=utf-8",
        headers={"Content-Disposition": f"attachment; filename={nome_arquivo}"},
    )


@admin_bp.route("/financeiro/<int:venda_id>/status", methods=["POST"])
@login_obrigatorio
def atualizar_venda(venda_id):
    registro = Venda.query.get_or_404(venda_id)
    novo_tipo = request.form.get("tipo", registro.tipo)
    novo_status = request.form.get("status_pagamento", registro.status_pagamento)

    if novo_tipo in ("venda", "orcamento"):
        registro.tipo = novo_tipo
    if novo_status in ("pago", "pendente", "cancelado"):
        registro.status_pagamento = novo_status

    db.session.commit()
    flash("Lançamento atualizado!", "sucesso")
    return redirect(url_for("admin.financeiro"))


@admin_bp.route("/financeiro/<int:venda_id>/pdf")
@login_obrigatorio
def venda_pdf(venda_id):
    """Gera proposta comercial / recibo em PDF profissional com 1 clique."""
    registro = Venda.query.get_or_404(venda_id)
    config_site = ConfiguracaoSite.obter_todas()
    validade = (datetime.now() + timedelta(days=7)).strftime("%d/%m/%Y")
    return render_template(
        "admin/orcamento_pdf.html",
        registro=registro,
        config_site=config_site,
        validade=validade,
    )


@admin_bp.route("/financeiro/<int:venda_id>/excluir", methods=["POST"])
@login_obrigatorio
def excluir_venda(venda_id):
    registro = Venda.query.get_or_404(venda_id)
    db.session.delete(registro)
    db.session.commit()
    flash("Lançamento removido.", "sucesso")
    return redirect(url_for("admin.financeiro"))