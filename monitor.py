import json
import os
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from urllib.parse import urljoin
import requests
from bs4 import BeautifulSoup

URLS_FILE = "urls.json"
STATE_FILE = "state.json"

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    )
}

def load_json(path, default):
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    return default

def save_json(path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

def fetch_links(url):
    resp = requests.get(url, headers=HEADERS, timeout=25)
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "html.parser")

    # Remove menus e rodapé para reduzir ruído
    for tag in soup(["script", "style", "nav", "footer"]):
        tag.decompose()

    items = {}
    for a in soup.find_all("a", href=True):
        text = " ".join(a.get_text(" ", strip=True).split())
        href = urljoin(url, a["href"].strip())
        if not text or len(text) < 5:
            continue
        if href.startswith(("javascript:", "mailto:", "tel:", "#")):
            continue
        # Usa a URL como chave para evitar falsos positivos de espaçamento
        items[href] = text[:180]
    return items

def send_email(updates):
    smtp_user = os.environ["EMAIL_USER"]
    smtp_pass = os.environ["EMAIL_PASS"]
    recipients = [e.strip() for e in os.environ["EMAIL_TO"].split(",") if e.strip()]

    subject = f"🔔 Atualização em {len(updates)} concurso(s)/processo(s)"

    html_parts = [
        "<h2>Novidades detectadas nos sites monitorados</h2>",
        "<p>Foram encontrados novos links ou documentos:</p>"
    ]
    for item in updates:
        html_parts.append(f"<h3>{item['nome']}</h3>")
        html_parts.append(f"<p><a href='{item['url']}'>Abrir página oficial</a></p><ul>")
        for link, label in item["novos"].items():
            html_parts.append(f"<li><a href='{link}'>{label}</a></li>")
        html_parts.append("</ul><hr>")

    body_html = "\n".join(html_parts)

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = smtp_user
    msg["To"] = ", ".join(recipients)
    msg.attach(MIMEText(body_html, "html", "utf-8"))

    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
        server.login(smtp_user, smtp_pass)
        server.sendmail(smtp_user, recipients, msg.as_string())

def main():
    targets = load_json(URLS_FILE, [])
    state = load_json(STATE_FILE, {})
    updates = []

    for target in targets:
        nome = target["nome"]
        url = target["url"]
        try:
            current_links = fetch_links(url)
        except Exception as e:
            print(f"[ERRO] {nome} ({url}): {e}")
            continue

        # Primeira vez monitorando essa URL: salva a base sem enviar e-mail
        if url not in state:
            state[url] = current_links
            print(f"[BASE CRIADA] {nome}: {len(current_links)} links salvos.")
            continue

        previous_links = state[url]
        novos = {
            href: text for href, text in current_links.items()
            if href not in previous_links
        }

        if novos:
            print(f"[NOVIDADE] {nome}: {len(novos)} novo(s) link(s).")
            updates.append({"nome": nome, "url": url, "novos": novos})
            state[url] = current_links
        else:
            print(f"[SEM ALTERAÇÃO] {nome}")

    save_json(STATE_FILE, state)

    if updates:
        send_email(updates)
        print("E-mail de alerta enviado com sucesso.")

if __name__ == "__main__":
    main()
