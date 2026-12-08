# api-renave-digital

API da plataforma REVENDA DIGITAL: consultas veiculares, estoque RENAVE, comunicação de venda, emissão de NF-e, carteira pré-paga e painel administrativo.

Django 5.2 + Django REST Framework + PostgreSQL, gerenciado com [uv](https://docs.astral.sh/uv/).

## Rodar localmente

```bash
docker compose up -d
```

```bash
cp .env.example .env
```

Preencha `DJANGO_SECRET_KEY` e `VAULT_MASTER_KEY` no `.env`. Para gerar a chave do cofre:

```bash
uv run python -c "from vault.crypto import generate_master_key as g; print(g())"
```

```bash
uv run python manage.py migrate && uv run python manage.py seed_products
```

```bash
uv run python manage.py runserver 8010
```

Tarefas agendadas (em produção rodam como cron services; localmente, rode à mão quando precisar):

```bash
uv run python manage.py varrer_consultas && uv run python manage.py rotina_cobranca
```

Crie um acesso de administrador (entra no painel `/admin` do app):

```bash
uv run python manage.py createsuperuser
```

## Testes e qualidade

```bash
uv run pytest && uv run ruff check .
```

## Estrutura

| App | Responsabilidade |
|---|---|
| `config/` | Settings (base, dev, prod, test), URLs |
| `accounts` | Usuários, JWT com refresh em cookie, 2FA, LGPD (exportar/excluir dados) |
| `organizations` | Empresas, membros e papéis, clientes atendidos |
| `vault` | Certificados A1 cifrados (AES-256-GCM em envelope) |
| `wallet` | Carteira pré-paga, razão imutável, recargas, tabela de preços |
| `audit` | Trilha de auditoria |
| `integrations` | Clientes dos provedores, webhooks, consultas públicas de CNPJ/CEP |
| `consultas`, `renave`, `comunicacao`, `fiscal` | Módulos de negócio |
| `backoffice` | API do painel administrativo (`/api/admin/*`) |

Arquitetura e decisões: [docs/arquitetura.md](docs/arquitetura.md). Provedores: [docs/integracoes.md](docs/integracoes.md).

## Deploy no Railway

Todos os serviços usam o mesmo `Dockerfile`; o que muda é a configuração de cada um no Railway (*Settings → Deploy*). Não há worker nem Redis: as tarefas curtas rodam na própria requisição da API e as periódicas em cron services.

| Serviço | Start command | Cron schedule (UTC) | Pre-deploy | Healthcheck |
|---|---|---|---|---|
| API | `sh scripts/start-web.sh` | — | `sh scripts/release.sh` | `/api/health/live` |
| cron-consultas | `python manage.py varrer_consultas` | `*/5 * * * *` | — | — |
| cron-cobranca | `python manage.py rotina_cobranca` | `0 * * * *` | — | — |

1. **Novo projeto** no Railway → *Deploy from GitHub repo* → `api-renave-digital`. Esse primeiro serviço é a API.
2. **Adicione os bancos:** *New* → *Database* → **PostgreSQL**.
3. **Variáveis da API** (aba *Variables*):

   | Variável | Valor |
   |---|---|
   | `DATABASE_URL` | `${{Postgres.DATABASE_URL}}` |
   | `DJANGO_SECRET_KEY` | valor aleatório longo |
   | `VAULT_MASTER_KEY` | gere com o comando da seção "Rodar localmente" e **guarde uma cópia em local seguro** |
   | `DJANGO_ALLOWED_HOSTS` | `api.revendadigital.kaibez.com.br` |
   | `CORS_ALLOWED_ORIGINS` | `https://app.revendadigital.kaibez.com.br` |
   | `PUBLIC_API_URL` | `https://api.revendadigital.kaibez.com.br` |
   | `STOREFRONT_DOMAIN` | `revendadigital.kaibez.com.br` (libera o CORS dos sites `<loja>.revendadigital…`) |
   | `DJANGO_ADMIN_URL` | caminho secreto para o admin técnico do Django (ex.: `interno-8f3k2/`) |
   | `RESEND_API_KEY` | chave do Resend |
   | `BUSCARS_API_KEY`, `BUSCARS_WEBHOOK_SECRET` | painel BusCars |
   | `CARVEN_BASE_URL`, `CARVEN_CLIENT_ID`, `CARVEN_CLIENT_SECRET` | Carven (produção: `https://www.carven.com.br`) |
   | `GERANET_API_KEY`, `GERANET_AMBIENTE` | Geranet (`1` produção, `2` homologação) |
   | `SENTRY_DSN` | opcional |

4. Em *Settings → Networking → Custom Domain*, adicione `api.revendadigital.kaibez.com.br` e crie no DNS (Registro.br, zona `kaibez.com.br`) o registro **CNAME** `api.revendadigital` apontando para o destino que o Railway mostrar.
5. **Cron services:** *New* → *GitHub repo* → o mesmo repositório, com o start command e o *Cron Schedule* da tabela acima e as variáveis referenciando as da API (`${{api-renave-digital.NOME}}`). Não precisam de domínio; o Railway só cobra enquanto o comando roda.
6. Cada deploy da API roda `scripts/release.sh` (migrações, inclusive a tabela de cache, e catálogo inicial) antes de subir. O healthcheck é `/api/health/live`; `/api/health/ready` também verifica banco e cache (tabela `django_cache` no Postgres).
7. Crie o primeiro administrador: no serviço da API, *⋯ → Shell* (ou `railway run`) e `python manage.py createsuperuser`.

O app (Vercel, com `VITE_API_URL=https://api.revendadigital.kaibez.com.br`) chama a API direto nesse domínio. O cookie de sessão funciona porque `app.` e `api.` são o mesmo site (`kaibez.com.br`); o CORS libera `CORS_ALLOWED_ORIGINS` com credenciais.

Webhooks: `https://api.revendadigital.kaibez.com.br/api/hooks/consultas` (BusCars), `/api/hooks/infinitepay` (InfinitePay, enviado na criação de cada link) e `/api/hooks/zapsign/<token>` (ZapSign).
