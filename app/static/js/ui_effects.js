/**
 * Controla os efeitos visuais, animações e responsividade:
 * 1. Menu mobile (abre/fecha no celular)
 * 2. Logo dinâmica na navbar (aparece quando o Hero sai da tela)
 * 3. Carrossel automático da seção "Sobre Nós"
 * 4. Botões de navegação + barra de progresso do Product Rail
 * 5. Scroll Reveal (entrada suave das seções ao rolar)
 * 6. Envio do formulário de mini-cadastro direto na página
 */

document.addEventListener("DOMContentLoaded", () => {
    iniciarMenuMobile();
    iniciarLogoDinamicaNavbar();
    iniciarCarrosselSobreNos();
    iniciarSetasCarrosselCatalogo();
    iniciarBarraProgressoRail();
    iniciarScrollReveal();
    iniciarFormularioInline();
});

function iniciarMenuMobile() {
    const btnMenu = document.getElementById("btn-menu-mobile");
    const menuMobile = document.getElementById("menu-mobile");

    if (!btnMenu || !menuMobile) return;

    btnMenu.addEventListener("click", () => {
        menuMobile.classList.toggle("hidden");
    });

    menuMobile.querySelectorAll(".link-mobile").forEach((link) => {
        link.addEventListener("click", () => {
            menuMobile.classList.add("hidden");
        });
    });
}

function iniciarLogoDinamicaNavbar() {
    const hero = document.getElementById("hero-principal");
    const navLogo = document.getElementById("navbar-logo");

    if (!hero || !navLogo) return;

    const observer = new IntersectionObserver(
        (entries) => {
            entries.forEach((entry) => {
                if (entry.isIntersecting) {
                    navLogo.classList.add("nav-logo-oculta");
                    navLogo.classList.remove("nav-logo-visivel");
                } else {
                    navLogo.classList.remove("nav-logo-oculta");
                    navLogo.classList.add("nav-logo-visivel");
                }
            });
        },
        { threshold: 0.15 }
    );

    observer.observe(hero);
}

function iniciarCarrosselSobreNos() {
    const slides = document.querySelectorAll(".sobre-slide");
    if (slides.length <= 1) return;

    let indiceAtual = 0;

    setInterval(() => {
        slides[indiceAtual].classList.add("opacity-0", "pointer-events-none");
        slides[indiceAtual].classList.remove("opacity-100");

        indiceAtual = (indiceAtual + 1) % slides.length;

        slides[indiceAtual].classList.remove("opacity-0", "pointer-events-none");
        slides[indiceAtual].classList.add("opacity-100");
    }, 4000);
}

function iniciarSetasCarrosselCatalogo() {
    document.querySelectorAll("[data-carrossel-btn]").forEach((btn) => {
        btn.addEventListener("click", () => {
            const alvoId = btn.getAttribute("data-alvo");
            const direcao = btn.getAttribute("data-carrossel-btn") === "next" ? 1 : -1;
            const track = document.getElementById(alvoId);

            if (track) {
                track.scrollBy({ left: direcao * 340, behavior: "smooth" });
            }
        });
    });
}

function iniciarBarraProgressoRail() {
    const track = document.getElementById("track-catalogo-principal");
    const barra = document.getElementById("rail-progress-bar");

    if (!track || !barra) return;

    const atualizarBarra = () => {
        const maxScroll = track.scrollWidth - track.clientWidth;
        if (maxScroll <= 0) {
            barra.style.width = "100%";
            return;
        }
        const percentual = Math.min(100, Math.max(15, (track.scrollLeft / maxScroll) * 100));
        barra.style.width = `${percentual}%`;
    };

    track.addEventListener("scroll", atualizarBarra, { passive: true });
    window.addEventListener("resize", atualizarBarra);

    // Atualiza também quando o usuário clica em qualquer aba de filtro
    document.querySelectorAll("[data-filtro-segmento]").forEach((btn) => {
        btn.addEventListener("click", () => setTimeout(atualizarBarra, 120));
    });

    atualizarBarra();
}

function iniciarScrollReveal() {
    const elementos = document.querySelectorAll(".reveal-on-scroll");
    if (!elementos.length) return;

    const observer = new IntersectionObserver(
        (entries, obs) => {
            entries.forEach((entry) => {
                if (entry.isIntersecting) {
                    entry.target.classList.add("is-visible");
                    obs.unobserve(entry.target);
                }
            });
        },
        { threshold: 0.1, rootMargin: "0px 0px -40px 0px" }
    );

    elementos.forEach((el) => observer.observe(el));
}

function iniciarFormularioInline() {
    const form = document.getElementById("form-lead-inline");
    if (!form) return;

    const dadosSalvos = localStorage.getItem("vtemperos_lead_dados");
    if (dadosSalvos) {
        try {
            const lead = JSON.parse(dadosSalvos);
            if (lead.nome) document.getElementById("inline-nome").value = lead.nome;
            if (lead.empresa) document.getElementById("inline-empresa").value = lead.empresa;
            if (lead.endereco) document.getElementById("inline-endereco").value = lead.endereco;
            if (lead.contato) document.getElementById("inline-contato").value = lead.contato;
        } catch (erro) {
            console.warn("Erro ao ler cache do formulário inline:", erro);
        }
    }

    form.addEventListener("submit", async (evento) => {
        evento.preventDefault();

        const btn = document.getElementById("btn-inline-submit");
        const feedback = document.getElementById("feedback-inline");

        const payload = {
            token: localStorage.getItem("vtemperos_lead_token") || "",
            nome: document.getElementById("inline-nome").value.trim(),
            empresa: document.getElementById("inline-empresa").value.trim(),
            cnpj: "",
            endereco: document.getElementById("inline-endereco").value.trim(),
            contato: document.getElementById("inline-contato").value.trim(),
            observacao: "Cadastro feito pela seção principal do site",
        };

        try {
            btn.disabled = true;
            btn.textContent = "Salvando e abrindo WhatsApp...";

            const resposta = await fetch("/api/leads", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify(payload),
            });

            const resultado = await resposta.json();

            if (!resposta.ok || !resultado.sucesso) {
                throw new Error(resultado.erro || "Não foi possível salvar seus dados.");
            }

            localStorage.setItem("vtemperos_lead_token", resultado.lead.token);
            localStorage.setItem("vtemperos_lead_dados", JSON.stringify(resultado.lead));

            if (feedback) {
                feedback.textContent = `Pronto, ${resultado.lead.nome}! Seus dados foram salvos. Abrindo WhatsApp...`;
                feedback.classList.remove("hidden");
            }

            window.open(resultado.whatsapp_url, "_blank");
        } catch (erro) {
            alert(erro.message);
        } finally {
            btn.disabled = false;
            btn.textContent = "Salvar meus dados e falar no WhatsApp";
        }
    });
}