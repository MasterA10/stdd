# Relatório de Contagem de Arquivos de Programação

**Data e Hora da Execução:** 2026-11-02 09:42 (UTC-3)<br>
**Diretório Base Analisado:** `/Users/alexalves/Movies/looper`<br>
**Gerado por:** Subagente de Análise e Auditoria de Código<br>

---

## 1. Critérios e Escopo da Análise

### 1.1 Diretórios Ignorados (Infraestrutura / Metadados / Ambientes Virtuais)
Para garantir uma contagem fidedigna do código-fonte e evitar contaminação por dependências ou metadados de execução, os seguintes diretórios foram explicitamente desconsiderados na varredura:
- `.git` (controle de versão Git)
- `node_modules` (dependências Node.js)
- `.venv` e `venv` (ambientes virtuais Python)
- `__pycache__` e `.pytest_cache` (caches e bytecode compilado)
- `.looper` (metadados, execuções de loops e artefatos de controle)
- `.gemini` (configurações do agente/assistente)
- `dist` e `build` (artefatos gerados de build)
- `.idea` e `.vscode` (metadados de IDE)

### 1.2 Critério de Classificação de Arquivos de Programação
Foram catalogados como arquivos de programação e código-fonte:
- **Linguagens de Programação & Scripting:** Python (`.py`), JavaScript (`.js`, `.mjs`), TypeScript (`.ts`, `.tsx`), Shell Script (`.sh`), PHP (`.php`).
- **Marcação, Estilização & UI:** HTML (`.html`), CSS (`.css`).
- **Estruturação de Dados & Configuração de Código:** JSON (`.json`), YAML (`.yaml`), TOML (`.toml`).

*Nota:* Arquivos de documentação pura (`.md`, `.txt`), imagens/ativos binários (`.png`, `.svg`, `.gif`), metadados de sistema (`.DS_Store`, `.gitignore`, `uv.lock`) e licenças textuais foram contabilizados separadamente para fins de auditoria completa, mas não compõem a métrica de código-fonte primário.

---

## 2. Resumo Geral

- **Total de Diretórios Válidos Percorridos:** 2.476
- **Total Geral de Arquivos Analisados:** 9.919
- **Total de Arquivos de Programação / Código-Fonte:** **7.690**
- **Total de Arquivos de Documentação, Imagens e Metadados:** 2.229

---

## 3. Contagem por Extensão de Programação

| Extensão | Descrição / Linguagem | Quantidade de Arquivos | Proporção (%) |
| :--- | :--- | :--- | :--- |
| `.html` | HyperText Markup Language | 4.412 | 57,37% |
| `.json` | JavaScript Object Notation | 2.122 | 27,59% |
| `.css` | Cascading Style Sheets | 724 | 9,41% |
| `.py` | Python (Módulos, scripts e CLI) | 182 | 2,37% |
| `.js` | JavaScript (Scripts e bibliotecas) | 89 | 1,16% |
| `.yaml` | YAML Data Serialization | 54 | 0,70% |
| `.mjs` | ECMAScript Modules (JavaScript) | 38 | 0,49% |
| `.tsx` | TypeScript JSX (React Components) | 32 | 0,42% |
| `.ts` | TypeScript Source | 29 | 0,38% |
| `.sh` | Shell Scripts | 6 | 0,08% |
| `.toml` | TOML (Configuração / pyproject.toml) | 1 | 0,01% |
| `.php` | PHP Source | 1 | 0,01% |
| **TOTAL** | **Arquivos de Código** | **7.690** | **100,00%** |

---

## 4. Distribuição por Módulo / Diretório Principal

| Diretório Relativo | Arquivos de Código | Principais Tecnologias Encontradas |
| :--- | :--- | :--- |
| `src/` | 3.833 | HTML (2.206), JSON (1.058), CSS (363), Python (92), JS/MJS (66), YAML (27) |
| `.agents/` | 3.803 | HTML (2.203), JSON (1.057), CSS (359), Python (77), JS/MJS (60), YAML (27) |
| `draw-editor/` | 38 | TSX (22), JSON (7), TS (5), CSS (2), HTML (1), JS (1) |
| `tests/` | 11 | Python (11) |
| Raiz (`.`) | 5 | HTML (2), Python (2), TOML (1) |
| **TOTAL** | **7.690** | — |

---

## 5. Arquivos Complementares (Não-Código)

Para total transparência da varredura realizada no repositório:
- **`.md` (Markdown / Documentação):** 1.892 arquivos
- **`.png` (Imagens):** 173 arquivos
- **Arquivos sem extensão (ex.: LICENSE):** 109 arquivos
- **`.svg` (Vetores gráficos):** 28 arquivos
- **`.txt` (Texto plano):** 11 arquivos
- **`.DS_Store` (Metadados macOS):** 8 arquivos
- **`.gitignore`:** 3 arquivos
- **`.clawscan-allow`:** 2 arquivos
- **`.gif` (Imagens):** 2 arquivos
- **`.lock` (`uv.lock`):** 1 arquivo
