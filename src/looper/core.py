import difflib
import json
import os
import re
import shutil
import subprocess
import sys
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .backlog import check_backlog
from .contract import check_contract
from .draw import ensure_draw_workspace
from .improvements import ensure_improvement_workspace
from .models import REWORK_LINE_THRESHOLD, RunLogEntry
from .runs import ensure_runs_workspace, update_runs_index, write_test_report
from .static_analysis import run_static_analysis, write_static_analysis_kpis
from .traceability import refresh_traceability
from .setup import ensure_design_document
from .reviews import ensure_review_workspace
from .config import DEFAULT_BACKEND_LOGGING_INSTRUCTION, config_path, load_config, save_config

VALID_WORK_TYPES = {"bug", "teste", "implementacao", "refactor"}
DEFAULT_CODE_EXTENSIONS = {
    ".py", ".js", ".ts", ".tsx", ".jsx", ".java", ".go", ".c", ".cpp",
    ".h", ".hpp", ".cs", ".rs", ".rb", ".php", ".swift", ".kt", ".scala",
    ".sh", ".bash",
}
GITIGNORE_RULES = (
    "# Looper managed rules",
    ".env",
    ".env.*",
    "!.env.example",
    "*.pyc",
    "__pycache__/",
    ".venv/",
    "venv/",
    "node_modules/",
    ".cache/",
    "**/.cache/",
    "*.cache",
    ".coverage",
    "coverage/",
    "htmlcov/",
    "._*",
    ".DS_Store",
    ".AppleDouble",
    ".LSOverride",
    "Icon",
)
INTERNAL_STATE_DIRECTORIES = {".looper"}
LEGACY_REFERENCE_PATTERN = re.compile(r"stdd", re.IGNORECASE)
MANAGED_SKILLS_BLOCK_START = "# Looper managed skills"
MANAGED_SKILLS_BLOCK_END = "# End Looper managed skills"
MANAGED_SKILLS_BLOCK_PATTERN = re.compile(
    rf"^{re.escape(MANAGED_SKILLS_BLOCK_START)}\n.*?^{re.escape(MANAGED_SKILLS_BLOCK_END)}\n?",
    re.MULTILINE | re.DOTALL,
)
LEGACY_MIGRATION_IGNORED_PARTS = {
    ".git",
    ".venv",
    "venv",
    "node_modules",
    "vendor",
    "build",
    "dist",
    "coverage",
    "htmlcov",
    "__pycache__",
    ".pytest_cache",
    "tests",
    "src",
    ".agents",
    "Pods",
    "DerivedData",
}
LEGACY_MIGRATION_IGNORED_FILES = {".env", ".env.local", ".env.production", ".env.development"}


def get_tracked_extensions(root: Path) -> set[str]:
    """Retorna o conjunto de extensões de arquivo rastreadas na medição de diff.
    Lê a propriedade tracked_extensions de .looper/config.json ou utiliza os valores padrão.
    """
    path = config_path(root)
    if path.exists() or (looper_dir(root) / "config.json").exists():
        try:
            config = load_config(root)
            custom_extensions = config.get("tracked_extensions")
            if isinstance(custom_extensions, list) and custom_extensions:
                return {
                    ext.strip().lower() if ext.startswith(".") else f".{ext.strip().lower()}"
                    for ext in custom_extensions
                    if isinstance(ext, str) and ext.strip()
                }
        except Exception:
            pass
    return DEFAULT_CODE_EXTENSIONS


def project_root(path: Path | None = None) -> Path:
    """Retorna o caminho absoluto do diretório raiz do projeto.
    Resolve o caminho recebido por parâmetro ou o diretório atual do sistema.
    """
    return (path or Path.cwd()).resolve()


def looper_dir(root: Path) -> Path:
    """Retorna o diretório de estado interno .looper.
    Concatena o caminho da raiz informada com a pasta reservada .looper.
    """
    return root / ".looper"


def _replace_legacy_reference(match: re.Match[str]) -> str:
    """Troca LOOPER por Looper preservando a capitalização mais comum."""
    value = match.group(0)
    if value.isupper():
        return "LOOPER"
    if value[:1].isupper():
        return "Looper"
    return "looper"


def _append_unique(paths: list[Path], path: Path) -> None:
    if path not in paths:
        paths.append(path)


def _merge_legacy_state(legacy: Path, current: Path, changed: list[Path]) -> None:
    """Move somente itens ausentes quando os estados antigo e atual coexistem."""
    entries = sorted(
        legacy.rglob("*"),
        key=lambda path: (len(path.relative_to(legacy).parts), path.as_posix()),
    )
    for source in entries:
        if source.is_symlink():
            continue
        destination = current / source.relative_to(legacy)
        if source.is_dir():
            if not destination.exists():
                destination.mkdir(parents=True)
                _append_unique(changed, destination)
            continue
        if source.is_file() and not destination.exists():
            destination.parent.mkdir(parents=True, exist_ok=True)
            source.replace(destination)
            _append_unique(changed, destination)

    for directory in sorted(
        (path for path in legacy.rglob("*") if path.is_dir() and not path.is_symlink()),
        key=lambda path: len(path.parts),
        reverse=True,
    ):
        try:
            directory.rmdir()
        except OSError:
            pass
    try:
        legacy.rmdir()
    except OSError:
        pass


def _legacy_text_files(root: Path):
    for path in root.rglob("*"):
        if path.is_symlink() or not path.is_file():
            continue
        relative_parts = path.relative_to(root).parts
        if LEGACY_MIGRATION_IGNORED_PARTS.intersection(relative_parts):
            continue
        if path.name in LEGACY_MIGRATION_IGNORED_FILES:
            continue
        yield path


def migrate_legacy_project(root: Path) -> list[Path]:
    """Migra o estado `.looper` e referências textuais antigas para o Looper.

    A migração é executada pelo ``looper init``. Um estado legado é renomeado
    quando `.looper` ainda não existe. Se ambos existirem, somente arquivos que
    não estão presentes no estado atual são incorporados; conflitos ficam
    preservados no local antigo para evitar perda silenciosa de dados.
    """
    changed: list[Path] = []
    legacy = root / ".stdd"
    current = looper_dir(root)
    if legacy.is_dir() and not legacy.is_symlink():
        if not current.exists():
            legacy.rename(current)
            _append_unique(changed, current)
        elif current.is_dir():
            _merge_legacy_state(legacy, current, changed)

    for path in _legacy_text_files(root):
        try:
            content = path.read_bytes()
            if b"stdd" not in content.lower() or b"\x00" in content:
                continue
            text = content.decode("utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        updated = LEGACY_REFERENCE_PATTERN.sub(_replace_legacy_reference, text)
        if updated != text:
            try:
                path.write_text(updated, encoding="utf-8")
            except OSError:
                # A project can contain dependencies or artifacts that are
                # readable but intentionally not writable. Legacy migration
                # must preserve those files and let init continue.
                continue
            _append_unique(changed, path)
    return changed


def remove_persisted_run_diffs(root: Path) -> list[Path]:
    """Remove patches textuais e snapshots de código dos logs existentes.

    Preserva contagens numéricas e snapshots lógicos dos Draws. A limpeza é
    idempotente e limitada aos JSONs de execução do próprio projeto.
    """
    changed: list[Path] = []

    def strip_diff(value: Any) -> Any:
        if isinstance(value, dict):
            return {
                key: strip_diff(item)
                for key, item in value.items()
                if key not in {"diff", "workspace_snapshot"}
            }
        if isinstance(value, list):
            return [strip_diff(item) for item in value]
        return value

    runs_dir = looper_dir(root) / "runs"
    if not runs_dir.is_dir():
        return changed
    for path in sorted(runs_dir.rglob("*.json")):
        try:
            original = path.read_text(encoding="utf-8")
            document = json.loads(original)
            sanitized = strip_diff(document)
            updated = json.dumps(sanitized, indent=2, ensure_ascii=False) + "\n"
        except (OSError, UnicodeDecodeError, json.JSONDecodeError, TypeError):
            continue
        if updated != original:
            path.write_text(updated, encoding="utf-8")
            changed.append(path)
    return changed


AGENT_SKILL_DIRECTORIES = {
    "codex": ".agents/skills",
}
AGENT_CONVENTIONS_DIRECTORY = ".agents/conventions"

RETIRED_AGENT_SKILLS = {
    # Skills removidas ou substituídas por fluxos e templates atuais.
    "implement",
    "implement-backlog",
    "create-tests",
    "create-tests-backlog",
    "draw-answer",
    "draw-system",
    "draw-system-level-4",
    "e2e-tester",
    "feature",
    "framework-check",
    "framework-fix",
    "framework-implement",
    "framework-init",
    "framework-security-scan",
    "framework-test-create",
    "framework-tradeoff",
    "missing",
    "modern-web-guidance",
    "open-design",
    "project-context",
    "quiz-generation",
    "speckit-analyze",
    "speckit-checklist",
    "speckit-clarify",
    "speckit-constitution",
    "speckit-git-commit",
    "speckit-git-feature",
    "speckit-git-initialize",
    "speckit-git-remote",
    "speckit-git-validate",
    "speckit-implement",
    "speckit-plan",
    "speckit-specify",
    "speckit-tasks",
    "speckit-taskstoissues",
}

AGENT_INSTRUCTION_FILES = {
    "codex": ("AGENTS.md",),
}
Looper_AGENT_BLOCK_START = "<!-- Looper:BEGIN AGENT INSTRUCTIONS -->"
Looper_AGENT_BLOCK_END = "<!-- Looper:END AGENT INSTRUCTIONS -->"
_LOOPER_AGENT_SHARED_BLOCK = f"""{Looper_AGENT_BLOCK_START}
## Looper — Harness Control Layer

Este projeto usa o Looper para especificação, implementação, testes e evidências.

- Registre cada trabalho concluído com `looper log \"descrição curta\" --type implementacao|teste|bug|refactor`.
- Execute `looper test` antes de declarar uma tarefa concluída e trate falhas como bloqueios.
- Para Playwright, execute a suíte completa uma vez quando o escopo for geral ou incerto; se falhar e a aplicação não mudou, corrija testes ou harness e repita somente os casos falhos. Preserve casos aprovados. Lint e outros validadores rápidos podem ser executados novamente conforme necessário.
- `looper test` executa por padrão somente os testes de regressão da codebase e as demais suítes locais. Suítes Playwright devem ser declaradas com `type: playwright` em `test_commands` e só rodam quando o comando recebe a flag explícita `looper test --playwright`.
- Para uma nova feature, primeiro crie ou atualize os testes Playwright que cobrem a feature; depois identifique quais outros testes podem ter sido afetados pelas mudanças e, por fim, execute a suíte completa uma única vez. Não rode antes, isoladamente, um teste Playwright que já será incluído na suíte completa, para evitar executá-lo duas vezes. Quando houver suítes Playwright, use `looper test --playwright` como a única execução final combinada; não rode `looper test` imediatamente antes, pois as suítes padrão também seriam repetidas. Sem suítes Playwright, use `looper test`.
- Ao alterar ou corrigir comportamento executável da aplicação, crie ou atualize testes de regressão automatizados que protejam os requisitos e cenários críticos afetados. Em correções de bugs, inclua um caso que reproduza a falha; em outras mudanças, valide o comportamento esperado nos fluxos, regras ou contratos relevantes. Priorize testes que protejam o funcionamento real do app e evite casos redundantes, frágeis, triviais ou feitos só para aumentar cobertura. Reuse as suítes e ferramentas existentes, respeite camadas explicitamente marcadas como `not-required` no backlog e não exija testes novos para mudanças somente documentais sem efeito executável.
- Preserve o contrato existente, os testes aprovados e os arquivos protegidos.
- Roteamento de skills: use `$implement-frontend` e `$implement-backend` somente quando o cursor entregar a task correspondente; use `$implement-change` somente para uma change entregue por `looper backlog change`. Em pedidos comuns, não inicie backlog nem use essas skills: atualize ou crie diretamente os Draws pertinentes, registre convenções técnicas reutilizáveis quando houver, e implemente o pedido.
- Use skills `$draw-*` somente quando o pedido ou o contexto deixar claro que é necessário criar, revisar ou interpretar um Draw. Manutenção rotineira da documentação pode ser feita diretamente. Perguntas nos Draws são registros Q&A: responda com evidências do contexto/codebase e não pergunte ao usuário só porque existe uma pergunta. Consulte-o apenas quando uma decisão necessária não puder ser inferida.
- Use `$test-loop` somente no loop de implementação/teste orientado por Draws. Em pedidos comuns, execute diretamente os testes adequados ao escopo e aos runners existentes. Essa restrição não elimina os testes de regressão: toda implementação ou correção de bug continua criando ou atualizando testes automatizados relevantes.
- Use `$test-application` para orientar Playwright, lint e outras validações disponíveis no projeto, como pgTAP. Para Playwright, faça uma execução completa quando o escopo for geral ou incerto; depois repita apenas falhas, preservando resultados aprovados enquanto a aplicação não mudar. Validadores rápidos podem ser executados novamente conforme necessário.
- Ao encontrar achados de análise estática, apresente evidências e pergunte ao usuário se cada achado é real ou falso positivo antes de suprimi-lo ou alterar o gate. Se confirmado como falso positivo, corrija a regra, scanner ou adapter na origem e acrescente teste de regressão para impedir que o mesmo caso reapareça; se for real, corrija o código ou mantenha o gate bloqueado. Não esconda achados com exclusões genéricas.
- Em prototipação evolucionária explicitamente solicitada, comece por `$preview-front-end` e/ou `$prototype` conforme o pedido, e deixe os Draws acompanharem as decisões aceitas ao longo do protótipo. Use `$mock-server` quando o protótipo precisar simular localmente uma integração com provedor externo; não introduza backlog ou skills `implement-*` nesse fluxo.
- Use `$script-reuse` para tarefas recorrentes que o projeto já indica que serão repetidas. Reutilize os pontos de entrada existentes; quando não houver automação e a rotina for recorrente, crie um script shell/Python ou comando/CLI adequado ao fluxo, incluindo build, deploy e preparação repetida. Para uma tarefa determinística no navegador autenticado, avalie se ferramenta oficial ou Playwright MCP permite um script reutilizável e pergunte ao usuário antes de criá-lo; não presuma que automação de navegador está proibida. A aprovação para criar script não autoriza executar mutações externas, e segredos de sessão nunca devem ser persistidos.
- Antes de adicionar ou atualizar uma biblioteca, framework ou recurso, verifique se as versões são compatíveis entre si e com a linguagem, o runtime e as dependências existentes. Confirme os requisitos em fontes oficiais e resolva incompatibilidades antes de implementar.
- Use `.looper/` para configuração, desenhos, execuções e evidências; não registre segredos nos logs.
- Se precisar de uma visão geral do sistema, leia o contexto estruturado com `looper draw context`; sem filtros ele percorre todos os Draws e níveis, mostrando conexões, perguntas, respostas, símbolos e dependências. Use `--draw`, `--level` ou `--node` para restringir o contexto, `--code` para incluir tasks de código/endpoints de L3, e `--save` para gerar `.looper/draw-context.md`.
- Para navegar pelos nós e ver detalhes específicos via CLI, use `looper draw context --draw <draw-id> --level <1-3>` para entrar no desenho e no nível desejado, depois `looper draw context --node <node-id>` para localizar um nó; a saída mostra descrição, conexões, perguntas, respostas, critérios de aceitação/rejeição, símbolos e dependências. Use `looper draw serve` quando precisar abrir o viewer visual e inspecionar o nó graficamente.
- Injeção de contexto e especificação de endpoints: elimina-se qualquer abstração genérica nas instruções do agente. Ações como "envia mensagem" são proibidas; exija a menção explícita da plataforma e do canal (ex.: "envia mensagem via WhatsApp Cloud API"). O nó do Draw Nível 3 é redigido em nível médio (sem poluição de código ou JSONs brutos na descrição), e todas as tarefas técnicas de código e rotas de backend, webhooks e APIs externas (com URI, método HTTP, parâmetros e payloads) devem constar em `code_tasks`, visíveis pelo botão 'Tasks de Código' no viewer e extraídas via `looper draw context --code`. O gerador do Draw Nível 3 deve obrigatoriamente referenciar o contexto completo da aplicação (loop context e metadados gerais do Draw) para manter coerência com a arquitetura existente.
- Antes de montar o Draw Nível 3, execute a skill `$documentation-conventions` para validar contratos técnicos, consultar documentações oficiais de APIs/SDKs integradas e compilar convenções com frontmatter YAML em `.agents/conventions/`. Diante de múltiplos caminhos arquiteturais não definidos pela UI, pause e solicite definição humana explícita.
- Em jornadas Playwright que precisem de um cursor visível, use `$playwright-human-cursor` e mantenha o helper compartilhado e o guia de testes do projeto sincronizados.
- Quando for necessário usar subagentes, use sempre o Herdr com a TUI e os agentes/hooks nativos em uma pane visível. O agente principal deve acompanhar primeiro os estados de ciclo de vida e pode fazer, somente sob demanda, uma leitura curta de até 20 linhas (`herdr agent read <agent> --source visible --lines 20`) após esperar um período proporcional à complexidade da tarefa. Se a leitura confirmar que o subagente está trabalhando e avançando, não faça novas leituras automáticas: deixe-o trabalhar até `idle`, `done` ou `blocked`; só leia novamente diante de bloqueio, suspeita concreta de travamento, mudança relevante de estado ou pedido do usuário. Não use polling, timeouts curtos, `pane read`, `terminal session observe` ou scrollback para transportar contexto. Entregue ao subagente um único prompt inicial completo, incluindo escopo, critérios, testes e artefato final; não envie comandos rotineiros de continuação ou finalização. Leia somente o artefato final para coletar o resultado completo. Headless fica como exceção explícita solicitada pelo usuário ou pelo contrato. Pergunte ao usuário antes de iniciar, salvo quando ele já tiver solicitado subagentes claramente; não ofereça `terminal` como alternativa para subagentes.
- A análise de código deve permanecer separada da análise dos Draws/JSONs; preserve símbolos, referências e métricas gerais quando a stack oferecer essa capacidade.
- A análise estática é agnóstica ao framework e tem o Python como núcleo e orquestrador: scanner de arquivos de texto, normalização dos resultados, associação de funções/símbolos e aplicação dos quality gates devem passar pelo núcleo Python. Quando a linguagem ou o framework oferecer compilador, type-checker, linter ou analisador estático próprio, ele pode ser executado por um adaptador/subprocesso Python; seus resultados devem ser convertidos para o contrato comum e consolidados pelo núcleo Python, sem deixar a execução ou os gates dependerem diretamente do framework.
- Antes de qualquer commit ou push na branch `main`, confirme que o diff inclui as fontes, templates, skills, assets empacotados, README e testes necessários para o comando de instalação do README reproduzir a versão publicada.
- As descrições dos nós de todos os Draws devem ter entre 100 e 250 caracteres, contando o texto após remover espaços nas extremidades. A análise estática emite o warning `draw.description_length` quando o limite é violado; descrições longas devem ser condensadas, desmembradas em subfluxo ou complementadas por perguntas, sem texto repetitivo ou nós decorativos.
- Ao integrar APIs/apps externos, registre o contrato como documentação técnica específica em `.agents/conventions/` e consulte a documentação oficial antes de implementar; mantenha no `AGENTS.md` somente o nome do assunto no catálogo.
- Ao usar `$mock-server`, consulte a documentação oficial, crie ou atualize uma convenção em `.agents/conventions/<provedor>.md` com frontmatter e fontes, e modele separadamente os contratos de envio autenticado, dependências entre recursos e recebimento por webhook; registre credencial, ordem das chamadas, mecanismo de ativação, assinatura e pré-condições documentadas, mantendo a entrega bloqueada até o webhook ser ativado e cada pré-requisito ser satisfeito, implementando somente os caminhos críticos do provedor.
- O `.looper/design.html` é a fonte obrigatória de decisões visuais e tokens: consulte e respeite identidade, tipografia, espaçamento, estados, acessibilidade e contraste em qualquer alteração ou implementação de interface; seu preenchimento é obrigatório antes de liberar o bootstrap.
- Ao construir, refinar ou revisar interfaces, aplique os princípios universais de `$global-design` e consulte o Design System específico do projeto em `.looper/design.html` mantido por `$system-design`; siga a estrutura do Open Design e mantenha os tokens do projeto sincronizados quando alterar seus padrões.
- O Design System deve declarar explicitamente a família de fontes, fontes alternativas, pesos disponíveis, escala tipográfica e line-heights. Defina tokens globais semânticos para `font-family`, tamanho, peso, altura de linha, tracking e cor; componentes e telas devem herdar esses tokens e não podem escolher `font-size`, `font-weight`, `line-height` ou cores ad hoc por trecho.
- Mantenha uma escala tipográfica centralizada e nomeada (por exemplo `display`, `h1`, `h2`, `h3`, `h4`, `body`, `body-sm`, `label` e `code`), com valores explícitos para desktop e mobile em `rem` e breakpoints documentados. Use os mesmos papéis em todas as telas; só crie um novo token quando houver uma necessidade visual recorrente e documentada.
- Cores também devem ser tokens semânticos herdáveis, separados entre papéis (fundo, superfície, texto primário/secundário, borda, accent e estados) e valores. Não replique hex/rgb diretamente em componentes. Garanta que o tema global seja aplicado na raiz e que exceções locais sejam raras, justificadas e registradas no `.looper/design.html`.
- Modularidade de frontend: ao criar estilos, scripts e marcação, prefira módulos reutilizáveis e arquivos pequenos quando a stack permitir. Em CSS externo, quebre a estilização por responsabilidade, componente ou tela relacionada; não concentre toda a página em uma folha grande. Em Tailwind ou stacks equivalentes, respeite a organização idiomática da própria stack, mesmo que isso resulte em poucos arquivos CSS externos. Para JavaScript e HTML, extraia componentes, módulos e templates reutilizáveis quando houver suporte nativo; se a stack não oferecer esse mecanismo, adapte a estrutura sem forçar uma divisão artificial.
- Observação de frontend: não use emojis na interface. Presets, labels, estados, botões e elementos decorativos devem usar texto ou ícones da biblioteca visual do projeto, nunca caracteres emoji.
- Contrato de telas dinâmicas: classifique toda informação da tela como fixa ou dinâmica. Se for dinâmica (API, banco, sessão, configuração, busca, evento, cálculo ou estado externo), use um único JSON de mock fake do projeto e acesse sua chave/caminho exclusivamente por uma função com nome lógico `get_mock_fake` (adapte somente o casing da linguagem, como `getMockFake`). Não crie um JSON por tela nem espalhe payloads dinâmicos nos componentes. No L2, registre somente a chave e o formato esperado, sem salvar o símbolo da função de mock; no L3, durante a implementação do backend, associe os símbolos reais das funções, controllers, models e integrações. O mock fake serve para construir a view e deve manter contrato compatível com a fonte real, sem substituir regras, persistência ou integrações de backend. 
- O `looper test` verifica também os cabeçalhos das convenções em `.agents/conventions/`: cada Markdown, exceto o `README.md` índice, deve ter frontmatter YAML com `name` e `description` não vazios. Cabeçalho ausente ou inválido gera o warning `convention.standard_header`, sem bloquear o gate.
- Quando este projeto mencionar `playwright-cli` para navegar no navegador, isso significa executar `npx playwright-cli` pelo terminal, usando-o para navegação exploratória e inspeção do fluxo da aplicação. Isso não significa criar scripts automaticamente. Scripts Playwright devem ser criados principalmente para testes de regressão ou depois que o fluxo já tiver sido navegado e seu funcionamento observado, para então automatizar a validação. Se um script falhar ou der resultado inesperado, use novamente `npx playwright-cli` para navegar pelo fluxo real, investigar o que está errado e, em seguida, alterar o script para corrigir o problema. No loop de implementação/teste baseado em Draws, `$test-application` usa esse procedimento e valida persistência quando o Draw exigir; em pedidos comuns, execute os testes diretamente. Integrações externas ficam determinísticas por padrão e testes live são opt-in com credenciais do `.env` (no `.gitignore`). Nunca commite credenciais.
- Playwright como validador rigoroso ("carrasco"): a suíte de testes de interface opera sob regras estritas de fidelidade à experiência do usuário final. Proibição de bypass de dados: fica terminantemente vetado ao teste Playwright injetar dados diretamente no banco de dados ou acionar requisições HTTP artificiais para simular ações de tela. Exceção única para seeds de acesso: permite-se apenas a injeção inicial de um registro de usuário (seed) para autenticação caso o sistema não contemple um fluxo de auto-cadastro na interface. Regra de cobertura orgânica: se o teste não consegue avançar porque falta uma funcionalidade de CRUD ou um botão na interface, o agente deve implementar o recurso na UI, em vez de burlar o teste via script interno; toda e qualquer interação deve acontecer via cliques, digitação e navegação real.
- Mantenha memória contextual seletiva: use o `AGENTS.md` somente para visão geral, operação, escopo e rastreabilidade; registre detalhes técnicos reutilizáveis em `.agents/conventions/` e decisões visuais no `.looper/design.html`. Consolide duplicatas e não registre hipóteses, detalhes temporários, IDs de execução ou segredos.
- Mantenha o `AGENTS.md` curto: uma convenção é uma orientação técnica específica, confirmada e reutilizável para implementar ou manter código e infraestrutura — geralmente uma solução aprendida com um bug difícil ou uma implementação incomum. Não registre linguagem geral do sistema, regra de negócio, histórico de tarefa ou workaround temporário; coloque convenções em `.agents/conventions/`, com o índice apontando para o assunto correto, e leia somente a convenção relevante.
- Quando qualquer trabalho tocar backend, logging, correção de bugs ou subagentes, se algo for reaproveitável, modularize, centralize e reutilize. Procure uma implementação compartilhada antes de criar lógica nova e evite duplicação.
- Trate os Draws como documentação viva oficial: mudanças de comportamento, fluxo ou decisão devem atualizar o Draw correspondente, suas conexões e símbolos antes da implementação. Quando a descrição do nó continuar correta e a mudança apenas acrescentar contexto, detalhe ou explicação, não edite a descrição: registre uma nova pergunta e uma resposta no nó mais relacionado. Edite a descrição somente quando ela estiver incorreta ou quando o comportamento, fluxo ou decisão documentada mudar.
---
{{convention_catalog}}
---
- Em pedidos comuns, qualquer alteração de comportamento deve atualizar primeiro os Draws correspondentes e depois a implementação. Em prototipação evolucionária explicitamente solicitada, o protótipo pode começar antes da especificação completa; mantenha os Draws acompanhando as decisões aceitas e sincronize-os antes de encerrar o fluxo. Se a descrição do nó continuar correta e só houver detalhe novo, registre Q&A no nó relacionado; perguntas são documentação e não implicam consulta ao usuário. Se comportamento ou fluxo mudar, atualize descrição e conexões pertinentes.
- Toda implementação ou alteração de comportamento deve associar no Draw o símbolo implementado ou alterado: o arquivo e, quando possível, a função, classe ou método específico (`qualified_name`). Um nó pode ter mais de um símbolo quando a entrega envolver vários pontos da codebase. Se o símbolo ainda não existir, crie a associação; se já existir e a entrega acrescentar comportamento, inclua também os novos símbolos. Documentação pura ou criação/edição de Draw sem mudança de comportamento não exige símbolo; se o pedido incluir implementação além da documentação, a associação volta a ser obrigatória.
- `$test-loop` lê os Draws e implementa testes somente no loop de implementação/teste orientado por Draws; `$implement-frontend`, `$implement-backend` e `$implement-change` pertencem exclusivamente aos respectivos loops acionados por tasks/changes do cursor.
- Em interações comuns, atualize ou crie os Draws necessários, acrescente Q&A respondidos a partir de fatos conhecidos e implemente diretamente; não transforme a interação em task de backlog. Em prototipação evolucionária, permita que os Draws acompanhem o protótipo e consolide neles as decisões aceitas antes de concluir.
- No loop do backlog, execute `looper backlog complete <task-id>` com o mesmo ID recebido somente após validar a task; sem isso, o cursor não avança.
- Quando o backlog entregar o nó e os subfluxos internos juntos, implemente e teste ambos; “Tela” classifica o nível do nó e não limita a entrega ao frontend.
- Ao relatar o resultado, informe status, arquivos alterados, testes executados, evidências e limitações.

{{mode_instruction}}
{Looper_AGENT_BLOCK_END}"""
_Looper_AGENT_BLOCK_PATTERN = re.compile(
    rf"{re.escape(Looper_AGENT_BLOCK_START)}.*?{re.escape(Looper_AGENT_BLOCK_END)}\n?",
    re.DOTALL,
)


def _agent_mode_instruction(development_mode: str) -> str:
    """Renderiza a regra arquitetural persistida no bloco do agente."""
    if development_mode == "separated":
        return (
            "### Estratégia de desenvolvimento do backlog\n\n"
            "- O modo é separado: conclua todos os nós L2 como frontend/view antes de liberar qualquer L3.\n"
            "- Nas tasks L2, implemente a tela, estados, interações e links/transições entre telas; não implemente controller, model, regra de negócio, persistência ou integrações de backend.\n"
            "- Nas tasks L3, implemente o backend/controller/model e seus testes; o loop de testes não cria testes para L2.\n"
            "- Os filtros `--frontend` e `--backend` são transitórios e não concluem a outra camada."
        )
    return (
        "### Estratégia de desenvolvimento do backlog\n\n"
        "- O modo é conjunto: cada task segue a ordem do cursor e implementa a tela/view e o comportamento funcional descritos no nó e nos subfluxos.\n"
        "- Preserve a navegação entre telas e implemente as camadas de backend quando elas fizerem parte do escopo entregue.\n"
        "- Os filtros `--frontend` e `--backend` permitem consultar uma camada por vez sem alterar a ordem ou concluir o restante do backlog."
    )


def _agent_convention_catalog(root: Path) -> str:
    """Renderiza convenções como catálogo de links, nomes e descrições curtas."""
    conventions_root = root / AGENT_CONVENTIONS_DIRECTORY
    files = sorted(
        path for path in conventions_root.rglob("*.md")
        if path.is_file() and path.name.lower() != "readme.md"
    ) if conventions_root.is_dir() else []
    if not files:
        return "## Convenções técnicas disponíveis\n\n- Nenhuma convenção específica registrada ainda."
    entries = []
    for path in files:
        content = path.read_text(encoding="utf-8")
        name = path.stem.replace("-", " ").replace("_", " ").capitalize()
        description = "Consulte esta convenção técnica quando o assunto for relevante."
        frontmatter = re.match(r"\A---\s*\n(.*?)\n---\s*(?:\n|\Z)", content, re.DOTALL)
        if frontmatter:
            metadata = {}
            for line in frontmatter.group(1).splitlines():
                key, separator, value = line.partition(":")
                if separator:
                    metadata[key.strip().lower()] = value.strip().strip('"\'')
            name = metadata.get("name") or name
            description = metadata.get("description") or description
        else:
            for line in content.splitlines():
                if line.startswith("# "):
                    name = line[2:].strip()
                    break
            paragraphs = [line.strip() for line in content.splitlines() if line.strip() and not line.startswith("#")]
            if paragraphs:
                description = paragraphs[0]
        relative = path.relative_to(root).as_posix()
        entries.append(f"- [{name}]({relative}) — {description}")
    return "## Convenções técnicas disponíveis\n\n" + "\n".join(entries)


def _agent_block(root: Path | None = None, development_mode: str | None = None) -> str:
    """Monta o bloco gerenciado pelo Looper para o modo e convenções efetivos."""
    mode = development_mode if development_mode in {"sequential", "separated"} else "sequential"
    catalog = _agent_convention_catalog(root) if root is not None else (
        "### Convenções técnicas disponíveis\n\n- Consulte `.agents/conventions/README.md`."
    )
    return _LOOPER_AGENT_SHARED_BLOCK.replace("{mode_instruction}", _agent_mode_instruction(mode)).replace(
        "{convention_catalog}", catalog
    )


Looper_AGENT_BLOCK = _agent_block(development_mode="sequential")


def ensure_agent_instructions(root: Path, integrations: tuple[str, ...], development_mode: str | None = None) -> list[Path]:
    """Instala instruções locais do Looper nos arquivos reconhecidos por cada agente.
    Cria ou atualiza os arquivos locais selecionados sem tocar em arquivos globais e sem duplicar o bloco.
    """
    changed: list[Path] = []
    for integration in integrations:
        candidates = AGENT_INSTRUCTION_FILES[integration]
        instruction_path = next(
            (root / candidate for candidate in candidates if (root / candidate).is_file()),
            root / candidates[0],
        )
        existing = instruction_path.read_text(encoding="utf-8") if instruction_path.exists() else ""
        without_looper = _Looper_AGENT_BLOCK_PATTERN.sub("", existing).lstrip("\n")
        updated = _agent_block(root, development_mode) + ("\n\n" + without_looper if without_looper else "\n")
        if updated != existing:
            instruction_path.parent.mkdir(parents=True, exist_ok=True)
            instruction_path.write_text(updated, encoding="utf-8")
            changed.append(instruction_path)
    return changed


def refresh_agent_convention_catalog(root: Path) -> list[Path]:
    """Reconstrói o catálogo de convenções no AGENTS.md sem executar um init completo.
    Lê o modo salvo e atualiza somente o bloco gerenciado, preservando regras do projeto.
    """
    mode: str | None = None
    try:
        data = load_config(root)
        backlog = data.get("backlog", {})
        if isinstance(backlog, dict):
            mode = backlog.get("development_mode")
    except (OSError, UnicodeDecodeError, ValueError, json.JSONDecodeError):
        pass
    return ensure_agent_instructions(root, ("codex",), mode)


def ensure_agent_conventions(root: Path) -> list[Path]:
    """Cria somente o índice de convenções, sem distribuir convenções padrão.
    Arquivos existentes no projeto são preservados e podem ser catalogados normalmente.
    """
    source_root = Path(__file__).parent / "templates" / "conventions"
    target_root = root / AGENT_CONVENTIONS_DIRECTORY
    source = source_root / "README.md"
    target = target_root / "README.md"
    if target.exists() or not source.exists():
        return []
    target_root.mkdir(parents=True, exist_ok=True)
    target.write_text(source.read_text(encoding="utf-8"), encoding="utf-8")
    return [target]


def _resolve_init_development_mode(config: Path, requested: str | None) -> tuple[str, bool]:
    """Lê, normaliza e persiste o modo antes de instalar instruções de agente."""
    try:
        config_data = load_config(config.parent.parent)
    except (OSError, UnicodeError, ValueError):
        config_data = {}
        config_data = {}
    backlog_config = config_data.setdefault("backlog", {})
    if not isinstance(backlog_config, dict):
        backlog_config = {}
        config_data["backlog"] = backlog_config
    mode = requested if requested in {"sequential", "separated"} else backlog_config.get("development_mode")
    if mode not in {"sequential", "separated"}:
        mode = "sequential"
    changed = backlog_config.get("development_mode") != mode
    if changed:
        backlog_config["development_mode"] = mode
        save_config(config.parent.parent, config_data)
    return mode, changed


def init_project(root: Path, integrations: tuple[str, ...] = ("codex",), development_mode: str | None = None) -> list[Path]:
    """Inicializa a estrutura do projeto e instala as skills dos agentes.
    Cria as pastas internas de execuções/features e sincroniza sempre os templates
    Markdown empacotados para .agents/skills, incluindo as regras de especificação
    planejada dos Draws antes da implementação existir.
    """
    created: list[Path] = migrate_legacy_project(root)
    created.extend(remove_persisted_run_diffs(root))
    for directory in (
        looper_dir(root) / "runs",
        looper_dir(root) / "features",
        *(root / AGENT_SKILL_DIRECTORIES[integration] for integration in integrations),
    ):
        if not directory.exists():
            directory.mkdir(parents=True)
            created.append(directory)

    config = config_path(root)
    if not config.exists():
        save_config(root, {
                    "test_commands": [],
                    "testing": {"profile": "mvp"},
                    "contract": {
                        "enabled": True,
                        "code_language": "python",
                        "description_language": "pt-BR",
                        "short_description_max_chars": 160,
                    },
                    "static_analysis": {
                        "enabled": True,
                        "adapter_command": None,
                        "contract_version": "1",
                        "allow_marked_test_credentials": True,
                        "exceptions": [],
                        "quality": {
                            "functions": {
                                "max_lines": {"warning": 100, "blocking": 150},
                                "max_complexity": {"warning": 10, "blocking": 25},
                            },
                            "tests": {
                                "max_lines": {"warning": 80, "blocking": 160},
                            },
                        },
                    },
                    "tracked_extensions": sorted(list(DEFAULT_CODE_EXTENSIONS)),
                    "backlog": {
                        "test_loop_enabled": True,
                        "bootstrap_task": True,
                        "bootstrap_opt_out": False,
                        "l2_verification_interval": 0,
                        "final_verification_task": False,
                        "task_batch_size": 1,
                        "task_batch_scope": "task",
                        "task_delivery_scope": "task",
                        "development_mode": "sequential",
                        "test_loop": {
                            "mode": "task_order",
                            "batch_size": 1,
                            "scope": "both",
                            "include_level_2": True,
                            "l2_children_mode": "none",
                            "l3_loop_enabled": True,
                            "l3_include_parent": True,
                        },
                        "implementation_loop": {
                            "mode": "task_order",
                            "batch_size": 1,
                            "l2_children_mode": "none",
                            "l3_loop_enabled": True,
                            "l3_include_parent": True,
                        },
                        "min_task_interval_seconds": 0,
                        "l2_post_verification_tasks": False,
                        "level_2_meaning": "Tela",
                        "level_3_meaning": "Regra de negócio e detalhes da tela",
                    },
                    "version": 1,
                })
        created.append(config)

    created.extend(ensure_static_analysis_defaults(config))

    created.extend(ensure_draw_workspace(root, include_example=True))
    created.extend(ensure_improvement_workspace(root))
    created.extend(ensure_runs_workspace(root))
    data = load_config(root)
    changed = False
    if "instructions" not in data:
        data["instructions"] = {"backend": DEFAULT_BACKEND_LOGGING_INSTRUCTION, "frontend": "", "change": ""}
        changed = True
    if "review" not in data:
        data["review"] = {}
        changed = True
    if changed:
        save_config(root, data)
        created.append(config)
    created.extend(ensure_review_workspace(root))
    created.extend(ensure_agent_conventions(root))
    design_path = ensure_design_document(root)
    if design_path not in created:
        created.append(design_path)
    created.extend(ensure_gitignore(root, integrations))

    for integration in integrations:
        skill_dir = root / AGENT_SKILL_DIRECTORIES[integration]
        for retired in RETIRED_AGENT_SKILLS:
            retired_dir = skill_dir / retired
            if retired_dir.exists():
                shutil.rmtree(retired_dir, ignore_errors=True)
        for source in agent_templates():
            name = source.parent.name
            sources = [source]
            openai_metadata = source.parent / "agents" / "openai.yaml"
            if integration == "codex" and openai_metadata.exists():
                sources.append(openai_metadata)
            sources.extend(
                path for path in sorted(source.parent.rglob("*"))
                if path.is_file()
                and (
                    path.parent.name == "scripts"
                    or source.parent.name == "backend-developer"
                )
                and "open-design" not in path.relative_to(source.parent).parts
                and path != source
                and path != openai_metadata
            )
            for skill_source in sources:
                relative = skill_source.relative_to(source.parent)
                target = skill_dir / name / relative
                source_text = skill_source.read_text(encoding="utf-8")
                if not target.exists() or target.read_text(encoding="utf-8") != source_text:
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_text(source_text, encoding="utf-8")
                    if target not in created:
                        created.append(target)
            open_design_source = source.parent / "open-design"
            if open_design_source.is_dir():
                open_design_target = skill_dir / name / "open-design"
                # The resource library is versioned independently from the
                # primary skill. Always sync it so a later package release
                # can add or update SKILL-secondary.md in an existing project.
                shutil.copytree(open_design_source, open_design_target, dirs_exist_ok=True)
                if open_design_target not in created:
                    created.append(open_design_target)
                for legacy_skill in open_design_target.rglob("SKILL.md"):
                    secondary_resource = legacy_skill.with_name("SKILL-secondary.md")
                    if secondary_resource.exists():
                        legacy_skill.unlink()
        config_mode, config_changed = _resolve_init_development_mode(config, development_mode)
    if config_changed and config not in created:
        created.append(config)
    created.extend(ensure_agent_instructions(root, integrations, config_mode))
    return created


def ensure_static_analysis_defaults(config_path: Path) -> list[Path]:
    """Completa configurações antigas sem substituir escolhas existentes."""
    try:
        config_data = load_config(config_path.parent.parent)
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return []
    if not isinstance(config_data, dict):
        return []
    static_config = config_data.get("static_analysis")
    if static_config is None:
        static_config = {}
        config_data["static_analysis"] = static_config
    if not isinstance(static_config, dict):
        return []
    changed = False
    if "frontend" in static_config:
        del static_config["frontend"]
        changed = True
    defaults = {
        "enabled": True,
        "adapter_command": None,
        "contract_version": "1",
        "allow_marked_test_credentials": True,
        "exceptions": [],
    }
    for key, value in defaults.items():
        if key not in static_config:
            static_config[key] = value
            changed = True
    if changed:
        save_config(config_path.parent.parent, config_data)
        return [config_path]
    return []


def _installed_integrations(root: Path) -> tuple[str, ...]:
    """Retorna integrações que já têm um diretório de skills no projeto."""
    return tuple(
        integration
        for integration, relative in AGENT_SKILL_DIRECTORIES.items()
        if (root / relative).is_dir()
    )


def _managed_skills_block(integrations: tuple[str, ...]) -> str:
    """Monta regras explícitas para skills empacotadas, preservando extras locais."""
    lines = [
        MANAGED_SKILLS_BLOCK_START,
        ".agents/*",
        "!.agents/",
        "!.agents/skills/",
        "!.agents/skills/*/",
    ]
    roots: list[str] = []
    for integration in integrations:
        relative = AGENT_SKILL_DIRECTORIES.get(integration)
        if relative is None or relative in roots:
            continue
        roots.append(relative)
        for source in agent_templates():
            lines.append(f"{relative}/{source.parent.name}/")
    # Conventions are project documentation and must remain versionable even
    # when a project previously ignored the whole .agents directory.
    lines.extend(
        (
            "!.agents/conventions/",
            "!.agents/conventions/**",
            # Run history is evidence and must remain versionable even when a
            # project previously ignored the whole .looper directory.
            "!.looper/",
            "!.looper/runs/",
            "!.looper/runs/**",
        )
    )
    lines.append(MANAGED_SKILLS_BLOCK_END)
    return "\n".join(lines)


def ensure_gitignore(root: Path, integrations: tuple[str, ...] | None = None) -> list[Path]:
    """Adiciona regras seguras e idempotentes ao gitignore do projeto.
    Preserva regras existentes, ignora auxiliares de .agents e skills
    empacotadas, mantendo skills extras, convenções e runs disponíveis para
    versionamento.
    """
    path = root / ".gitignore"
    existing = path.read_text(encoding="utf-8") if path.exists() else ""
    lines = existing.splitlines()
    missing = [rule for rule in GITIGNORE_RULES if rule not in lines]
    updated = existing
    if missing:
        if updated and not updated.endswith("\n"):
            updated += "\n"
        if updated and not updated.endswith("\n\n"):
            updated += "\n"
        updated += "\n".join(missing) + "\n"

    selected_integrations = integrations if integrations is not None else _installed_integrations(root)
    managed_block = _managed_skills_block(selected_integrations)
    block_match = MANAGED_SKILLS_BLOCK_PATTERN.search(updated)
    if block_match:
        updated = updated[:block_match.start()] + managed_block + "\n" + updated[block_match.end():]
    else:
        if updated and not updated.endswith("\n"):
            updated += "\n"
        if updated and not updated.endswith("\n\n"):
            updated += "\n"
        updated += managed_block + "\n"

    if updated == existing:
        return []
    path.write_text(updated, encoding="utf-8")
    return [path]


def agent_templates() -> list[Path]:
    """Localiza os arquivos de template SKILL.md distribuídos com o pacote.
    Percorre o diretório de templates de agentes e retorna os caminhos em ordem alfabética.
    """
    templates = Path(__file__).parent / "templates" / "agents"
    return sorted(
        source
        for source in templates.glob("*/SKILL.md")
        if source.parent.name not in RETIRED_AGENT_SKILLS
    )


def execute_test_suite(root: Path, suite: dict[str, Any]) -> tuple[subprocess.CompletedProcess, dict[str, Any]]:
    """Executa uma suíte configurada e normaliza falhas de processo ou timeout.
    Retorna evidência estruturada sem interromper as demais suítes do alias global.
    """
    name = str(suite.get("name") or "unnamed")
    command = suite.get("command")
    started = time.monotonic()
    if not isinstance(command, list) or not command or not all(isinstance(argument, str) for argument in command):
        process = subprocess.CompletedProcess(command or [], 2, "", "command deve ser uma lista não vazia de strings")
    else:
        try:
            process = subprocess.run(
                command,
                cwd=root,
                text=True,
                capture_output=True,
                timeout=suite.get("timeout"),
            )
        except subprocess.TimeoutExpired as error:
            stdout = error.stdout.decode() if isinstance(error.stdout, bytes) else (error.stdout or "")
            stderr = error.stderr.decode() if isinstance(error.stderr, bytes) else (error.stderr or "")
            process = subprocess.CompletedProcess(command, 124, stdout, stderr + "\ntimeout da suíte excedido")
        except OSError as error:
            process = subprocess.CompletedProcess(command, 127, "", f"não foi possível executar a suíte: {error}")
    duration = round(time.monotonic() - started, 6)
    report = {
        "name": name,
        "command": command,
        "exit_code": process.returncode,
        "status": "passed" if process.returncode == 0 else "failed",
        "duration_seconds": duration,
    }
    return process, report


def get_suite_skip_reason(
    suite: dict[str, Any],
    profile: str,
    include_suites: set[str] | None,
    exclude_suites: set[str],
    approve_actions: bool,
    include_playwright: bool = False,
) -> str | None:
    """Decide deterministicamente se uma suíte deve ser pulada pelo alias global.
    Filtros explícitos prevalecem sobre perfil e enabled, mas nunca sobre aprovação obrigatória.
    """
    name = str(suite.get("name") or "unnamed")
    if name in exclude_suites:
        return "excluded"
    suite_type = str(suite.get("type", suite.get("kind", ""))).strip().lower()
    if suite_type == "playwright" and not include_playwright:
        return "playwright_opt_in_required"
    explicitly_included = include_suites is not None and name in include_suites
    if include_suites is not None and not explicitly_included:
        return "not_selected"
    if not explicitly_included:
        if suite.get("enabled") is False:
            return "disabled"
        profiles = suite.get("profiles")
        if isinstance(profiles, list) and profiles and profile not in profiles:
            return "profile_not_selected"
    if suite.get("requires_approval") is True and not approve_actions:
        return "approval_required"
    return None


def build_not_executed_suite_report(suite: dict[str, Any], reason: str) -> dict[str, Any]:
    """Cria evidência explícita para uma suíte não executada.
    Preserva nome e comando para que o usuário possa revisar e liberar a ação depois.
    """
    return {
        "name": str(suite.get("name") or "unnamed"),
        "command": suite.get("command"),
        "exit_code": None,
        "status": "not_executed",
        "duration_seconds": 0.0,
        "reason": reason,
    }


def _compact_output(value: str | None, limit: int = 1200) -> str:
    """Mantém mensagens úteis e omite dumps extensos de subprocessos."""
    text = (value or "").strip()
    if not text:
        return ""
    if len(text) <= limit and not (text.startswith("{") and text.endswith("}")):
        return text
    return f"<saída omitida: {len(text)} caracteres>"


def _static_analysis_summary(report: dict[str, Any]) -> dict[str, Any]:
    """Resume o contrato estático sem imprimir símbolos e dependências inteiros."""
    findings = report.get("quality_findings", [])
    findings = findings if isinstance(findings, list) else []
    blocking_findings = [
        {
            key: finding[key]
            for key in ("kind", "file", "draw_id", "node_id", "symbol_id")
            if key in finding
        }
        for finding in findings
        if isinstance(finding, dict) and finding.get("severity") == "blocking"
    ]
    return {
        "status": report.get("status"),
        "reason": report.get("reason"),
        "symbols": len(report.get("symbols", [])) if isinstance(report.get("symbols", []), list) else 0,
        "dependencies": len(report.get("dependencies", [])) if isinstance(report.get("dependencies", []), list) else 0,
        "quality_findings": len(findings),
        "blocking_findings": len(blocking_findings),
        "blocking_details": blocking_findings,
        "errors": len(report.get("errors", [])) if isinstance(report.get("errors", []), list) else 0,
    }


def run_tests(
    root: Path,
    include_suites: set[str] | None = None,
    exclude_suites: set[str] | None = None,
    approve_actions: bool = False,
    profile: str | None = None,
    include_playwright: bool = False,
):
    """Executa contratos, análise estática e as suítes de regressão do alias global.
    Suítes Playwright só são executadas quando ``include_playwright`` é verdadeiro.
    Consolida evidências por suíte e continua a execução mesmo quando uma delas falha.
    """
    run_id = uuid.uuid4().hex

    config = load_config(root)
    configured = config.get("test_commands")
    if not configured and config.get("test_command"):
        configured = [{"name": "all", "command": config["test_command"]}]
    suites = configured or []
    active_profile = profile or config.get("testing", {}).get("profile", "mvp")
    excluded = exclude_suites or set()

    violations = check_contract(root)
    backlog_report = check_backlog(root)
    static_report = run_static_analysis(root, run_id, config, get_workspace_files(root))
    write_static_analysis_kpis(root, static_report, config)
    # Um relatório estático pode conter fatos válidos mesmo quando o gate de
    # qualidade bloqueia a execução. Preserve os facts para rastreabilidade;
    # o status bloqueado continua sendo devolvido ao usuário e ao CI.
    if static_report["status"] in {"passed", "blocked"} and static_report.get("symbols"):
        refresh_traceability(root, static_report)
    output: list[str] = []
    errors: list[str] = []
    suite_reports: list[dict[str, Any]] = []
    exit_code = 1 if violations or static_report["status"] == "blocked" or backlog_report["status"] == "blocked" else 0
    if violations:
        output.append(f"[contract] status=blocked violations={len(violations)}")
    else:
        output.append("[contract] status=passed violations=0")
    output.append("[static-analysis] " + json.dumps(_static_analysis_summary(static_report), ensure_ascii=False))
    if static_report["status"] == "blocked":
        errors.append("[static-analysis] " + _compact_output("; ".join(static_report["errors"])))
    output.append("[backlog] " + json.dumps({key: value for key, value in backlog_report.items() if key != "remaining_task_ids"}, ensure_ascii=False))
    if backlog_report["status"] == "blocked":
        if backlog_report.get("missing_tests", 0):
            errors.append(
                f"[backlog] testes pendentes: {backlog_report['missing_tests']}"
                + (f"; tasks pendentes: {backlog_report['remaining']}" if backlog_report.get("remaining") else "")
            )
        else:
            errors.append(f"[backlog] tasks pendentes: {backlog_report['remaining']}")
    for suite in suites:
        skip_reason = get_suite_skip_reason(
            suite,
            active_profile,
            include_suites,
            excluded,
            approve_actions,
            include_playwright,
        )
        if skip_reason:
            suite_report = build_not_executed_suite_report(suite, skip_reason)
            suite_reports.append(suite_report)
            hint = "; execute novamente com --approve-actions após confirmar" if skip_reason == "approval_required" else ""
            output.append(f"[{suite_report['name']}] status=not_executed reason={skip_reason}{hint}")
            if suite.get("required") is True and skip_reason == "approval_required":
                exit_code = exit_code or 1
            continue
        suite_process, suite_report = execute_test_suite(root, suite)
        suite_output = _compact_output(suite_process.stdout)
        if suite_output:
            suite_report["output"] = suite_output
        suite_reports.append(suite_report)
        output.append(f"[{suite_report['name']}] status={suite_report['status']} exit_code={suite_report['exit_code']}" + (f" output={suite_output}" if suite_output else ""))
        suite_error = _compact_output(suite_process.stderr)
        if suite_error:
            errors.append(f"[{suite_report['name']}] {suite_error}")
        exit_code = exit_code or suite_process.returncode
    if not suites:
        output.append("[all] status=not_executed reason=setup_required")
        suite_reports.append(
            {
                "name": "all",
                "command": [],
                "status": "not_executed",
                "reason": "setup_required",
                "exit_code": None,
                "duration_seconds": 0,
            }
        )
        exit_code = 1
    summary = {
        "total": len(suite_reports),
        "passed": sum(1 for suite in suite_reports if suite["status"] == "passed"),
        "failed": sum(1 for suite in suite_reports if suite["status"] == "failed"),
        "not_executed": sum(1 for suite in suite_reports if suite["status"] == "not_executed"),
    }
    output.append("[global-summary] " + json.dumps(summary, ensure_ascii=False))
    process = subprocess.CompletedProcess(suites, exit_code, "\n".join(output), "\n".join(errors))
    result = {
        "run_id": run_id,
        "commands": [suite["command"] for suite in suites],
        "exit_code": process.returncode,
        "status": "passed" if process.returncode == 0 else "blocked",
        "contract_violations": violations,
        "backlog": backlog_report,
        "static_analysis": static_report,
        "suites": suite_reports,
        "summary": summary,
        "profile": active_profile,
        "started_at": datetime.now(timezone.utc).isoformat(),
    }
    write_test_report(root, result)
    return process, result


def _parse_gitignore_dirs(root: Path) -> set[str]:
    """Lê o .gitignore e retorna os diretórios e arquivos para ignorar."""
    gitignore_path = root / ".gitignore"
    ignored_patterns = set()
    if gitignore_path.exists():
        try:
            lines = gitignore_path.read_text(encoding="utf-8").splitlines()
            for line in lines:
                line = line.strip()
                if line and not line.startswith("#") and not line.startswith("!"):
                    ignored_patterns.add(line)
        except Exception:
            pass
    return ignored_patterns


def _gitignored_paths(root: Path, relative_paths: list[str]) -> set[str]:
    """Resolve as regras atuais do ``.gitignore`` sem manter cache entre runs."""
    if not relative_paths:
        return set()
    ignored: set[str] = set()
    try:
        checked = subprocess.run(
            ["git", "check-ignore", "--no-index", "-z", "--stdin"],
            cwd=root,
            input="\0".join(relative_paths) + "\0",
            text=True,
            capture_output=True,
            check=False,
        )
        ignored.update(item for item in checked.stdout.split("\0") if item)

        # Dentro de um checkout, o Git já interpreta a precedência completa
        # das regras, inclusive padrões globais e exceções iniciadas por ``!``.
        # O fallback abaixo é somente para diretórios sem Git; aplicá-lo aqui
        # também faria um padrão como ``*`` ignorar arquivos liberados depois.
        worktree = subprocess.run(
            ["git", "rev-parse", "--is-inside-work-tree"],
            cwd=root,
            capture_output=True,
            text=True,
            check=False,
        )
        if worktree.returncode == 0 and worktree.stdout.strip() == "true":
            return ignored
    except OSError:
        pass

    import fnmatch

    patterns = _parse_gitignore_dirs(root)
    ignored_directories = {pattern[:-1].rstrip("/") for pattern in patterns if pattern.endswith("/")}
    for relative_path in relative_paths:
        path = Path(relative_path)
        if any(part in ignored_directories for part in path.parts):
            ignored.add(relative_path)
            continue
        for pattern in patterns:
            if pattern.endswith("/"):
                continue
            candidate_pattern = pattern.lstrip("/")
            if fnmatch.fnmatch(relative_path, candidate_pattern) or fnmatch.fnmatch(path.name, candidate_pattern):
                ignored.add(relative_path)
                break
    return ignored


def get_workspace_files(root: Path) -> list[str]:
    """Lista arquivos de código para análise sem ler nem guardar seu conteúdo."""
    tracked_exts = get_tracked_extensions(root)
    ignored_dirs = {".git", ".venv", "venv", "node_modules", *INTERNAL_STATE_DIRECTORIES, ".pytest_cache", "__pycache__"}

    gitignore_patterns = _parse_gitignore_dirs(root)
    for pattern in gitignore_patterns:
        if pattern.endswith("/"):
            ignored_dirs.add(pattern[:-1].split("/")[-1])

    candidates = [
        path for path in sorted(root.rglob("*"))
        if path.is_file()
        and path.suffix.lower() in tracked_exts
        and not ignored_dirs.intersection(path.parts)
    ]
    relative_candidates = [path.relative_to(root).as_posix() for path in candidates]
    ignored_by_git = _gitignored_paths(root, relative_candidates)
    return [relative for relative in relative_candidates if relative not in ignored_by_git]


def get_draw_snapshot(root: Path) -> dict[str, list[str]]:
    """Mapeia somente os JSONs lógicos dos desenhos para o histórico de logs.
    Exclui o índice operacional e arquivos fora da pasta direta de Draws.
    """
    draws_dir = looper_dir(root) / "draws"
    snapshot: dict[str, list[str]] = {}
    if not draws_dir.is_dir():
        return snapshot
    for path in sorted(draws_dir.glob("*.json")):
        if path.name == "index.json":
            continue
        try:
            rel_path = str(path.relative_to(root))
            snapshot[rel_path] = path.read_text(encoding="utf-8").splitlines()
        except (OSError, UnicodeDecodeError):
            continue
    return snapshot


def build_unified_diff(path: str, previous: list[str], current: list[str]) -> str:
    """Gera sob demanda o patch textual de um JSON lógico de Draw."""
    return "\n".join(
        difflib.unified_diff(
            previous,
            current,
            fromfile=f"a/{path}",
            tofile=f"b/{path}",
            lineterm="",
        )
    )


def get_incremental_draw_diff(root: Path) -> tuple[dict[str, Any], list[dict[str, Any]], dict[str, list[str]]]:
    """Compara os JSONs de Draws com o último ponto registrado por log.
    Não consulta GitHub, git diff ou arquivos de código da base.
    """
    previous_snapshot = get_previous_draw_snapshot(root)
    current_snapshot = get_draw_snapshot(root)
    total_added = 0
    total_deleted = 0
    detailed_draws: list[dict[str, Any]] = []
    all_keys = set(previous_snapshot.keys()) | set(current_snapshot.keys())

    for key in sorted(all_keys):
        previous_lines = previous_snapshot.get(key, [])
        current_lines = current_snapshot.get(key, [])
        if key not in previous_snapshot:
            status = "created"
        elif key not in current_snapshot:
            status = "deleted"
        elif previous_lines != current_lines:
            status = "modified"
        else:
            continue

        diff = build_unified_diff(key, previous_lines, current_lines)
        added = sum(1 for line in diff.splitlines() if line.startswith("+") and not line.startswith("+++"))
        deleted = sum(1 for line in diff.splitlines() if line.startswith("-") and not line.startswith("---"))
        total_added += added
        total_deleted += deleted
        detailed_draws.append({
            "path": key,
            "status": status,
            "lines_added": added,
            "lines_deleted": deleted,
            "diff": diff,
        })

    return {
        "incremental": True,
        "lines_added": total_added,
        "lines_deleted": total_deleted,
        "files_changed": len(detailed_draws),
    }, detailed_draws, current_snapshot



def get_head_diff_stats(root: Path) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """Mede alterações contra HEAD e retorna somente contagens numéricas."""
    extensions = get_tracked_extensions(root)
    worktree = subprocess.run(
        ["git", "rev-parse", "--is-inside-work-tree"],
        cwd=root,
        capture_output=True,
        text=True,
        check=False,
    )
    has_head = worktree.returncode == 0 and subprocess.run(
        ["git", "rev-parse", "--verify", "HEAD"],
        cwd=root,
        capture_output=True,
        text=True,
        check=False,
    ).returncode == 0

    tracked: dict[str, tuple[int, int]] = {}
    if has_head:
        numstat = subprocess.run(
            ["git", "diff", "--numstat", "-z", "--no-renames", "HEAD", "--"],
            cwd=root,
            capture_output=True,
            check=False,
        )
    else:
        numstat = None
    if numstat is not None and numstat.returncode == 0:
        for record in numstat.stdout.split(b"\0"):
            if not record:
                continue
            try:
                added_raw, deleted_raw, path_raw = record.split(b"\t", 2)
                path = os.fsdecode(path_raw)
                if Path(path).suffix.lower() not in extensions:
                    continue
                tracked[path] = (int(added_raw), int(deleted_raw))
            except (ValueError, UnicodeDecodeError):
                continue

    untracked: list[str] = []
    if worktree.returncode == 0:
        listing_mode = ["--others"] if has_head else ["--cached", "--others"]
        result = subprocess.run(
            ["git", "ls-files", *listing_mode, "--exclude-standard", "-z"],
            cwd=root,
            capture_output=True,
            check=False,
        )
        if result.returncode == 0:
            untracked = [
                os.fsdecode(item) for item in result.stdout.split(b"\0")
                if item and Path(os.fsdecode(item)).suffix.lower() in extensions
            ]
    else:
        untracked = get_workspace_files(root)

    candidates = sorted(set(tracked) | set(untracked))
    ignored = _gitignored_paths(root, candidates)
    detailed_files: list[dict[str, Any]] = []
    total_added = 0
    total_deleted = 0
    untracked_set = set(untracked)

    for path in candidates:
        if path in ignored or ".looper" in Path(path).parts:
            continue
        added, deleted = tracked.get(path, (0, 0))
        if path in untracked_set:
            try:
                added += len((root / path).read_text(encoding="utf-8").splitlines())
            except (OSError, UnicodeDecodeError):
                continue
        if added == 0 and deleted == 0:
            continue
        total_added += added
        total_deleted += deleted
        detailed_files.append({"path": path, "lines_added": added, "lines_deleted": deleted})

    return {
        "incremental": False,
        "comparison_base": "HEAD" if has_head else "empty",
        "lines_added": total_added,
        "lines_deleted": total_deleted,
        "files_changed": len(detailed_files),
    }, detailed_files


def is_rework_diff(diff_stats: dict[str, Any]) -> bool:
    """Identifica uma alteração grande o bastante para ser classificada como retrabalho.
    Usa a soma de linhas adicionadas e removidas para manter a regra determinística e auditável.
    """
    lines_added = int(diff_stats.get("lines_added", 0))
    lines_deleted = int(diff_stats.get("lines_deleted", 0))
    return lines_added >= REWORK_LINE_THRESHOLD and lines_deleted >= REWORK_LINE_THRESHOLD


def has_previous_logged_run(root: Path) -> bool:
    """Informa se já existe um log, sem ler ou persistir snapshots de código."""
    for path in (looper_dir(root) / "runs").glob("*/*_summary.json"):
        try:
            document = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError):
            continue
        if isinstance(document, dict) and isinstance(document.get("runs"), list) and document["runs"]:
            return True
    return False


def get_previous_draw_snapshot(root: Path) -> dict[str, list[str]]:
    """Lê o último snapshot exclusivo dos JSONs lógicos dos desenhos.
    Retorna vazio quando o histórico ainda não possui essa trilha.
    """
    candidates = sorted((looper_dir(root) / "runs").glob("*/*_snapshot.json"))
    latest: tuple[str, dict[str, list[str]]] | None = None
    for path in candidates:
        if path.parent.name == "data" or path.name.startswith("._"):
            continue
        try:
            document = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError):
            continue
        draws = document.get("draws_snapshot")
        runs = document.get("runs", [])
        timestamp = runs[-1].get("timestamp", "") if isinstance(runs, list) and runs and isinstance(runs[-1], dict) else ""
        if isinstance(draws, dict) and (latest is None or timestamp >= latest[0]):
            latest = (timestamp, draws)
    return latest[1] if latest else {}


def get_logged_draw_diff(root: Path, run_id: str | None = None) -> dict[str, Any] | None:
    """Calcula sob demanda o diff de Draws de um ponto de log.
    O patch não é persistido; snapshots de conteúdo são usados somente para reconstruí-lo.
    """
    candidates = sorted((looper_dir(root) / "runs").glob("*/*_snapshot.json"))
    records: list[tuple[str, dict[str, Any]]] = []
    for path in candidates:
        if path.parent.name == "data" or path.name.startswith("._"):
            continue
        try:
            document = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError):
            continue
        runs = document.get("runs", [])
        if not isinstance(runs, list):
            continue
        for run in runs:
            if not isinstance(run, dict) or not isinstance(run.get("run_id"), str):
                continue
            if run_id is not None and run["run_id"] != run_id:
                continue
            records.append((str(run.get("timestamp", "")), {
                "run_id": run["run_id"],
                "timestamp": run.get("timestamp", ""),
                "draw_snapshot": document.get("draws_snapshot", {}),
            }))
    if not records:
        return None
    records.sort(key=lambda record: record[0])
    matching = [record for record in records if run_id is None or record[1]["run_id"] == run_id]
    if not matching:
        return None
    timestamp, selected = matching[-1]
    current = selected["draw_snapshot"] if isinstance(selected["draw_snapshot"], dict) else {}
    previous = {}
    prior = [record for record in records if record[0] < timestamp]
    if prior:
        candidate = prior[-1][1]["draw_snapshot"]
        previous = candidate if isinstance(candidate, dict) else {}
    all_keys = set(previous) | set(current)
    draws: list[dict[str, Any]] = []
    for key in sorted(all_keys):
        old = previous.get(key, [])
        new = current.get(key, [])
        if old == new:
            continue
        patch = build_unified_diff(key, old, new)
        draws.append({
            "path": key,
            "status": "created" if key not in previous else "deleted" if key not in current else "modified",
            "lines_added": sum(1 for line in patch.splitlines() if line.startswith("+") and not line.startswith("+++")),
            "lines_deleted": sum(1 for line in patch.splitlines() if line.startswith("-") and not line.startswith("---")),
            "diff": patch,
        })
    return {"run_id": selected["run_id"], "timestamp": selected["timestamp"], "draws": draws}


def record_run_entry(root: Path, description: str, work_types: list[str]) -> Path:
    """Registra metadados e contagens sem persistir patches ou conteúdo de código."""
    if not description or not description.strip():
        raise ValueError("A descrição da alteração não pode ser vazia.")
    normalized_types = [t.strip().lower() for t in work_types if t and t.strip()]
    if not normalized_types:
        raise ValueError("Ao menos um tipo de trabalho deve ser informado (bug, teste, implementacao, refactor).")
    invalid_types = set(normalized_types) - VALID_WORK_TYPES
    if invalid_types:
        raise ValueError(
            f"Tipos de trabalho inválidos: {', '.join(sorted(invalid_types))}. Permitidos: bug, teste, implementacao, refactor."
        )

    run_id = uuid.uuid4().hex
    timestamp = datetime.now(timezone.utc).isoformat()
    diff_stats, detailed_files = get_head_diff_stats(root)
    draw_diff_stats, draw_diffs, draw_snapshot = get_incremental_draw_diff(root)
    checkpoint = not diff_stats.get("lines_added") and not diff_stats.get("lines_deleted")
    if has_previous_logged_run(root) and is_rework_diff(diff_stats) and "refactor" not in normalized_types:
        normalized_types.append("refactor")
    entry = RunLogEntry(
        run_id=run_id,
        timestamp=timestamp,
        description=description.strip(),
        work_types=normalized_types,
        diff_stats=diff_stats,
        checkpoint=checkpoint,
        detailed_files=detailed_files,
        draw_diff_stats=draw_diff_stats,
        draw_diffs=draw_diffs,
        draw_snapshot=draw_snapshot,
    )
    runs_dir = looper_dir(root) / "runs"
    summary_file = entry.write(runs_dir)
    update_runs_index(root, summary_file)
    return summary_file
