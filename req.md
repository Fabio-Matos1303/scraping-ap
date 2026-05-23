# Documento de Levantamento de Requisitos - Script de Monitoramento de Imóveis

## 1. Introdução

Este documento detalha os requisitos funcionais e não funcionais para o desenvolvimento de um script em Python. O objetivo principal do script é monitorar sites de compra e aluguel de imóveis, coletar informações sobre apartamentos ou casas com aluguel inferior a R$ 2.000,00 em localizações específicas, armazenar esses dados de forma idempotente em um banco de dados relacional e enviar notificações via WhatsApp (utilizando a Evolution API) quando novos imóveis que atendam aos critérios forem encontrados ou quando o valor de um imóvel já notificado sofrer uma queda.

## 2. Requisitos Funcionais

Os requisitos funcionais descrevem as funcionalidades que o sistema deve oferecer.

### 2.1. Web Scraping de Imóveis

- **RF001**: O script deve ser capaz de realizar web scraping em diversos sites de compra e aluguel de imóveis no Brasil (e.g., Zap Imóveis, Viva Real, Imovelweb, QuintoAndar) [1] [2] [3] [4] [5].
- **RF002**: O script deve coletar as seguintes informações para cada anúncio de imóvel:
  - Link do anúncio original.
  - Status da moradia (e.g., disponível, alugado, vendido).
  - Valor do aluguel.
  - Localização (endereço completo ou bairro/cidade).
  - ID único do anúncio (se disponível no site ou gerado).
  - Outras informações importantes (e.g., número de quartos, área, tipo de imóvel).
- **RF003**: O script deve filtrar os anúncios para incluir apenas imóveis com valor de aluguel inferior a R$ 2.000,00.
- **RF004**: O script deve permitir a configuração de localizações específicas para a busca de imóveis.

### 2.2. Armazenamento de Dados

- **RF005**: O script deve utilizar um banco de dados relacional para armazenar as informações dos imóveis.
- **RF006**: O armazenamento dos anúncios deve ser idempotente, garantindo que um mesmo anúncio não seja armazenado ou processado múltiplas vezes, a menos que haja uma alteração relevante (e.g., queda de preço).
- **RF007**: O banco de dados deve conter, no mínimo, os seguintes campos para cada imóvel:
  - `id_anuncio` (chave primária, identificador único do anúncio).
  - `link_anuncio` (URL do anúncio).
  - `status_moradia` (e.g., 'disponível', 'alugado').
  - `valor_aluguel` (valor numérico do aluguel).
  - `localizacao` (texto).
  - `data_primeira_captura` (data em que o anúncio foi visto pela primeira vez).
  - `data_ultima_atualizacao` (data da última vez que o anúncio foi atualizado).
  - `valor_anterior` (valor do aluguel na captura anterior, para identificar quedas).
  - `notificado` (booleano, indica se o anúncio já foi enviado ao usuário).
  - `outras_informacoes` (campo de texto para dados adicionais).

### 2.3. Lógica de Notificação

- **RF008**: O script deve enviar uma notificação para um imóvel se, e somente se:
  - O imóvel cumprir os requisitos de valor e localização.
  - O imóvel não tiver sido enviado antes (primeira vez que atende aos critérios).
  - O imóvel tiver sido enviado antes, mas seu valor de aluguel sofreu uma queda em relação à última captura.

### 2.4. Integração com WhatsApp

- **RF009**: O script deve utilizar a Evolution API para enviar mensagens de notificação via WhatsApp [6] [7] [8].
- **RF010**: As mensagens de notificação devem conter o link do anúncio e as informações relevantes do imóvel (e.g., valor, localização, número de quartos).

### 2.5. Agendamento

- **RF011**: O script deve ser projetado para rodar automaticamente várias vezes ao dia no computador pessoal do usuário.

## 3. Requisitos Não Funcionais

Os requisitos não funcionais descrevem como o sistema deve operar.

### 3.1. Performance

- **RNF001**: O script deve ser eficiente na varredura dos sites, minimizando o tempo de execução para cada ciclo de busca.
- **RNF002**: O processamento e armazenamento dos dados no banco de dados devem ser rápidos para não impactar a performance geral.

### 3.2. Confiabilidade

- **RNF003**: O script deve possuir tratamento de erros robusto para falhas de web scraping (e.g., sites fora do ar, mudanças na estrutura HTML).
- **RNF004**: O script deve tratar falhas na comunicação com a Evolution API e no banco de dados, com mecanismos de retry ou log de erros.

### 3.3. Manutenibilidade

- **RNF005**: O código-fonte deve ser escrito em Python, ser modular, legível e bem comentado.
- **RNF006**: A configuração de sites, localizações e credenciais da API deve ser externa ao código (e.g., arquivo de configuração).

### 3.4. Segurança

- **RNF007**: As credenciais da Evolution API e do banco de dados devem ser armazenadas de forma segura (e.g., variáveis de ambiente, arquivo `.env`).
- **RNF008**: O script deve respeitar as políticas de uso dos sites de imóveis para evitar bloqueios (e.g., uso de delays, user-agents).

### 3.5. Implantação

- **RNF009**: O banco de dados deve ser minimalista e, preferencialmente, compatível com Docker para facilitar a implantação e gerenciamento.

## 4. Stack Tecnológica Sugerida

- **Linguagem de Programação**: Python 3.x
- **Web Scraping**: Bibliotecas como `requests` para requisições HTTP e `BeautifulSoup` ou `lxml` para parsing HTML. Para cenários mais complexos, `Scrapy` pode ser considerado.
- **Banco de Dados**: `SQLite` para uma solução minimalista e embarcada, ou `PostgreSQL`/`MySQL` com Docker para maior robustez e escalabilidade.
- **ORM**: `SQLAlchemy` para interação com o banco de dados.
- **Agendamento**: `APScheduler` ou `Cron` (no Linux) / `Task Scheduler` (no Windows) para agendamento de tarefas.
- **API WhatsApp**: `Evolution API` (via requisições HTTP).
- **Gerenciamento de Dependências**: `pip` e `venv`.

## 5. Referências

[1] [Web Scraping de site de imóveis com python. : r/brdev](https://www.reddit.com/r/brdev/comments/12vrsns/web_scraping_de_site_de_im%C3%B3veis_com_python/)
[2] [Imovelweb Property Search Scraper](https://apify.com/ecomscrape/imovelweb-property-search-scraper)
[3] [Encontrando o apartamento ideal (Como um Hacker)](https://adamante.com.br/encontrando-o-apartamento-ideal-como-um-hacker/)
[4] [9 sites para alugar ou comprar imóvel no Brasil](https://imoveis.estadao.com.br/aluguel/7-melhores-sites-para-alugar-imovel/)
[5] [Viva Real Imóveis](https://play.google.com/store/apps/details?id=com.project.vivareal&hl=pt_BR)
[6] [Evolution API is an open-source WhatsApp integration API](https://github.com/evolution-foundation/evolution-api)
[7] [Send Status - Evolution API Documentation](https://docs.evoapicloud.com/api-reference/message-controller/send-status)
[8] [Send whatsapp message | Evolution API v2 - Questions](https://community.n8n.io/t/send-whatsapp-message-evolution-api-v2/92235)