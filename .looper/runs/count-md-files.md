# Relatório de Contagem de Arquivos Markdown (.md)

**Data da Análise:** 02 de Novembro de 2026<br>
**Diretório Base:** `/Users/alexalves/Movies/looper`<br>
**Escopo / Critério:** Varredura recursiva de todos os arquivos com extensão `.md` no projeto, excluindo o diretório de controle de versão `.git/`.

---

## 1. Resumo Executivo

- **Total Geral de Arquivos `.md` (excluindo `.git`):** **1.967**
- **Total em Código-Fonte e Recursos Ativos (`src/` + `.agents/` + Raiz + Docs):** **1.892**
- **Total em Dependências / Artefatos de Build (`draw-editor/node_modules`, `build`, `.venv`, `.pytest_cache`):** **75**

---

## 2. Totais por Categoria de Primeiro Nível (Top-Level)

| Diretório / Categoria | Total de Arquivos `.md` | Descrição / Papel |
| :--- | :---: | :--- |
| `src/` | **943** | Código-fonte e templates empacotados pelo Looper (`src/looper/templates/`) |
| `.agents/` | **943** | Definições ativas de agentes, skills (`942`) e convenções (`1`) |
| `draw-editor/` | **60** | Editor visual web (`1` no app + `59` em `node_modules/`) |
| `build/` | **12** | Artefatos de compilação/distribuição Python (`build/lib/...`) |
| `(raiz)` | **4** | Documentação e diretrizes na raiz do projeto |
| `.looper/` | **2** | Contexto e especificações de design do Looper |
| `roadmap/` | **1** | Planejamento geral do projeto |
| `.venv/` | **1** | Pacote no ambiente virtual Python |
| `.pytest_cache/` | **1** | Cache de testes do pytest |
| **TOTAL** | **1.967** | |

---

## 3. Detalhamento Estruturado por Módulos

### 3.1. Raiz e Documentação Estratégica (7 arquivos)
- **Raiz do projeto (4):**
  - `README.md`
  - `AGENTS.md`
  - `plano-configuracoes-claras.md`
  - `implementation_plan.md`
- **Roadmap (1):**
  - `roadmap/general-plan.md`
- **Looper Context (.looper) (2):**
  - `.looper/draw-context.md`
  - `.looper/design.md`

### 3.2. Módulo de Agentes e Habilidades (`.agents/` — 943 arquivos)
- **Convenções (`.agents/conventions/`):** **1** (`.agents/conventions/README.md`)
- **Skills (`.agents/skills/`):** **942**
  - `system-design/`: **918**
    - `system-design/SKILL.md`: 1
    - `system-design/open-design/design-systems/`: **456**
    - `system-design/open-design/skills/`: **228**
    - `system-design/open-design/design-templates/`: **221**
    - `system-design/open-design/craft/`: **11**
    - `system-design/open-design/frames/`: **1**
    - `system-design/open-design/prompt-templates/`: 0
  - `backend-developer/`: **4** (`SKILL.md` principal e submódulos)
  - Demais Skills individuais (**20 skills**, 1 arquivo cada = **20**):
    - `documentation-conventions`, `draw-feature`, `draw-improve`, `draw-interaction`, `draw-system-level-1`, `draw-system-level-2`, `draw-system-level-3`, `implement-backend`, `implement-change`, `implement-frontend`, `mock-server`, `negative-spec`, `playwright-human-cursor`, `playwright-testing`, `prototype`, `resolve-bug`, `setup`, `static-analysis`, `subagents`, `test-application`.

### 3.3. Templates Empacotados (`src/looper/templates/` — 943 arquivos)
Os templates distribuídos no pacote Python espelham o ecossistema de agentes e convenções para novos projetos:
- `src/looper/templates/conventions/`: **1**
- `src/looper/templates/agents/`: **942**
  - Distribuição análoga à pasta `.agents/skills/`, contendo a biblioteca de skills do Open Design e ferramentas de desenvolvimento do Looper.

### 3.4. Draw Editor (`draw-editor/` — 60 arquivos)
- **Aplicação Draw Editor:** **1** (`draw-editor/README.md`)
- **Dependências (`draw-editor/node_modules/`):** **59** arquivos `.md` distribuídos entre dependências de pacotes (como lucide-react, mermaid, etc.).

### 3.5. Ambientes, Builds e Cache (14 arquivos)
- **Build (`build/lib/...`):** **12**
- **Ambiente Virtual (`.venv/...`):** **1**
- **Pytest Cache (`.pytest_cache/`):** **1**

---

## 4. Observações e Conclusão

- A esmagadora maioria dos arquivos Markdown do projeto (~95%) compõe a base de conhecimento de design e automação de agentes (**Open Design** dentro de `system-design`), mantida sincronizada entre `.agents/skills/` (ambiente de trabalho local) e `src/looper/templates/agents/` (templates empacotados para distribuição da biblioteca).
- O critério adotado foi estritamente baseado no sufixo `.md` em todo o filesystem sob `/Users/alexalves/Movies/looper`, omitindo metadados internos de versionamento do git (`.git/`).
