# Monitor de Imóveis — Salvador

Monitora apartamentos para alugar em Salvador (≤ R$ 2.000) em 5 portais, persiste em SQLite e notifica via WhatsApp (Evolution API).

## Portais

- Chaves na Mão
- QuintoAndar
- Netimóveis
- OLX
- Zap Imóveis

Bairros prioritários (Ondina, Federação, Centenário, Barra, etc.) recebem destaque `⭐` na mensagem — **todos** os imóveis dentro do preço são notificados.

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m src.main setup          # baixa Chromium (~300MB)
cp .env.example .env
# Edite .env com credenciais Evolution API (ver abaixo)
```

### Evolution API (`.env`)

```env
EVOLUTION_API_URL=http://localhost:8081
EVOLUTION_API_KEY=sua_api_key
EVOLUTION_INSTANCE=imoveis-salvador
WHATSAPP_GROUP_NAME=Novo Ninho
```

Mensagens vão para o **grupo** pelo nome. Alternativa: `WHATSAPP_TARGET=120363...@g.us` (JID direto).

Listar grupos: `python -m src.main list-groups`

Sem Evolution configurado, o scrape funciona mas o WhatsApp não envia.

## Uso

```bash
# Raspar todos os portais
python -m src.main scrape

# Um portal só
python -m src.main scrape --site chavesnamao

# Sem enviar WhatsApp
python -m src.main scrape --dry-run

# Testar notificação
python -m src.main notify-test

# Agendador (08h, 12h, 18h, 22h)
python -m src.main run-scheduler
```

## Testes

```bash
pytest
```

## Configuração

- `config/sites.yaml` — URLs e limites por portal
- `config/locations.yaml` — bairros prioritários (só destaque)
- `.env` — banco, Evolution API, delays

## Problemas comuns

**`Executable doesn't exist` (Playwright)**  
Versão do pacote mudou; browsers antigos em `~/.cache/ms-playwright` não servem.

```bash
source .venv/bin/activate
python -m src.main setup
# ou: playwright install chromium
```

**Chaves na Mão: só ~15 imóveis**  
Site repete mesma página no SSR; paginação extra foi desativada.

**`Notification not sent`**  
Preencha `EVOLUTION_*` e `WHATSAPP_TARGET` no `.env`.
# scraping-ap
