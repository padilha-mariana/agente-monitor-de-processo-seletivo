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


def extrair_links(url):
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
        page.wait_for_timeout(3000)  # Aguarda carregamento dinâmico (JS)
        html = page.content()
        browser.close()

    soup = BeautifulSoup(html, "html.parser")
    links = {}
    for a in soup.find_all("a", href=True):
        href = a["href"].strip()
        if not href or href.startswith("javascript:") or href.startswith("mailto:"):
            continue
        link_completo = urljoin(url, href)
        texto = " ".join(a.get_text(strip=True).split()) or link_completo
        links[link_completo] = texto
    return links


def enviar_email(assunto, corpo):
    email_user = os.environ.get("EMAIL_USER")
    email_pass = os.environ.get("EMAIL_PASS")
    email_to = os.environ.get("EMAIL_TO")

    if not (email_user and email_pass and email_to):
        print("Variáveis de e-mail não configuradas. Pulando envio.")
        return

    destinatarios = [e.strip() for e in email_to.split(",") if e.strip()]
    msg = MIMEText(corpo, "plain", "utf-8")
    msg["Subject"] = assunto
    msg["From"] = email_user
    msg["To"] = ", ".join(destinatarios)

    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
        server.login(email_user, email_pass)
        server.sendmail(email_user, destinatarios, msg.as_string())
    print("E-mail enviado com sucesso!")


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
            links_atuais = extrair_links(url)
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
            print(f"Primeira captura salva para {nome}: {len(links_atuais)} links.")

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
