# Como contribuir

## Ambiente

```bash
python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements.txt -e ".[dev]"
pre-commit install                # ativa a checagem das mensagens de commit
pytest
```

Os testes não precisam de `.env`: o cliente do Supabase é substituído por um mock (veja `tests/conftest.py`).

## Fluxo de trabalho

1. Crie uma branch a partir da `main` (`fix/...`, `feat/...`, `test/...`, `docs/...`).
2. Faça commits pequenos, cada um com um único assunto.
3. Abra um pull request para a `main`. O merge exige que os checks do GitHub Actions passem.

### Correção de bugs com TDD

Para corrigir um bug, primeiro reproduza-o num teste e depois corrija:

1. Um commit `test: reproduce ...` com o teste que **falha** por causa do bug.
2. Um commit `fix: ...` com a correção, que faz o teste passar.

Assim o histórico mostra o bug e a prova de que ele foi corrigido. Apenas o último commit do pull request precisa estar verde no CI.

### Dependências

Dependências diretas ficam no `pyproject.toml`. Depois de alterá-las, gere de novo o `requirements.txt`:

```bash
uv pip compile pyproject.toml --universal --python-version 3.11 -o requirements.txt
```

O CI falha se o `requirements.txt` não estiver em dia com o `pyproject.toml`.

## Mensagens de commit

Os commits seguem o [Conventional Commits](https://www.conventionalcommits.org/), com título e corpo **em inglês**:

```
<type>(<escopo opcional>): <descrição>

<corpo opcional explicando o que mudou e por quê>
```

| Tipo | Uso |
|---|---|
| `feat` | nova funcionalidade |
| `fix` | correção de bug |
| `test` | inclusão ou alteração de testes |
| `docs` | apenas documentação |
| `refactor` | mudança de código que não corrige bug nem adiciona funcionalidade |
| `perf` | melhoria de desempenho |
| `style` | formatação, sem mudança de comportamento |
| `build` | dependências e empacotamento |
| `ci` | workflows do GitHub Actions e Dependabot |
| `chore` | outras tarefas de manutenção |
| `revert` | reversão de um commit anterior |

Regras conferidas automaticamente por `scripts/commit_msg_lint.py`:

- o título tem no máximo 72 caracteres;
- a descrição começa com letra minúscula e não termina com ponto;
- o título usa apenas caracteres ASCII;
- uma linha em branco separa o título do corpo;
- as linhas do corpo têm no máximo 100 caracteres.

Escreva a descrição no imperativo ("add", "fix", e não "added", "fixes"). O lint não consegue verificar isso nem se o texto está mesmo em inglês.

Exemplos:

```
fix: return 404 when updating status of a missing vendor
test(auth): cover the signup route
docs: document every API route in the README
```

A checagem roda localmente pelo hook `commit-msg` e de novo em cada pull request. Commits do Dependabot são ignorados.
