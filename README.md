# 🚀 Marepe Backend

[![Tests](https://github.com/IgorBLQ/marepe-backend/actions/workflows/tests.yml/badge.svg)](https://github.com/IgorBLQ/marepe-backend/actions/workflows/tests.yml)
[![Dependencies](https://github.com/IgorBLQ/marepe-backend/actions/workflows/dependencies.yml/badge.svg)](https://github.com/IgorBLQ/marepe-backend/actions/workflows/dependencies.yml)
[![Commit messages](https://github.com/IgorBLQ/marepe-backend/actions/workflows/commit-lint.yml/badge.svg)](https://github.com/IgorBLQ/marepe-backend/actions/workflows/commit-lint.yml)

API backend do projeto **MaréPE**, desenvolvida com **FastAPI** e integrada ao Supabase.

---

## 🧠 Tecnologias

- Python 3.11+
- FastAPI
- Supabase

---

## 📁 Estrutura do Projeto

```
marepe-backend/
├── app/
│   ├── core/          # cliente Supabase, autenticação por token, logging
│   ├── routers/       # rotas FastAPI (/auth, /vendedor)
│   ├── schemas/       # modelos Pydantic de entrada e saída
│   ├── services/      # regras de negócio e chamadas ao Supabase
│   └── main.py        # cria o app, CORS e registra as rotas
├── tests/             # suíte pytest (Supabase simulado)
├── scripts/           # commit_msg_lint.py
├── .github/           # workflows do GitHub Actions e Dependabot
├── pyproject.toml     # metadados e dependências diretas
├── requirements.txt   # versões fixadas, geradas pelo uv
└── .env.example       # modelo das variáveis de ambiente
```

---

## ⚙️ Setup do Ambiente

## 🔹Clonar o repositório

```bash
git clone https://github.com/IgorBLQ/marepe-backend.git
cd marepe-backend
```

---

## 🐍 Ambiente Virtual (venv)

### 🪟 Windows

```bash
python -m venv venv
venv\Scripts\activate
```

---

### 🐧 Linux / 🍎 Mac

```bash
python3 -m venv venv
source venv/bin/activate
```

---

## 📦 Instalar dependências

```bash
pip install -r requirements.txt
```

As dependências diretas ficam em `pyproject.toml`. O `requirements.txt` fixa a versão de todos os pacotes, inclusive os transitivos, e é gerado a partir dele com o [uv](https://docs.astral.sh/uv/). Depois de mudar uma dependência no `pyproject.toml`, gere o arquivo de novo:

```bash
uv pip compile pyproject.toml --universal --python-version 3.11 -o requirements.txt
```

Para atualizar todos os pacotes para as versões mais recentes, acrescente `--upgrade` ao comando.

O CI confere se o `requirements.txt` está em dia com o `pyproject.toml` e roda o [`pip-audit`](https://github.com/pypa/pip-audit) para procurar vulnerabilidades conhecidas, em cada pull request e toda segunda-feira. O Dependabot abre pull requests semanais com atualizações.

---

## 🔐 Variáveis de ambiente

Copie o modelo e preencha com os dados do seu projeto Supabase:

```bash
cp .env.example .env
```

| Variável | Obrigatória | Descrição |
|---|---|---|
| `SUPABASE_URL` | sim | URL do projeto Supabase |
| `SUPABASE_KEY` | sim | Chave de API do projeto |
| `CORS_ORIGINS` | não | Origens permitidas pelo CORS, separadas por vírgula. Sem ela, qualquer origem é aceita |

O `.env` está no `.gitignore`. Nunca coloque chaves do Supabase no código nem em scripts versionados: uma chave `service_role` publicada dá acesso total ao banco, ignorando as regras de RLS.

---

## ▶️ Iniciando o servidor

Para iniciar a API localmente com Uvicorn, execute:

```bash
uvicorn app.main:app --reload
```

---

## 🌐 Acessando a API

API: http://127.0.0.1:8000 \
Docs interativa (Swagger): http://127.0.0.1:8000/docs

---

## 📍 Endpoints

A documentação interativa em `/docs` mostra os schemas completos. As rotas marcadas com 🔒 exigem o header `Authorization: Bearer {access_token}`, com o token devolvido pelo login.

### Autenticação (`/auth`)

| Método | Rota | Descrição |
|---|---|---|
| `POST` | `/auth/signup` | Cadastro (`multipart/form-data`). `role` é `CLIENTE`, `AMBULANTE` ou `BARRAQUEIRO`. Ambulante exige `cpf` e `telefone`; barraqueiro exige também `nome_barraca`. Senha com no mínimo 8 caracteres. `foto` opcional: PNG, JPEG ou WebP de até 5 MB |
| `POST` | `/auth/signup-otp` | Confirma o e-mail com o código recebido |
| `POST` | `/auth/resend-signup` | Reenvia o código de confirmação |
| `POST` | `/auth/login` | Login com e-mail e senha; devolve a sessão do Supabase |
| `POST` | `/auth/check-email` | Informa se já existe usuário com o e-mail |
| `POST` | `/auth/logout` 🔒 | Encerra a sessão do token (revoga os refresh tokens) |
| `POST` | `/auth/forgot-password` | Envia o código de recuperação de senha |
| `POST` | `/auth/verify-recovery-otp` | Troca o código de recuperação por `access_token` e `refresh_token` |
| `POST` | `/auth/reset-password` | Define a nova senha usando os tokens da etapa anterior |

### Vendedor (`/vendedor`)

| Método | Rota | Descrição |
|---|---|---|
| `PUT` | `/vendedor/status` 🔒 | Atualiza o status do vendedor: `online`, `offline` ou `paused` |
| `POST` | `/vendedor/location` 🔒 | Salva a localização atual (`latitude`, `longitude`, `accuracy` em metros) e marca o vendedor como `online` |
| `GET` | `/vendedor/vendedor-location` | Vendedores próximos de `lat`/`lng`, num raio `radius` em metros (padrão 1000) |

Exemplo de envio de localização:

```bash
curl -X POST http://127.0.0.1:8000/vendedor/location \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"latitude": -8.0476, "longitude": -34.8770, "accuracy": 10.5}'
```

### Supabase Realtime

A tabela `vendor_locations` está configurada com Supabase Realtime para publicar atualizações em tempo real. Essa configuração fica no projeto Supabase, não neste repositório.

---

## 🧪 Testes e qualidade

```bash
pip install -r requirements.txt -e ".[dev]"
pytest
```

A suíte fica em `tests/` e não precisa de `.env` nem de acesso à rede: o `conftest.py` usa os *dependency overrides* do FastAPI para entregar a cada rota um `MagicMock` no lugar do cliente do Supabase. Cada teste configura as respostas do mock e confere as chamadas que a API fez (tabela, filtros, dados enviados, caminho do upload).

| Arquivo | O que cobre |
|---|---|
| `test_auth_routes.py` | cadastro por perfil, validação da foto, login, confirmação de e-mail, recuperação de senha, logout |
| `test_vendedor_routes.py` | status, localização (ponto PostGIS e presença) e busca de vendedores próximos |
| `test_security.py` | rejeição de tokens ausentes ou inválidos e fábrica do cliente Supabase |
| `test_error_details.py` | erros internos do Supabase não chegam ao cliente e ficam no log |
| `test_logging.py` | e-mails e dados de usuários fora do log |
| `test_cors.py` | CORS sem credenciais e origens configuráveis |
| `test_main.py` | rotas registradas no app |
| `test_commit_msg_lint.py` | regras do lint de mensagens de commit |

Os bugs corrigidos neste fork seguiram TDD: no histórico, cada `fix:` vem logo depois de um commit `test: reproduce …` com o teste que falhava.

O GitHub Actions roda, em cada pull request:

- **Tests**: a suíte nos Python 3.11, 3.12, 3.13 e 3.14;
- **Dependencies**: `pip-audit` no `requirements.txt` e checagem de que ele está em dia com o `pyproject.toml` (também toda segunda-feira);
- **Commit messages**: o padrão das mensagens de commit, descrito no [CONTRIBUTING.md](CONTRIBUTING.md).

---

## 🍴 Sobre este fork

Este repositório é um fork pessoal de [`allanjfarias/marepe-backend`](https://github.com/allanjfarias/marepe-backend), o backend desenvolvido em grupo para o projeto MaréPE. O código da API foi escrito pela equipe listada em **Autores**. O desenvolvimento do grupo continua no repositório original, e este fork não é sincronizado automaticamente com ele.

### Minhas contribuições no projeto original

- **Catálogo e categorias do ambulante** ([PR #14](https://github.com/allanjfarias/marepe-backend/pull/14), commit `0daf517`): rotas `GET /vendedor/categorias`, `GET /vendedor/catalogo` e `PUT /vendedor/catalogo`, com a lógica correspondente em `vendedor_service`.
- **Campos opcionais no perfil** (commit `e47b198`): `foto_url` e `nome_barraca` passaram a aceitar valores nulos no schema de perfil.

Neste fork, essas contribuições estão na branch `dev`.

### Meu papel neste fork

Mantenho este fork para melhorar a **qualidade e a testabilidade** do backend, como trabalho de portfólio em testes de software. As mudanças são feitas em etapas, cada uma em seu próprio pull request:

1. ✅ Base de testes automatizados (`pytest`, Supabase simulado) e integração contínua com GitHub Actions ([#2](https://github.com/IgorBLQ/marepe-backend/pull/2)).
2. ✅ Correção de bugs guiada por testes (TDD): primeiro o teste que falha, depois a correção ([#3](https://github.com/IgorBLQ/marepe-backend/pull/3)).
3. ✅ Ajustes de segurança: validação do upload, mensagens de erro, dados pessoais nos logs e CORS ([#4](https://github.com/IgorBLQ/marepe-backend/pull/4)).
4. ✅ Atualização e auditoria de dependências ([#5](https://github.com/IgorBLQ/marepe-backend/pull/5)).
5. ✅ Documentação de como rodar e testar o projeto.

As mudanças feitas neste fork a partir desta atualização do README são de minha autoria. Nada é enviado ao repositório original sem combinar antes com o grupo.

---

## 👥 Autores

- [Allan Farias](https://github.com/allanjfarias)
- [Ellen Caroliny](https://github.com/ellencaroliny)
- [Evny Vitória](https://github.com/EvnyVt)
- [Heloisa Gonçalves](https://github.com/HeloisaGS)
- [Igor Queiroz](https://github.com/IgorBLQ)
- [Isadora Albuquerque](https://github.com/isadoraalbuquerque)
- [Stéphanie Cândido](https://github.com/ste-coding)
