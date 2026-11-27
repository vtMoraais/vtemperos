from urllib.parse import quote
from flask import current_app


def gerar_link_whatsapp(lead, produto_nome=None, peso_escolhido=None, observacao=None):
    """
    Monta uma mensagem comercial estruturada com os dados do cliente
    e retorna a URL completa para redirecionamento ao WhatsApp do vendedor.
    """
    numero_vendedor = current_app.config.get("WHATSAPP_NUMBER", "5511999999999")

    linhas = [
        "Olá, equipe *VTemperos*! Gostaria de solicitar um orçamento / tabela de preços.",
        "",
        f"*Nome:* {lead.nome}",
        f"*Empresa:* {lead.empresa}",
    ]

    # Inclui o CNPJ apenas se o cliente tiver preenchido (campo opcional)
    if lead.cnpj:
        linhas.append(f"*CNPJ:* {lead.cnpj}")

    linhas.append(f"*Endereço:* {lead.endereco}")
    linhas.append(f"*Contato:* {lead.contato}")

    # Se o pedido veio da página de um tempero específico, já destaca o item
    if produto_nome:
        linhas.append("")
        linhas.append(f"*Interesse:* {produto_nome}")
        if peso_escolhido:
            linhas.append(f"*Embalagem desejada:* {peso_escolhido}")

    if observacao:
        linhas.append(f"*Observação:* {observacao}")

    mensagem_final = "\n".join(linhas)
    texto_codificado = quote(mensagem_final)

    return f"https://wa.me/{numero_vendedor}?text={texto_codificado}"