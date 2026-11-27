/**
 * Gerencia o reconhecimento do cliente recorrente sem necessidade de login.
 * Utiliza um token salvo no localStorage e validado via API Flask.
 */

const STORAGE_KEY_TOKEN = "vtemperos_lead_token";
const STORAGE_KEY_DADOS = "vtemperos_lead_dados";

document.addEventListener("DOMContentLoaded", () => {
    verificarClienteRecorrente();

    const btnNaoSouEu = document.getElementById("btn-nao-sou-eu");
    if (btnNaoSouEu) {
        btnNaoSouEu.addEventListener("click", limparReconhecimentoCliente);
    }
});

async function verificarClienteRecorrente() {
    const token = localStorage.getItem(STORAGE_KEY_TOKEN);
    if (!token) return;

    try {
        const resposta = await fetch(`/api/leads/${encodeURIComponent(token)}`);
        if (!resposta.ok) {
            // Se o token não existir mais no banco, limpa o cache local
            limparReconhecimentoCliente();
            return;
        }

        const resultado = await resposta.json();
        if (resultado.encontrado && resultado.lead) {
            // Atualiza o cache local e exibe o banner de boas-vindas
            localStorage.setItem(STORAGE_KEY_DADOS, JSON.stringify(resultado.lead));
            exibirBannerRetorno(resultado.lead);
        }
    } catch (erro) {
        console.warn("Não foi possível validar o cliente recorrente:", erro);
    }
}

function exibirBannerRetorno(lead) {
    const banner = document.getElementById("banner-retorno");
    const textoBoasVindas = document.getElementById("texto-boas-vindas");

    if (!banner || !textoBoasVindas) return;

    textoBoasVindas.innerHTML = `Olá, <strong>${lead.nome}</strong>, da <strong>${lead.empresa}</strong>! Que bom ver você por aqui novamente.`;
    banner.classList.remove("hidden");
}

function limparReconhecimentoCliente() {
    localStorage.removeItem(STORAGE_KEY_TOKEN);
    localStorage.removeItem(STORAGE_KEY_DADOS);

    const banner = document.getElementById("banner-retorno");
    if (banner) {
        banner.classList.add("hidden");
    }
}