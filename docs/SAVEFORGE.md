# SaveForge: arquitetura e guia para quem mantém

O SaveForge é um fork do [Save Garage](https://github.com/NotHGM/save-garage), de NotHGM (GPL v3 com os termos
adicionais em `NOTICE`). Este documento explica como o código está organizado e onde ficam as partes que só existem no
SaveForge. Também explica como trazer atualizações do projeto original sem perder nada.

Visão geral para quem chega agora:

- **O original continua sendo a maior parte do código.** O SaveForge acrescenta funções sem reescrever o que já existe.
- **O que é só do SaveForge fica em arquivos próprios** sempre que possível. Quando uma mudança precisa ficar dentro de
  um arquivo do original, ela é marcada com um comentário `SaveForge:`.
- **Todo push na `main` vai para produção** (k8s, ver `deploy/README.md`). Rode os testes antes.

## Como o app funciona

```
navegador ──HTTP──► engine/app.py (porta 7283) ──► GarlicSaves (descriptografa, criptografa e gera as chaves)
  ui/*.js, *.css         │
                         └──► PS5 (Transferência de dados: vendor/poc, portas 1004-1006)
```

| Parte | Onde | O que faz |
| --- | --- | --- |
| Servidor | `engine/app.py` | Servidor HTTP, estado (`STATE`, `JOB`), os jobs (parear, baixar, editar, enviar) e as rotas `/api/*`. |
| Regras do save | `engine/*.py` | Um módulo por assunto (`money.py`, `garage.py`, `charlooks.py`...). Os arquivos grandes de dados são gerados por `tools/gen_*.py`. |
| Transferência | `vendor/poc/` | Fala com o PS5 pela Transferência de dados. |
| Página | `ui/app.js` | A interface inteira, numa função só: `S` é o estado da página, `render*` montam o HTML e `data-act` liga cada botão ao seu handler. |
| Estilos | `ui/tokens.css`, `ui/styles.css` | Tokens de design (`--sg-*`) e os estilos. |
| Idiomas | `ui/i18n.js`, `ui/i18n/*.json` | O código escreve em inglês, e a página traduz o texto do DOM. Para não traduzir um trecho, use `data-no-i18n`. |
| Testes | `tests/` | Cerca de 630 arquivos, com `unittest`/`pytest`. Alguns rodam JS no Node. |

## O que é só do SaveForge

### Arquivos próprios

Esses arquivos o original não tem, então uma atualização dele nunca entra em conflito com eles.

| Arquivo | O que tem |
| --- | --- |
| `engine/saveforge.py` | Contagem de pedidos de chave (`key_use_note`, `key_use`), o freio de envio (`SEND_LATE_TRIES`, `KEY_BUDGET_HOUR`), "Enviar os originais e guardar as edições" (`stash_edits`) e a reabertura da sessão depois de um reinício do pod. |
| `ui/saveforge.css` | Estilos das partes do SaveForge (painel do GarlicSaves, pipeline, Tipos de corpo, menu de idioma) e o que esconde doações e VIP. |
| `ui/langmenu.js` | O menu de idioma do app. |
| `deploy/`, `.github/workflows/deploy.yml` | Implantação no k8s e no túnel do Cloudflare. |
| `site/`, `.github/workflows/pages.yml` | O site no GitHub Pages. |
| `tests/test_saveforge_*.py` | Os testes das partes acima. |

**Como os módulos se ligam ao original:**

- **`engine/saveforge.py`.** `app.py` chama `saveforge.attach(app)` uma vez, ao ser importado. A partir daí o módulo lê,
  na hora de cada chamada, o estado e as funções do app (`STATE`, `JOB`, `LOCK`, `Fail`, `log`...). Por isso um teste que
  faz patch em `app.console_dir` também vale para ele. Os nomes que o app usa são importados de volta
  (`from saveforge import key_use, stash_edits, ...`), e as chamadas dentro do `app.py` continuam iguais.
- **A interface fica no `ui/app.js`.** O painel do GarlicSaves (`gsBoard`), a pipeline (`pipeHead`, `stageList`) e os
  Tipos de corpo (`sfBodybuilderBlock`) ficam dentro do `app.js`, marcados com `SaveForge:`. Já houve uma tentativa de
  levá-los para um arquivo à parte, e ela quebrou uns 60 testes do original: esses testes recortam trechos do `app.js` e
  os rodam no Node, então uma função que o trecho usa precisa estar dentro dele. Não mova código do `app.js` para fora.
- **`ui/saveforge.css`.** Carregado depois do `themes.css`, porque os testes do original pedem o `colour-vision.css`
  logo após o `styles.css`.

### Mudanças dentro de arquivos do original

Algumas mudanças precisam mexer no meio de uma função do original. Elas ficam ali, com um comentário `SaveForge:`
explicando o motivo. Para achar todas:

```bash
grep -n "SaveForge:" engine/*.py ui/app.js vendor/poc/*.py
```

As principais:

| Onde | O quê |
| --- | --- |
| `engine/app.py` `job_upload` | O freio (`key_budget`, `send_keys_late`), a espera por fila curta (`key_gate` com `why: 'long'`, `sendQueueMax` no `config.json`) e as chaves seguradas por mais tempo (`KEY_HOLD`). |
| `engine/app.py` `_local_only`, `RECOVER_PATHS` | Abrir e recuperar downloads com o token, num servidor acessado pela rede. |
| `engine/app.py` `ASSET_KEY`, `/assets3d-local/<chave>/` | Cache local dos modelos 3D com uma chave na URL, porque os visualizadores fazem as requisições sem cookie. |
| `engine/charlooks.py`, `engine/models3d.py` | O tipo de corpo de cada NPC e o caminho do cache 3D. |
| `vendor/poc/dt_source.py` | Para de esperar a chave quando o PS5 fecha a conexão. |
| `ui/app.js` | O painel do GarlicSaves (`gsBoard`), a pipeline (`PIPE_*`, `pipeHead`, `stageList`), os Tipos de corpo (`SF_BODIES`, `sfBodybuilderBlock`, handlers `cl-bb-*`), o passo Enviar de volta (`stash-originals`) e os cards dos erros `key_budget` e `send_keys_late`. |
| Rebrand | "Save Garage" virou "SaveForge" nos textos. A atribuição ao original, exigida pelo `NOTICE`, continua no README e na página Créditos. |

## Regras para mudar o código

1. **Função nova:** no servidor, coloque-a em `engine/saveforge.py`; os estilos vão em `ui/saveforge.css`. Na página,
   ela entra no `ui/app.js`, num bloco marcado com `// SaveForge:` que diz o motivo. Só mexa em outro arquivo do original
   quando não houver outro jeito, e marque o trecho da mesma forma.
2. **Texto novo na página:** escreva em inglês no código e acrescente a tradução em `ui/i18n/pt-BR.json`. Esse arquivo
   tem uma entrada por linha e nenhuma quebra de linha no fim. Para não reformatar o arquivo inteiro, insira linhas em
   vez de regravar o JSON. Valores entram como `{0}`.
3. **Teste:** toda mudança de comportamento ganha um teste em `tests/test_saveforge_*.py`.
4. **Não reformate arquivos do original.** Isso transforma cada atualização dele num conflito enorme.

## Rodar e testar

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt pytest
```

```bash
.venv/bin/python engine/main.py --open
```

```bash
.venv/bin/python -m pytest -q tests/test_saveforge_*.py
```

```bash
.venv/bin/python -m pytest -q tests -x -p no:cacheprovider
```

Alguns testes do original falham neste fork de propósito, porque o comportamento foi mudado:

- `test_supportvip_160`: doações e VIP foram removidos;
- o "espera 30 s" do `test_sendkeys_160`: a chave agora é segurada por mais tempo;
- a paridade de idiomas do `test_zhtw`: há textos só em PT;
- alguns de `test_garlicstats_159`, `test_keynote_157` e `test_xbox_cloud`.

Antes de concluir que você quebrou algo, compare com a lista de falhas da `main`.

## Trazer atualizações do original

```bash
git fetch upstream
```

```bash
git merge upstream/main
```

- Conflitos em `ui/app.js` e `engine/app.py` costumam aparecer só nos trechos `SaveForge:`. Mantenha os dois lados.
- Nos `ui/i18n/*.json`, aceite as traduções novas do original e mantenha as entradas do SaveForge.
- Confira se o original não voltou a ligar doações, VIP ou links oficiais: o `saveforge.css` esconde os conhecidos, mas
  podem surgir outros.
- Rode os testes, abra o app e só depois faça o push.

## Licença

GPL v3. Mantenha os avisos de copyright, a linha "Based on Save Garage by NotHGM
(https://github.com/NotHGM/save-garage)", o aviso de que esta versão não é oficial e os termos adicionais do `NOTICE`.
