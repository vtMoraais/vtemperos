/**
 * Gerencia o Modal de Orçamento, o Formulário Inline de Identificação
 * e o botão de Copiar Texto para WhatsApp.
 */

const CHAVE_CLIENTE_LOCAL = "vtemperos_cliente_identificado";

function lerClienteLocal() {
    try {
        return JSON.parse(localStorage.getItem(CHAVE_CLIENTE_LOCAL)) || null;
    } catch {
        return null;
    }
}

function salvarClienteLocal(dados) {
    localStorage.setItem(CHAVE_CLIENTE_LOCAL, JSON.stringify(dados));
}

function preencherCamposSalvos() {
    const cliente = lerClienteLocal();
    if (!cliente) return;

    const mapaCampos = [
        ["lead-nome", cliente.nome],
        ["lead-empresa", cliente.empresa],
        ["lead-contato", cliente.contato],
        ["lead-endereco", cliente.endereco],
        ["inline-nome", cliente.nome],
        ["inline-empresa", cliente.empresa],
        ["inline-contato", cliente.contato],
        ["inline-endereco", cliente.endereco],
    ];

    mapaCampos.forEach(([id, valor]) => {
        const el = document.getElementById(id);
        if (el && valor && !el.value) el.value = valor;
    });
}

function abrirModalOrcamento(produtoOuLista = "", observacao = "") {
    const modal = document.getElementById("modal-lead") || document.getElementById("modal-orcamento");
    if (!modal) return;

    preencherCamposSalvos();

    const campoInteresse =
        document.getElementById("lead-interesse") ||
        document.getElementById("lead-produto") ||
        modal.querySelector("[name='interesse']");

    if (campoInteresse && produtoOuLista) {
        campoInteresse.value = observacao ? `${produtoOuLista} (${observacao})` : produtoOuLista;
    }

    modal.classList.remove("hidden");
    modal.classList.add("flex");
}

window.abrirModalOrcamento = abrirModalOrcamento;

document.addEventListener("DOMContentLoaded", () => {
    preencherCamposSalvos();

    const modal = document.getElementById("modal-lead") || document.getElementById("modal-orcamento");
    const btnFechar = document.getElementById("btn-fechar-modal") || modal?.querySelector("[data-fechar-modal]");

    document.querySelectorAll("[data-abrir-orcamento]").forEach((btn) => {
        btn.addEventListener("click", () => {
            const produto = btn.getAttribute("data-produto") || "";
            abrirModalOrcamento(produto);
        });
    });

    const fecharModal = () => {
        if (!modal) return;
        modal.classList.add("hidden");
        modal.classList.remove("flex");
    };

    if (btnFechar) btnFechar.addEventListener("click", fecharModal);
    if (modal) {
        modal.addEventListener("click", (e) => {
            if (e.target === modal) fecharModal();
        });
    }

    // Envio do Modal de Orçamento
    const formModal = document.getElementById("form-modal-lead") || modal?.querySelector("form");
    if (formModal) {
        formModal.addEventListener("submit", async (e) => {
            e.preventDefault();

            const payload = {
                nome: (document.getElementById("lead-nome")?.value || formModal.querySelector("[name='nome']")?.value || "").trim(),
                empresa: (document.getElementById("lead-empresa")?.value || formModal.querySelector("[name='empresa']")?.value || "").trim(),
                contato: (document.getElementById("lead-contato")?.value || formModal.querySelector("[name='contato']")?.value || "").trim(),
                endereco: (document.getElementById("lead-endereco")?.value || formModal.querySelector("[name='endereco']")?.value || "").trim(),
                interesse: (
                    document.getElementById("lead-interesse")?.value ||
                    document.getElementById("lead-produto")?.value ||
                    formModal.querySelector("[name='interesse']")?.value ||
                    "Cotação pelo site"
                ).trim(),
            };

            try {
                const resp = await fetch("/api/leads", {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify(payload),
                });
                const res = await resp.json();

                if (res.sucesso) {
                    salvarClienteLocal(res.lead);

                    // Preenche caixa de copiar/colar caso exista no modal
                    const areaTexto = document.getElementById("texto-copiar-whatsapp") || modal.querySelector("textarea[readonly]");
                    const boxCopiar = document.getElementById("box-copiar-mensagem");
                    if (areaTexto) areaTexto.value = res.mensagem;
                    if (boxCopiar) boxCopiar.classList.remove("hidden");

                    window.open(res.whatsapp_url, "_blank", "noopener");
                } else {
                    alert(res.erro || "Não foi possível gerar o orçamento.");
                }
            } catch {
                alert("Erro de conexão ao enviar pedido.");
            }
        });
    }

    // Botão Copiar Texto no Modal
    const btnCopiar = document.getElementById("btn-copiar-whatsapp") || document.querySelector("[data-copiar-mensagem]");
    if (btnCopiar) {
        btnCopiar.addEventListener("click", async () => {
            const areaTexto = document.getElementById("texto-copiar-whatsapp") || modal?.querySelector("textarea");
            if (!areaTexto || !areaTexto.value) return;

            try {
                await navigator.clipboard.writeText(areaTexto.value);
            } catch {
                areaTexto.select();
                document.execCommand("copy");
            }

            const original = btnCopiar.textContent;
            btnCopiar.textContent = "✓ Texto copiado!";
            setTimeout(() => (btnCopiar.textContent = original), 1800);
        });
    }

    // Envio do Formulário Inline ("Identifique sua Empresa" no final da Home)
    const formInline = document.getElementById("form-lead-inline");
    if (formInline) {
        formInline.addEventListener("submit", async (e) => {
            e.preventDefault();

            const payload = {
                nome: document.getElementById("inline-nome")?.value.trim() || "",
                empresa: document.getElementById("inline-empresa")?.value.trim() || "",
                contato: document.getElementById("inline-contato")?.value.trim() || "",
                endereco: document.getElementById("inline-endereco")?.value.trim() || "",
                interesse: "Identificação de empresa pelo site",
            };

            try {
                const resp = await fetch("/api/leads", {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify(payload),
                });
                const res = await resp.json();

                if (res.sucesso) {
                    salvarClienteLocal(res.lead);
                    const feedback = document.getElementById("feedback-inline");
                    if (feedback) {
                        feedback.textContent = `✓ Dados de ${res.lead.empresa} salvos! Redirecionando para o WhatsApp...`;
                        feedback.classList.remove("hidden");
                    }
                    window.open(res.whatsapp_url, "_blank", "noopener");
                } else {
                    alert(res.erro || "Preencha os campos obrigatórios.");
                }
            } catch {
                alert("Erro de conexão ao salvar dados.");
            }
        });
    }
});