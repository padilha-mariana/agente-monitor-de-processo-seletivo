name: Monitor de Concursos e Processos Seletivos

on:
  schedule:
    # 11:00 UTC = 08:00 BRT | 21:00 UTC = 18:00 BRT
    - cron: "0 11,21 * * *"
  workflow_dispatch: # Permite rodar manualmente pelo botão no GitHub

permissions:
  contents: write

jobs:
  check-sites:
    runs-on: ubuntu-latest
    steps:
      - name: Clonar repositório (compatível com SHA-256)
        run: |
          git clone --depth 1 https://x-access-token:${{ github.token }}@github.com/${{ github.repository }}.git .

      - name: Configurar Python
        uses: actions/setup-python@v5
        with:
          python-version: "3.11"

      - name: Instalar dependências
        run: pip install -r requirements.txt

      - name: Instalar Chromium (Playwright)
        run: playwright install --with-deps chromium

      - name: Executar monitor
        env:
          EMAIL_USER: ${{ secrets.EMAIL_USER }}
          EMAIL_PASS: ${{ secrets.EMAIL_PASS }}
          EMAIL_TO: ${{ secrets.EMAIL_TO }}
        run: python monitor.py

      - name: Salvar estado atualizado (state.json)
        run: |
          if [ -f state.json ]; then
            git config user.name "github-actions[bot]"
            git config user.email "github-actions[bot]@users.noreply.github.com"
            git add state.json
            git diff --staged --quiet || (git commit -m "chore: atualiza state.json" && git push)
          fi
