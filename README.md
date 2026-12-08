# Inventário de TI — Python · Automação · Banco de Dados

**Ryan Araújo — Sistemas de Informação**

Sistema completo de controle de patrimônio e equipamentos de TI para pequenas e médias empresas. Não é só um CRUD: é um projeto que prova os três pilares do meu trabalho — **Python, Automação e Banco de Dados** — resolvendo um problema real do dia a dia do suporte técnico.

> Projeto principal do portfólio: https://ryanaraujo.vercel.app/

## O problema real

Em muitas empresas, o controle de computadores, notebooks, monitores e impressoras ainda vive em planilhas soltas: ninguém sabe ao certo onde está cada equipamento, quem é o responsável, quando vence a garantia ou quanto já foi gasto em manutenção. Quando um notebook quebra ou um funcionário sai, vira caça ao tesouro.

Este projeto resolve isso com um cadastro único e rastreável: cada equipamento tem número de patrimônio, serial, setor, responsável, status e garantia — e toda movimentação e manutenção fica registrada no banco. E, em vez de depender de alguém lembrar de olhar a planilha, **automações rodam todo dia** e avisam o que precisa de atenção.

## Os 3 pilares

### 🐍 Python
- **Backend FastAPI bem estruturado** (`app/`): API REST com validação Pydantic, sessões por requisição, tratamento de erro para patrimônio/serial duplicado e documentação automática em `/docs`.
- **Scripts de automação separados e testáveis** (`scripts/`): cada rotina é uma função pura (`classificar_garantia`, `validar_linha`, `classificar_parado`) coberta por testes unitários — dá para testar sem banco e sem API.
- Código limpo, em português onde faz sentido (nomes de domínio, mensagens, logs), com docstrings explicando o porquê de cada decisão.

### ⚙️ Automação
Um **motor de automações** (`scripts/motor_automacoes.py`) roda todas as rotinas diárias em sequência, com log em terminal e em arquivo (`relatorios/automacoes.log`):

| Rotina | O que faz | Saída |
|---|---|---|
| Alertas de garantia | Garantias vencidas e vencendo em 7 / 15 / 30 dias | `relatorios/alertas_garantia_AAAA-MM-DD.csv` |
| Equipamentos parados | Em estoque há 90+ dias, ou em uso sem responsável | `relatorios/equipamentos_parados_AAAA-MM-DD.csv` |
| Importação de planilha | Lê Excel/CSV, valida linha a linha, importa sem parar no primeiro erro | Relatório no terminal |
| Relatório mensal | Entradas, baixas, manutenções e custos do mês (gerado no dia 1º) | `relatorios/relatorio_AAAA-MM.csv` |

Cada rotina também roda sozinha (`python scripts/alertas_garantia.py`, etc.). Para agendar todo dia às 8h, no cron:

```
0 8 * * * cd /caminho/inventario-ti && /caminho/.venv/bin/python scripts/motor_automacoes.py >> relatorios/automacoes.log 2>&1
```

No Windows, use o Agendador de Tarefas com o mesmo comando.

### 🗄️ Banco de Dados
- **PostgreSQL bem modelado** (`schema.sql`): 5 tabelas com relacionamentos, chaves estrangeiras, `UNIQUE` em patrimônio/serial/e-mail, `CHECK` em status/tipo/valores, `CHECK` de garantia posterior à compra, e índices nas buscas mais comuns (patrimônio, serial, status, setor, garantia).
- **Views de dashboard no banco** (`vw_dashboard_status`, `vw_valor_por_setor`, `vw_garantias_vencendo`, `vw_sem_responsavel`, `vw_custo_manutencao_por_equipamento`): as agregações vivem no SQL, não espalhadas no código.
- **Seed realista** (`seed.py` / `seed.sql`): empresa brasileira fictícia com 5 setores, 6 usuários e 15 equipamentos — com garantias vencendo em 3, 13, 21 e 24 dias e uma vencida, para a demo dos alertas funcionar em qualquer data.

## Stack

- **Python 3.11+** + **FastAPI** — API REST
- **SQLAlchemy** — ORM (mesmo modelo para SQLite e PostgreSQL)
- **PostgreSQL** em produção (Supabase) / **SQLite** para teste local
- **Pandas / openpyxl** — importação de planilha
- **HTML + CSS + JS puro** — dashboard (sem framework, para abrir direto no navegador)

## Estrutura

```
inventario-ti/
├── vercel.json          # Só o timeout da função (app/main.py): NÃO tem
│                        # rewrites — o roteamento é o nativo do FastAPI
│                        # na Vercel (ver "Por que não há rewrites" no Passo 3)
├── app/
│   ├── main.py          # API FastAPI: CRUD + filtros + dashboard + frontend
│   ├── middleware_vercel.py  # Rede de segurança: restaura o caminho
│   │                     # original se a Vercel entregar um caminho reescrito
│   ├── models.py        # Modelos SQLAlchemy (tabelas)
│   ├── schemas.py       # Schemas Pydantic (entrada/saída da API)
│   └── database.py      # Conexão (DATABASE_URL, SQLite por padrão)
├── scripts/
│   ├── motor_automacoes.py    # Roda TODAS as rotinas diárias, com log
│   ├── importar_planilha.py   # CSV/XLSX -> banco, com validação e relatório de erros
│   ├── alertas_garantia.py    # Garantias vencendo em 7/15/30 dias e vencidas -> CSV
│   ├── verificar_parados.py   # Equipamentos parados / sem responsável -> CSV
│   └── relatorio_mensal.py    # Resumo mensal: entradas, baixas, manutenções, custos
├── data/
│   └── exemplo_equipamentos.csv  # ~15 equipamentos para testar a importação
├── frontend/
│   ├── index.html       # Dashboard (consome a API) com os 3 pilares em destaque
│   └── config.js        # URL da API: "" = mesmo domínio (/api/*) na Vercel; localhost local
├── .github/workflows/
│   └── automacoes-diarias.yml  # GitHub Action: motor de automações todo dia às 8h BRT
├── Dockerfile           # Referência p/ container (não usado no deploy Vercel)
├── render.yaml          # NÃO USADO — Blueprint do Render, descartado: o Render
│                        # pede cartão de crédito mesmo no plano grátis (ver Passo 3)
├── .dockerignore
├── tests/
│   ├── test_importacao.py
│   ├── test_alertas.py
│   ├── test_parados.py
│   └── test_vercel_routing.py  # Roteamento na Vercel: caminhos originais,
│                              # caminhos reescritos e dashboard estático
├── schema.sql           # DDL PostgreSQL (tabelas, FKs, índices, constraints, views)
├── seed.sql             # Dados fictícios (empresa brasileira)
├── seed.py              # Seed via ORM, com datas relativas a hoje (recomendado p/ demo)
├── requirements.txt
└── .env.example
```

## Banco de dados

| Tabela | Papel |
|---|---|
| `setores` | Setores da empresa (TI, Financeiro, RH, Comercial, Operações...) |
| `usuarios` | Colaboradores, cada um ligado a um setor |
| `equipamentos` | O coração do sistema: tipo, marca, modelo, patrimônio único, serial único, responsável, setor, status, compra, garantia, valor |
| `movimentacoes` | Histórico: entrada, transferência, empréstimo, devolução, baixa — e ao registrar, atualiza o status/setor do equipamento |
| `manutencoes` | Preventiva / corretiva / upgrade, com custo, datas e técnico |

Regras garantidas no banco: `numero_patrimonio` único; `serial` único (quando informado); `status` e `tipo` restritos por `CHECK`; `valor_compra >= 0`, `custo >= 0`; `garantia_ate >= data_compra`; índices em patrimônio, serial, status, setor, garantia e usuário.

## Como rodar (teste local, SQLite — sem instalar nada além do Python)

```bash
cd inventario-ti
python3 -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt

# 1. Popular o banco com dados fictícios (datas relativas a hoje, p/ os alertas funcionarem)
python seed.py

# 2. Rodar o motor de automações (vê os alertas funcionando na hora)
python scripts/motor_automacoes.py --relatorio-mensal

# 3. Subir a API
uvicorn app.main:app --reload
# Docs interativas: http://localhost:8000/docs
# Dashboard: abra frontend/index.html no navegador (ele consome http://localhost:8000)
```

## Como rodar com PostgreSQL / Supabase (produção)

```bash
cp .env.example .env
# edite .env e coloque sua DATABASE_URL, ex.:
# DATABASE_URL=postgresql://postgres:SENHA@db.xxxxx.supabase.co:5432/postgres

# Crie as tabelas no Postgres (rode 1x):
psql "$DATABASE_URL" -f schema.sql
psql "$DATABASE_URL" -f seed.sql
# ou, via ORM: python seed.py   (usa a mesma DATABASE_URL)

uvicorn app.main:app --host 0.0.0.0 --port 8000
```

> O `app/database.py` lê `DATABASE_URL`. Sem ela, usa `sqlite:///./inventario.db` automaticamente — por isso o projeto roda local sem configurar banco nenhum. A URL do Supabase pode ser colada como ele mostra (`postgresql://...`): o código ajusta sozinho o driver para `postgresql+psycopg://`.

## Como deixar funcional online (portfólio)

O objetivo aqui não é só "rodar no meu PC": é deixar **banco real + API no ar + dashboard funcional + automações rodando sozinhas todo dia**, com links que dá para mandar para um recrutador. São 4 passos, nenhum deles pede cartão de crédito (planos gratuitos do Supabase e da Vercel).

> **Por que Vercel e não Render?** O Render pede cartão de crédito para criar o serviço, mesmo no plano grátis — por isso ele foi descartado. Na Vercel o plano Hobby não pede cartão, e o projeto inteiro (dashboard + API FastAPI serverless) sobe num projeto só, no mesmo domínio.

### Passo 1 — Banco real no Supabase
1. Crie uma conta em [supabase.com](https://supabase.com) e crie um projeto (New project). Guarde a senha do banco que você criar.
2. Dentro do projeto, abra **SQL Editor > New query**.
3. Cole todo o conteúdo de `schema.sql` e clique em **Run** — isso cria as 5 tabelas, os índices e as views.
4. Na mesma tela, cole todo o conteúdo de `seed.sql` e clique em **Run** — isso popula o banco com os 10 equipamentos de exemplo (o `seed.py` local tem 15, com datas de garantia relativas a hoje).
5. Pegue a URL de conexão em **Project Settings > Database > Connection string > URI** (vai ser algo como `postgresql://postgres:SUA_SENHA@db.xxxxx.supabase.co:5432/postgres`). Guarde: é o `DATABASE_URL` usado nos próximos passos.

### Passo 2 — Código no GitHub
1. Crie um repositório no GitHub, por exemplo `inventario-ti` (público, para o portfólio).
2. Suba o código:
   ```bash
   cd inventario-ti
   git init
   git add .
   git commit -m "Inventário de TI - Python, Automação e Banco de Dados"
   git branch -M main
   git remote add origin https://github.com/SEU_USUARIO/inventario-ti.git
   git push -u origin main
   ```
   O `.gitignore` já protege o `.env` e o banco local — só o código vai para o GitHub, nenhuma senha.

### Versão ao vivo (Streamlit Cloud) — a mais fácil (recomendada)
O app `streamlit_app.py` é a mesma vitrine (dashboard + busca + cadastro) lendo o **mesmo banco Supabase** — sem servidor, sem roteamento, sem cartão:
1. Abra https://share.streamlit.io, conecte o GitHub e escolha o repositório `ryanprodigy/inventario-ti`, branch `main`, arquivo `streamlit_app.py`.
2. Em **Advanced settings > Secrets**, cole: `DATABASE_URL = "postgresql://postgres:SUA_SENHA@aws-1-us-east-2.pooler.supabase.com:6543/postgres"` (a mesma URL do Supabase do Passo 1).
3. Clique em **Deploy** — o Streamlit dá uma URL pública (ex.: `https://inventario-ti.streamlit.app`). Teste: o dashboard tem que mostrar os 10 equipamentos do Supabase (R$ 41.491,80) e um equipamento cadastrado no formulário tem que aparecer no Supabase em **Table Editor > equipamentos**.

> Local: `pip install -r requirements.txt` e `streamlit run streamlit_app.py` (sem `DATABASE_URL`, usa o SQLite local com `python seed.py`).

### Passo 3 — Tudo num projeto só na Vercel (sem cartão)
1. Crie uma conta em [vercel.com](https://vercel.com) e clique em **Add New > Project**. Importe o repositório `inventario-ti` do GitHub.
2. **Root Directory: deixe a raiz do repositório** (não mude para `frontend/`). O `vercel.json` da raiz já faz o roteamento: `/api/*` vai para a função Python `api/index.py` (a API FastAPI) e `/` serve o dashboard de `frontend/index.html`. O dashboard chama a API pelo mesmo domínio (`/api/dashboard`), sem URL externa.
3. Antes do deploy, configure a variável de ambiente: em **Environment Variables**, crie `DATABASE_URL` com a URL do Supabase do Passo 1 (a mesma `postgresql://...`). Sem ela, a API tentaria usar o SQLite local, que não existe na Vercel.
4. Clique em **Deploy** e aguarde. A Vercel vai dar uma URL, por exemplo `https://inventario-ti.vercel.app` — esse é o link do portfólio, com dashboard e API juntos.
5. Teste no navegador:
   - `https://inventario-ti.vercel.app/api/health` tem que responder `{"status": "ok"}` (o mesmo vale para `/health`).
   - `https://inventario-ti.vercel.app/api/dashboard` tem que devolver o JSON com os totais.
   - `https://inventario-ti.vercel.app/docs` abre a documentação interativa da API.
   - `https://inventario-ti.vercel.app/` abre o dashboard com os dados.

> A primeira requisição depois de um tempo parado pode demorar alguns segundos (cold start da função serverless). É normal — depois disso a API responde rápido.

### Passo 4 — Automações rodando sozinhas todo dia
1. No GitHub, abra o repositório e vá em **Settings > Secrets and variables > Actions > New repository secret**.
2. Crie o secret `DATABASE_URL` com a mesma URL do Supabase do Passo 1.
3. Pronto: o workflow `.github/workflows/automacoes-diarias.yml` já está no repositório e roda **todo dia às 11h UTC (8h no horário de Brasília)** — ele instala o Python 3.11, roda `scripts/motor_automacoes.py` contra o banco do Supabase e publica os CSVs gerados como artifacts da execução.
4. Para testar na hora, sem esperar o dia seguinte: vá em **Actions > Automações diárias — Inventário de TI > Run workflow**.

### Como testar se está funcional de verdade
1. Abra a URL da Vercel: o dashboard tem que mostrar os equipamentos do seed (com o `seed.sql` já rodado no Supabase, **10 equipamentos** e valor total do patrimônio **R$ 41.491,80** — o `seed.py` local tem 15, R$ 55.186,80).
2. Teste a API: abra `https://inventario-ti.vercel.app/docs` e crie um equipamento com `POST /api/equipamentos` — depois confira se ele aparece no dashboard.
3. Confira no Supabase: em **Table Editor > equipamentos**, o equipamento criado tem que estar lá. Isso prova que o dashboard não está lendo dado fixo: está lendo o banco real.
4. Confira a automação: depois da primeira execução da Action (manual ou agendada), abra a execução em **Actions**, baixe o artifact `relatorios-<id>` e veja os CSVs de alertas de garantia e de equipamentos parados gerados a partir do banco real.
5. Se algo falhar, olhe nesta ordem: log do deploy na Vercel, `DATABASE_URL` nas Environment Variables da Vercel e nos secrets do GitHub, e o `vercel.json` da raiz (ele é quem roteia `/api/*` para a função e `/` para o dashboard).

## Automações (detalhe)

```bash
# Motor — tudo de uma vez, com log em relatorios/automacoes.log
python scripts/motor_automacoes.py
python scripts/motor_automacoes.py --relatorio-mensal --dias-parado 60

# Rotinas separadas
python scripts/alertas_garantia.py
python scripts/alertas_garantia.py --dias 15
python scripts/verificar_parados.py
python scripts/relatorio_mensal.py --mes 2026-12
python scripts/importar_planilha.py --arquivo data/exemplo_equipamentos.csv
python scripts/importar_planilha.py --arquivo planilha_da_empresa.xlsx
```

## Endpoints principais

| Método | Rota | O que faz |
|---|---|---|
| GET | `/api/equipamentos?status=em_uso&setor_id=1&tipo=notebook&busca=TI-0001` | Lista com filtros e busca por patrimônio/serial/marca/modelo |
| GET | `/api/equipamentos/{id}` | Um equipamento |
| POST | `/api/equipamentos` | Cria (valida patrimônio/serial duplicado) |
| PUT | `/api/equipamentos/{id}` | Atualiza |
| DELETE | `/api/equipamentos/{id}` | Remove (bloqueia se houver movimentações/manutenções — use baixa via movimentação) |
| GET/POST | `/api/setores`, `/api/usuarios` | CRUD de setores e usuários |
| POST | `/api/movimentacoes` | Registra entrada/transferência/empréstimo/devolução/baixa (e atualiza o status/setor do equipamento) |
| GET/POST | `/api/manutencoes` | CRUD de manutenções |
| GET | `/api/dashboard` | Totais por status, por setor, valor total, garantias vencendo em 30 dias |
| GET | `/api/dashboard/garantias-vencendo?dias=30` | Lista de garantias vencendo |
| GET | `/api/dashboard/parados?dias_parado=90` | Equipamentos parados ou sem responsável |

Documentação interativa gerada automaticamente: `http://localhost:8000/docs`

## Testes

```bash
python -m unittest discover -s tests -v
# Testa validação da importação, classificação de alertas de garantia
# e detecção de equipamentos parados/sem responsável (sem precisar de banco).
python -m py_compile app/*.py scripts/*.py seed.py
```

## O que este projeto demonstra (para recrutadores)

- Modelagem relacional real: FKs, constraints, índices e **views** — não só um CRUD solto
- API REST com FastAPI + validação com Pydantic
- Deploy num projeto só na Vercel (plano Hobby, sem cartão): dashboard estático + API FastAPI como Serverless Function (`api/index.py` + `vercel.json`), no mesmo domínio
- O mesmo código roda em SQLite (dev) e PostgreSQL/Supabase (prod)
- **Automações que resolvem trabalho manual repetitivo** — importação de planilha, alerta de garantia, verificação de parados, relatório mensal — com motor agendável e logs
- Testes unitários e dados de exemplo realistas, pensados para a rotina de Suporte Técnico N1

## Próximos passos

- Autenticação (login por perfil: admin / técnico / somente leitura)
- Envio dos alertas por e-mail (SMTP) — hoje gera CSV + log; o envio é o próximo passo, sem inventar integração com WhatsApp
- Upload de nota fiscal / foto do equipamento
- Histórico de quem alterou cada campo (auditoria)
