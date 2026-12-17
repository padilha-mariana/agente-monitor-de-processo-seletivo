import hashlib
import json
import os
import smtplib
from email.mime.text import MIMEText
from urllib.parse import urljoin

from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright

URLS_FILE = "urls.json"
STATE_FILE = "state.json"


def carregar_json(caminho, padrao):
    if os.path.exists(caminho):
        with open(caminho, "r", encoding="utf-8") as f:
            return json.load(f)
    return padrao


def salvar_json(caminho, dados):
    with open(caminho, "w", encoding="utf-8") as f:
        json.dump(dados, f, ensure_ascii=False, indent=2)


def extrair_links_de_html(html, base_url):
    soup = BeautifulSoup(html, "html.parser")
    links = {}
    for a in soup.find_all("a", href=True):
        href = a["href"].strip()
        if not href or href.startswith("javascript:") or href.startswith("mailto:"):
            continue
        link_completo = urljoin(base_url, href)
        texto = " ".join(a.get_text(strip=True).split()) or link_completo
        links[link_completo] = texto
    return links


def extrair_conteudo(url):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            user_agent=(
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/120.0.0.0 Safari/537.36"
            )
        )
        page = context.new_page()
        page.goto(url, wait_until="networkidle", timeout=60000)
        page.wait_for_timeout(5000)  # Aguarda renderização completa do JS

        links = extrair_links_de_html(page.content(), url)

        # Verifica também se existem links dentro de iframes
        for frame in page.frames:
            if frame != page.main_frame:
                try:
                    frame_links = extrair_links_de_html(frame.content(), frame.url or url)
                    links.update(frame_links)
                except Exception:
                    pass

        # Fallback: se não encontrou links <a>, monitora o texto visível da página
        if not links:
            texto_visivel = " ".join(page.inner_text("body").split())
            if texto_visivel:
                hash_texto = hashlib.sha256(texto_visivel.encode("utf-8")).hexdigest()[:16]
                links[f"{url}#conteudo-{hash_texto}"] = f"Conteúdo da página ({len(texto_visivel)} caracteres)"

        browser.close()
    return links


def enviar_email(assunto, corpo):
    email_user = (os.environ.get("EMAIL_USER") or "").strip()
    email_pass = (os.environ.get("EMAIL_PASS") or "").replace(" ", "").strip()
    email_to = (os.environ.get("EMAIL_TO") or "").strip()

    if not (email_user and email_pass and email_to):
        print("Variáveis de e-mail não configuradas. Pulando envio.")
        return

    destinatarios = [e.strip() for e in email_to.split(",") if e.strip()]
    msg = MIMEText(corpo, "plain", "utf-8")
    msg["Subject"] = assunto
    msg["From"] = email_user
    msg["To"] = ", ".join(destinatarios)

    try:
        with smtplib.SMTP("smtp.gmail.com", 587, timeout=30) as server:
            server.ehlo()
            server.starttls()
            server.ehlo()
            server.login(email_user, email_pass)
            server.sendmail(email_user, destinatarios, msg.as_string())
        print("E-mail enviado com sucesso!")
    except Exception as e:
        print(f"Aviso: falha ao enviar e-mail ({e}). O state.json será salvo mesmo assim.")


def main():
    alvos = carregar_json(URLS_FILE, [])
    estado_anterior = carregar_json(STATE_FILE, {})
    novo_estado = {}
    novidades = []

    for alvo in alvos:
        nome = alvo.get("nome", alvo["url"])
        url = alvo["url"]
        print(f"Verificando: {nome} -> {url}")

        try:
            links_atuais = extrair_conteudo(url)
        except Exception as e:
            print(f"Erro ao acessar {url}: {e}")
            if url in estado_anterior:
                novo_estado[url] = estado_anterior[url]
            continue

        novo_estado[url] = links_atuais

        if url in estado_anterior:
            links_antigos = estado_anterior[url]
            novos = {
                k: v for k, v in links_atuais.items() if k not in links_antigos
            }
            if novos:
                novidades.append((nome, url, novos))
        else:
            print(f"Primeira captura salva para {nome}: {len(links_atuais)} itens.")

    salvar_json(STATE_FILE, novo_estado)

    if novidades:
        linhas = ["Foram detectadas atualizações nos processos seletivos:\n"]
        for nome, url, novos in novidades:
            linhas.append(f"=== {nome} ===")
            linhas.append(f"Página: {url}")
            for link, texto in novos.items():
                linhas.append(f"- {texto}: {link}")
            linhas.append("")
        enviar_email(
            assunto="Atualização em Processo Seletivo",
            corpo="\n".join(linhas),
        )
    else:
        print("Nenhuma novidade encontrada.")


if __name__ == "__main__":
    main()
