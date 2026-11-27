/**
 * Carrinho de Cotação Flutuante (Lista de Pedido Rápida)
 * Acumula temperos, pesos e quantidades para enviar em uma única mensagem no WhatsApp.
 */

const CHAVE_CARRINHO = "vtemperos_carrinho_cotacao";

function lerCarrinho() {
    try {
        return JSON.parse(localStorage.getItem(CHAVE_CARRINHO)) || [];
    } catch {
        return [];
    }
}

function salvarCarrinho(itens) {
    localStorage.setItem(CHAVE_CARRINHO, JSON.stringify(itens));
    atualizarUICarrinho();
}

function adicionarAoCarrinho(nome, pesosTexto) {
    const pesos = (pesosTexto || "250g, 500g, 1kg").split(",").map((p) => p.trim()).filter(Boolean);
    const pesoPadrao = pesos[pesos.length - 1] || "1kg";

    const itens = lerCarrinho();
    const existente = itens.find((i) => i.nome === nome && i.peso === pesoPadrao);

    if (existente) {
        existente.qtd += 1;
    } else {
        itens.push({ nome, peso: pesoPadrao, pesosDisponiveis: pesos, qtd: 1 });
    }

    salvarCarrinho(itens);
}

function atualizarUICarrinho() {
    const itens = lerCarrinho();
    const btnFlutuante = document.getElementById("btn-abrir-carrinho");
    const contador = document.getElementById("contador-carrinho");
    const lista = document.getElementById("lista-itens-carrinho");

    const totalQtd = itens.reduce((acc, item) => acc + item.qtd, 0);

    if (btnFlutuante && contador) {
        contador.textContent = totalQtd;
        btnFlutuante.classList.toggle("hidden", totalQtd === 0);
    }

    if (!lista) return;

    if (itens.length === 0) {
        lista.innerHTML = `<p class="text-center text-slate-400 py-10">Sua lista de cotação está vazia.</p>`;
        return;
    }

    lista.innerHTML = itens.map((item, idx) => `
        <div class="bg-slate-50 border border-slate-200 rounded-xl p-3.5 flex flex-col gap-2.5">
            <div class="flex items-start justify-between gap-2">
                <strong class="text-slate-900">${item.nome}</strong>
                <button type="button" onclick="removerItemCarrinho(${idx})" class="text-xs text-red-500 hover:underline font-semibold">Remover</button>
            </div>
            <div class="flex items-center justify-between gap-2">
                <select onchange="alterarPesoCarrinho(${idx}, this.value)" class="border border-slate-300 rounded-lg px-2 py-1 text-xs bg-white">
                    ${item.pesosDisponiveis.map((p) => `<option value="${p}" ${p === item.peso ? "selected" : ""}>${p}</option>`).join("")}
                </select>
                <div class="flex items-center gap-2">
                    <button type="button" onclick="alterarQtdCarrinho(${idx}, -1)" class="w-7 h-7 rounded-lg bg-white border border-slate-300 font-bold hover:bg-slate-100">-</button>
                    <span class="font-bold w-6 text-center">${item.qtd}</span>
                    <button type="button" onclick="alterarQtdCarrinho(${idx}, 1)" class="w-7 h-7 rounded-lg bg-white border border-slate-300 font-bold hover:bg-slate-100">+</button>
                </div>
            </div>
        </div>
    `).join("");
}

window.removerItemCarrinho = (idx) => {
    const itens = lerCarrinho();
    itens.splice(idx, 1);
    salvarCarrinho(itens);
};

window.alterarPesoCarrinho = (idx, novoPeso) => {
    const itens = lerCarrinho();
    if (itens[idx]) {
        itens[idx].peso = novoPeso;
        salvarCarrinho(itens);
    }
};

window.alterarQtdCarrinho = (idx, delta) => {
    const itens = lerCarrinho();
    if (!itens[idx]) return;
    itens[idx].qtd += delta;
    if (itens[idx].qtd <= 0) itens.splice(idx, 1);
    salvarCarrinho(itens);
};

document.addEventListener("DOMContentLoaded", () => {
    const btnAbrir = document.getElementById("btn-abrir-carrinho");
    const btnFechar = document.getElementById("btn-fechar-carrinho");
    const overlay = document.getElementById("modal-carrinho-overlay");
    const btnLimpar = document.getElementById("btn-limpar-carrinho");
    const btnEnviar = document.getElementById("btn-enviar-lista-whatsapp");

    document.querySelectorAll("[data-adicionar-cotacao]").forEach((btn) => {
        btn.addEventListener("click", () => {
            const nome = btn.getAttribute("data-produto-nome");
            const pesos = btn.getAttribute("data-produto-pesos");
            adicionarAoCarrinho(nome, pesos);

            const textoOriginal = btn.textContent;
            btn.textContent = "✓ Adicionado";
            setTimeout(() => (btn.textContent = textoOriginal), 900);
        });
    });

    const fecharGaveta = () => {
        if (!overlay) return;
        overlay.classList.add("hidden");
        overlay.classList.remove("flex");
    };

    if (btnAbrir && overlay) {
        btnAbrir.addEventListener("click", () => {
            atualizarUICarrinho();
            overlay.classList.remove("hidden");
            overlay.classList.add("flex");
        });
    }

    if (btnFechar) btnFechar.addEventListener("click", fecharGaveta);
    if (overlay) {
        overlay.addEventListener("click", (e) => {
            if (e.target === overlay) fecharGaveta();
        });
    }

    if (btnLimpar) {
        btnLimpar.addEventListener("click", () => {
            salvarCarrinho([]);
            fecharGaveta();
        });
    }

    if (btnEnviar) {
        btnEnviar.addEventListener("click", () => {
            const itens = lerCarrinho();
            if (itens.length === 0) return;

            const resumo = itens.map((i) => `${i.qtd}x ${i.nome} (${i.peso})`).join(", ");
            fecharGaveta();

            if (typeof abrirModalOrcamento === "function") {
                abrirModalOrcamento(`Lista de Cotação: ${resumo}`, "");
            }
        });
    }

    atualizarUICarrinho();
});