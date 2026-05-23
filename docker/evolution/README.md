# Evolution API (Docker)

A imagem `atendai/evolution-api:latest` (v2) **precisa de PostgreSQL + Redis**. Sem isso o container morre com:

`Error: Database provider invalid.`

## Subir

```bash
cd ~/scraping-ap/docker/evolution
docker rm -f evolution-api 2>/dev/null
docker compose up -d
docker compose logs -f evolution-api
```

Aguarde log sem erro. API em: http://localhost:8081

## Criar instância WhatsApp

```bash
curl -X POST "http://localhost:8081/instance/create" \
  -H "apikey: minha_chave_secreta_123" \
  -H "Content-Type: application/json" \
  -d '{"instanceName":"imoveis-salvador","integration":"WHATSAPP-BAILEYS","qrcode":true}'
```

Se retornar **403 "already in use"**, a instância já existe — ignore o create.

### Conectar (QR) — use o Manager

O `curl .../connect` costuma retornar `{"count":0}`. O QR aparece no painel web:

1. Abra no navegador: **http://localhost:8081/manager**
2. Informe a API key: `minha_chave_secreta_123`
3. Clique na instância `imoveis-salvador` → **Connect** / **Conectar**
4. Escaneie o QR com WhatsApp → Aparelhos conectados → Conectar aparelho

Confirme conexão:

```bash
curl "http://localhost:8081/instance/connectionState/imoveis-salvador" \
  -H "apikey: minha_chave_secreta_123"
```

Deve retornar `"state":"open"`.

### QR Code vazio no Manager

Causa comum: versão do WhatsApp Web desatualizada no Docker.

1. Reinicie com as variáveis de QR no `docker-compose.yml` (já incluídas):
   ```bash
   cd ~/scraping-ap/docker/evolution
   docker compose down
   docker compose up -d
   ```
2. No Manager: **DISCONNECT** → aguarde 10s → **Get QR Code**
3. Se ainda vazio, atualize `CONFIG_SESSION_PHONE_VERSION` com versão recente em
   https://wppconnect.io/pt-BR/whatsapp-versions/ e rode `docker compose up -d` de novo.

**Alternativa — código de pareamento (sem QR):**

No celular: WhatsApp → Aparelhos conectados → Conectar com número de telefone.

No terminal (use seu número com DDI 55):

```bash
curl "http://localhost:8081/instance/connect/imoveis-salvador?number=5571991472989" \
  -H "apikey: minha_chave_secreta_123"
```

Se retornar `pairingCode`, digite no WhatsApp.

## `.env` do projeto scraping-ap

```env
EVOLUTION_API_URL=http://localhost:8081
EVOLUTION_API_KEY=minha_chave_secreta_123
EVOLUTION_INSTANCE=imoveis-salvador
WHATSAPP_TARGET=5571XXXXXXXXX
```

## Parar

```bash
docker compose down
```
