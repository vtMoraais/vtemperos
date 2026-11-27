/**
 * Controla o carrossel unificado do catálogo:
 * - Filtra por "Mais Vendidos", "Novidades", "Todos" ou Segmento específico
 * - Busca instantânea (Live Search) por nome ou descrição
 * - Permite arrastar o carrossel para o lado com o mouse
 */

document.addEventListener("DOMContentLoaded", () => {
    const botoesFiltro = document.querySelectorAll("[data-filtro-segmento]");
    const itensCarrossel = document.querySelectorAll(".item-carrossel-catalogo");
    const inputBusca = document.getElementById("busca-catalogo");
    const track = document.getElementById("track-catalogo-principal");
    const avisoVazio = document.getElementById("aviso-sem-produtos");

    if (!botoesFiltro.length || !itensCarrossel.length) return;

    let filtroAtual = "mais-vendidos";

    function aplicarFiltros() {
        const termo = (inputBusca ? inputBusca.value : "").trim().toLowerCase();
        let visiveis = 0;

        itensCarrossel.forEach((item) => {
            const card = item.querySelector(".card-produto");
            if (!card) return;

            const nome = card.getAttribute("data-nome") || "";
            const desc = card.getAttribute("data-descricao") || "";
            const segmentosCard = (card.getAttribute("data-segmentos") || "").split(",");
            const ehMaisPedido = card.getAttribute("data-mais-pedido") === "true";
            const ehNovidade = card.getAttribute("data-novidade") === "true";

            const bateTexto = !termo || nome.includes(termo) || desc.includes(termo);

            // Se o usuário estiver digitando na busca, pesquisa em todos os produtos
            const bateCategoria =
                termo.length > 0 ||
                filtroAtual === "todos" ||
                (filtroAtual === "mais-vendidos" && ehMaisPedido) ||
                (filtroAtual === "novidades" && ehNovidade) ||
                segmentosCard.includes(filtroAtual);

            if (bateTexto && bateCategoria) {
                item.classList.remove("hidden");
                visiveis++;
            } else {
                item.classList.add("hidden");
            }
        });

        if (avisoVazio) {
            avisoVazio.classList.toggle("hidden", visiveis > 0);
        }

        if (track) {
            track.scrollTo({ left: 0, behavior: "smooth" });
        }
    }

    botoesFiltro.forEach((botao) => {
        botao.addEventListener("click", () => {
            filtroAtual = botao.getAttribute("data-filtro-segmento");
            if (inputBusca) inputBusca.value = "";

            botoesFiltro.forEach((b) => b.classList.remove("btn-segmento-ativo"));
            botao.classList.add("btn-segmento-ativo");

            aplicarFiltros();
        });
    });

    if (inputBusca) {
        inputBusca.addEventListener("input", aplicarFiltros);
    }

    const botaoInicial = document.querySelector(".btn-segmento-ativo[data-filtro-segmento]");
    if (botaoInicial) {
        filtroAtual = botaoInicial.getAttribute("data-filtro-segmento");
        aplicarFiltros();
    }

    // Arrastar com o mouse no desktop
    if (track) {
        let arrastando = false;
        let inicioX = 0;
        let scrollInicial = 0;

        track.addEventListener("mousedown", (e) => {
            arrastando = true;
            track.classList.add("cursor-grabbing");
            inicioX = e.pageX - track.offsetLeft;
            scrollInicial = track.scrollLeft;
        });

        track.addEventListener("mouseleave", () => {
            arrastando = false;
            track.classList.remove("cursor-grabbing");
        });

        track.addEventListener("mouseup", () => {
            arrastando = false;
            track.classList.remove("cursor-grabbing");
        });

        track.addEventListener("mousemove", (e) => {
            if (!arrastando) return;
            e.preventDefault();
            const x = e.pageX - track.offsetLeft;
            track.scrollLeft = scrollInicial - (x - inicioX) * 1.5;
        });
    }
});