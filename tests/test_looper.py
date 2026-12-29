import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
from typer.testing import CliRunner

from looper.cli import app
from looper.core import agent_templates, init_project, migrate_legacy_project


runner = CliRunner()


def test_init_is_idempotent_and_installs_codex_agents(tmp_path: Path, monkeypatch):
    """Inicializa a estrutura do projeto e garante idempotência no comando init.
    Executa looper init duas vezes e valida se config.yaml e skills são criados sem erros.
    """
    monkeypatch.chdir(tmp_path)
    first = runner.invoke(app, ["init"])
    second = runner.invoke(app, ["init"])
    assert first.exit_code == 0
    assert second.exit_code == 0
    assert (tmp_path / ".looper/config.yaml").exists()
    assert (tmp_path / ".agents/skills/test-loop/SKILL.md").exists()
    application_skill = (tmp_path / ".agents/skills/test-application/SKILL.md").read_text(encoding="utf-8").lower()
    assert "pgtap" in application_skill
    assert "uma falha não autoriza repetir casos aprovados" in " ".join(application_skill.split())
    assert (tmp_path / ".agents/skills/script-reuse/SKILL.md").exists()
    assert (tmp_path / ".agents/skills/rsi/SKILL.md").exists()
    rsi_skill = (tmp_path / ".agents/skills/rsi/SKILL.md").read_text(encoding="utf-8")
    assert "Use um script ou CLI quando a tarefa" in rsi_skill
    assert "Não crie um wrapper vazio" in rsi_skill
    assert "deploy feito pela interface web do provedor" in rsi_skill
    assert "convenção detalhada é suficiente" in rsi_skill
    assert "pergunte se o usuário autoriza criar e refinar um script de navegador" in rsi_skill
    assert "tanto outro agente quanto uma pessoa" in rsi_skill
    assert "sem depender de contexto tácito" in rsi_skill
    assert "critérios de aceite objetivos" in rsi_skill
    assert ".agents/conventions/<assunto>.md" in rsi_skill
    script_reuse = (tmp_path / ".agents/skills/script-reuse/SKILL.md").read_text(encoding="utf-8")
    assert "builds, deploys" in script_reuse.lower()
    assert "ponto de entrada executável" in script_reuse
    assert "um fluxo pela interface web, como um deploy" in script_reuse.lower()
    assert "pergunte se o usuário autoriza tentar" in script_reuse
    assert "distintos de scripts de teste" in script_reuse
    playwright_skill = (tmp_path / ".agents/skills/playwright-mcp/SKILL.md").read_text(encoding="utf-8")
    assert "opção válida, distinta de um script de teste" in playwright_skill
    assert "pergunte se o usuário autoriza criar e refinar" in playwright_skill
    assert "Nunca persista cookies" in playwright_skill
    assert (tmp_path / ".agents/skills/playwright-human-cursor/SKILL.md").exists()
    cursor_skill = (tmp_path / ".agents/skills/playwright-human-cursor/SKILL.md").read_text(encoding="utf-8")
    assert "page.mouse.move(x, y, { steps: 1 })" in cursor_skill
    assert "moveAndClick" in cursor_skill
    assert (tmp_path / ".agents/conventions/README.md").exists()
    assert sorted(path.name for path in (tmp_path / ".agents/conventions").glob("*.md")) == ["README.md"]
    conventions = (tmp_path / ".agents/conventions/README.md").read_text(encoding="utf-8")
    assert "orientação técnica específica" in conventions
    assert "contratos de APIs/apps externos" in conventions
    assert "regras de negócio" in conventions
    agents = (tmp_path / "AGENTS.md").read_text(encoding="utf-8")
    assert "somente para visão geral, operação, escopo e rastreabilidade" in agents
    assert "Antes de adicionar ou atualizar uma biblioteca" in agents
    assert "roteamento de skills" in agents.lower()
    assert "perguntas nos draws são registros q&a" in agents.lower()
    assert "essa restrição não elimina os testes de regressão" in agents.lower()
    assert "pergunte ao usuário se cada achado é real ou falso positivo" in agents.lower()
    assert "$script-reuse" in agents
    assert "crie um script shell/Python ou comando/CLI adequado" in agents
    assert "fontes oficiais" in agents
    assert "registre o contrato no `AGENTS.md`" not in agents
    assert not (tmp_path / ".agents/skills/create-tests-backlog").exists()
    assert not (tmp_path / ".agents/skills/e2e-tester").exists()
    assert not (tmp_path / ".agents/skills/feature").exists()
    assert not (tmp_path / ".agents/skills/implement-backlog").exists()
    assert (tmp_path / ".agents/skills/implement-frontend/SKILL.md").exists()
    assert (tmp_path / ".agents/skills/prototype/SKILL.md").exists()
    assert (tmp_path / ".agents/skills/implement-backend/SKILL.md").exists()
    assert (tmp_path / ".agents/skills/setup/SKILL.md").exists()
    assert (tmp_path / ".agents/skills/static-analysis/SKILL.md").exists()
    assert not (tmp_path / ".agents/skills/modern-web-guidance").exists()
    assert (tmp_path / ".agents/skills/documentation-conventions/SKILL.md").exists()
    assert (tmp_path / ".agents/skills/global-design/SKILL.md").exists()
    assert (tmp_path / ".agents/skills/system-design/SKILL.md").exists()
    assert (tmp_path / ".agents/skills/draw-feature/SKILL.md").exists()
    assert (tmp_path / ".agents/skills/draw-improve/SKILL.md").exists()
    assert (tmp_path / ".agents/skills/draw-interaction/SKILL.md").exists()
    assert (tmp_path / ".agents/skills/implement-change/SKILL.md").exists()
    prototype = (tmp_path / ".agents/skills/prototype/SKILL.md").read_text(encoding="utf-8").lower()
    assert "protótipos" in prototype or "prototype" in prototype
    assert "get_mock_fake" in prototype
    assert "one project json mock file" in prototype
    assert "does not use looper backlog or implementation loops" in prototype
    planned_level_two = (tmp_path / ".agents/skills/draw-system-level-2/SKILL.md").read_text(encoding="utf-8").lower()
    planned_level_three = (tmp_path / ".agents/skills/draw-system-level-3/SKILL.md").read_text(encoding="utf-8").lower()
    assert "subfluxo pode ser gerado sem código" in planned_level_two
    assert "pode ser criado antes da implementação" in planned_level_three
    assert "nunca crie um símbolo placeholder" in planned_level_three
    assert not (tmp_path / ".agents/skills/missing/SKILL.md").exists()
    for level in range(1, 4):
        assert (tmp_path / ".agents/skills" / f"draw-system-level-{level}" / "SKILL.md").exists()
        assert (tmp_path / ".agents/skills" / f"draw-system-level-{level}" / "agents/openai.yaml").exists()
    assert (tmp_path / ".agents/skills/draw-improve/agents/openai.yaml").exists()
    assert (tmp_path / "AGENTS.md").exists()
    assert "looper test" in (tmp_path / "AGENTS.md").read_text(encoding="utf-8")
    assert "$global-design" in (tmp_path / "AGENTS.md").read_text(encoding="utf-8")
    assert "$system-design" in (tmp_path / "AGENTS.md").read_text(encoding="utf-8")
    assert "$playwright-human-cursor" in (tmp_path / "AGENTS.md").read_text(encoding="utf-8")
    assert "escala tipográfica centralizada" in (tmp_path / "AGENTS.md").read_text(encoding="utf-8")
    assert "tokens globais semânticos" in (tmp_path / "AGENTS.md").read_text(encoding="utf-8")
    assert "Modularidade de frontend" in (tmp_path / "AGENTS.md").read_text(encoding="utf-8")
    assert "não concentre toda a página em uma folha grande" in (tmp_path / "AGENTS.md").read_text(encoding="utf-8")
    assert "$modern-web-guidance" not in (tmp_path / "AGENTS.md").read_text(encoding="utf-8")
    assert "subagentes" in (tmp_path / "AGENTS.md").read_text(encoding="utf-8")
    assert "herdr" in (tmp_path / "AGENTS.md").read_text(encoding="utf-8")
    system_design = (tmp_path / ".agents/skills/system-design/SKILL.md").read_text(encoding="utf-8")
    assert "design system" in system_design
    assert "`.looper/design.html`" in system_design
    assert "desktop e mobile" in system_design
    assert "não crie valores ad hoc" in system_design
    assert "playwright-cli" in (tmp_path / ".agents/skills/test-loop/SKILL.md").read_text().lower()
    assert not (tmp_path / ".agents/skills/create-tests/SKILL.md").exists()
    assert not (tmp_path / ".agents/skills/implement/SKILL.md").exists()
    playwright_skill = (tmp_path / ".agents/skills/playwright-testing/SKILL.md").read_text(encoding="utf-8")
    assert "npx playwright-cli" in playwright_skill
    assert "Navegar não é obrigatório" in playwright_skill
    assert "estrutura acessível" in playwright_skill
    assert "Sistema com persistência" in playwright_skill
    assert "persistence_not_executed" in playwright_skill
    assert "banco de teste isolado" in playwright_skill
    assert "nunca use “último registro”" in playwright_skill
    for source in agent_templates():
        installed = tmp_path / ".agents" / "skills" / source.parent.name / "SKILL.md"
        assert installed.read_text(encoding="utf-8") == source.read_text(encoding="utf-8")
        metadata = source.parent / "agents" / "openai.yaml"
        assert metadata.exists()
        installed_metadata = tmp_path / ".agents" / "skills" / source.parent.name / "agents" / "openai.yaml"
        assert installed_metadata.read_text(encoding="utf-8") == metadata.read_text(encoding="utf-8")
    assert not (tmp_path / "PLAYWRIGHT_GUIDE.md").exists()


def test_init_migrates_legacy_looper_state_and_text_references(tmp_path: Path):
    """Converte um projeto inicializado pelo STDD sem apagar seu estado.
    Move `.stdd` para `.looper` e atualiza referências textuais em arquivos do projeto.
    """
    legacy = tmp_path / ".stdd"
    (legacy / "draws").mkdir(parents=True)
    (legacy / "config.json").write_text('{"legacy": true}\n', encoding="utf-8")
    (legacy / "draws" / "journey.json").write_text(
        '{"draw_file": ".stdd/draws/journey.json", "tool": "STDD"}\n',
        encoding="utf-8",
    )
    (tmp_path / "AGENTS.md").write_text("Use stdd test e leia .stdd/config.json.\n", encoding="utf-8")
    (tmp_path / ".gitignore").write_text("# STDD managed rules\n", encoding="utf-8")

    result = runner.invoke(app, ["init", str(tmp_path), "--integration", "codex"])
    assert result.exit_code == 0, result.output

    assert not legacy.exists()
    migrated_config = json.loads((tmp_path / ".looper/config.json").read_text(encoding="utf-8"))
    assert migrated_config["legacy"] is True
    migrated_draw = (tmp_path / ".looper/draws/journey.json").read_text(encoding="utf-8")
    assert "looper" in migrated_draw.lower()
    assert "stdd" not in migrated_draw.lower()
    assert "looper test" in (tmp_path / "AGENTS.md").read_text(encoding="utf-8")
    assert "LOOPER managed rules" in (tmp_path / ".gitignore").read_text(encoding="utf-8")
    assert "STDD managed rules" not in (tmp_path / ".gitignore").read_text(encoding="utf-8")


def test_legacy_migration_skips_unwritable_and_dependency_files(tmp_path: Path, monkeypatch):
    """Não interrompe o init ao encontrar arquivos legíveis, mas protegidos.
    Dependências nativas como Pods também ficam fora da migração textual.
    """
    protected = tmp_path / "docs/protected.md"
    protected.parent.mkdir()
    protected.write_text("Use stdd aqui.\n", encoding="utf-8")
    dependency = tmp_path / "ios/Pods/ReactNativeDependencies/Headers/boost/static_assert.hpp"
    dependency.parent.mkdir(parents=True)
    dependency.write_text("stdd dependency\n", encoding="utf-8")

    original_write_text = Path.write_text

    def refuse_protected(path: Path, *args, **kwargs):
        """Simula a recusa de escrita em um arquivo do projeto.
        Permite que os demais arquivos sigam o fluxo original.
        """
        if path == protected:
            raise PermissionError("arquivo protegido")
        return original_write_text(path, *args, **kwargs)

    monkeypatch.setattr(Path, "write_text", refuse_protected)

    changed = migrate_legacy_project(tmp_path)

    assert protected not in changed
    assert protected.read_text(encoding="utf-8") == "Use stdd aqui.\n"
    assert dependency.read_text(encoding="utf-8") == "stdd dependency\n"


def test_init_always_synchronizes_existing_agent_skills(tmp_path: Path):
    """Atualiza skills já instaladas sempre que o init é executado.
    Confirma que uma versão antiga recebe o template atual sem opção adicional.
    """
    init_project(tmp_path)
    skill = tmp_path / ".agents/skills/draw-system-level-3/SKILL.md"
    skill.write_text("versao antiga", encoding="utf-8")

    init_project(tmp_path)

    assert skill.read_text(encoding="utf-8") == Path("src/looper/templates/agents/draw-system-level-3/SKILL.md").read_text(encoding="utf-8")


def test_init_installs_and_updates_all_backend_skill_subdirectories(tmp_path: Path):
    """Distribui a skill backend completa e atualiza instalações antigas.
    Preserva skills locais não relacionadas durante a sincronização.
    """
    init_project(tmp_path)
    installed = tmp_path / ".agents/skills/backend-developer"
    source = Path("src/looper/templates/agents/backend-developer")
    expected = sorted(path.relative_to(source) for path in source.rglob("*") if path.is_file())

    assert sorted(path.relative_to(installed) for path in installed.rglob("*") if path.is_file()) == expected

    local_skill = tmp_path / ".agents/skills/local-team/SKILL.md"
    local_backend_file = installed / "local-team-notes.md"
    local_skill.parent.mkdir(parents=True)
    local_skill.write_text("skill local", encoding="utf-8")
    local_backend_file.write_text("arquivo local", encoding="utf-8")
    for relative in expected:
        (installed / relative).write_text("versao antiga", encoding="utf-8")

    init_project(tmp_path)

    for relative in expected:
        assert (installed / relative).read_text(encoding="utf-8") == (source / relative).read_text(encoding="utf-8")
    assert local_skill.read_text(encoding="utf-8") == "skill local"
    assert local_backend_file.read_text(encoding="utf-8") == "arquivo local"


def test_init_backports_subagent_observation_policy_to_legacy_install(tmp_path: Path):
    """Atualiza AGENTS.md e a skill de subagentes em instalações antigas.
    Permite uma leitura curta sob demanda, mas mantém execução autônoma e sem polling.
    """
    init_project(tmp_path)

    legacy_agents = (
        "Projeto legado.\n\n"
        "<!-- Looper:BEGIN AGENT INSTRUCTIONS -->\n"
        "## Looper — Harness Control Layer\n\n"
        "- Use subagentes no Herdr, mas nunca leia scrollback ou output intermediário.\n"
        "<!-- Looper:END AGENT INSTRUCTIONS -->\n"
    )
    (tmp_path / "AGENTS.md").write_text(legacy_agents, encoding="utf-8")
    (tmp_path / ".agents/skills/subagents/SKILL.md").write_text("versao antiga", encoding="utf-8")

    init_project(tmp_path)

    agents = (tmp_path / "AGENTS.md").read_text(encoding="utf-8")
    skill = (tmp_path / ".agents/skills/subagents/SKILL.md").read_text(encoding="utf-8")
    template = Path("src/looper/templates/agents/subagents/SKILL.md").read_text(encoding="utf-8")
    assert "Projeto legado." in agents
    assert "somente sob demanda" in agents
    assert "--lines 20" in agents
    assert "não faça novas leituras automáticas" in agents
    assert "um único prompt inicial completo" in agents
    assert "modularize, centralize e reutilize" in agents
    assert "não edite a descrição" in agents
    assert "nova pergunta e uma resposta" in agents
    assert "primeiro crie ou atualize os testes Playwright" in agents
    assert "identifique quais outros testes podem ter sido afetados" in agents
    assert "evitar executá-lo duas vezes" in agents
    assert "não rode `looper test` imediatamente antes" in agents
    assert "looper test --playwright" in agents
    assert "nunca leia scrollback ou output intermediário" not in agents
    assert skill == template


def test_open_design_internal_skills_are_searchable_resources_only(tmp_path: Path):
    """Mantém recursos internos do Open Design fora do registro automático.
    Confere a origem e o destino depois da inicialização.
    """
    source_root = Path("src/looper/templates/agents/system-design/open-design")
    source_skills = sorted(source_root.rglob("SKILL-secondary.md"))

    assert source_skills
    assert not list(source_root.rglob("SKILL.md"))

    init_project(tmp_path)
    installed_root = tmp_path / ".agents/skills/system-design/open-design"
    installed_skills = sorted(installed_root.rglob("SKILL-secondary.md"))

    assert len(installed_skills) == len(source_skills)
    assert not list(installed_root.rglob("SKILL.md"))


def test_init_syncs_new_open_design_secondary_resources_on_existing_install(tmp_path: Path):
    """Atualiza a biblioteca secundária em instalações existentes.
    Remove um recurso e confirma que o init o restaura com craft presente.
    """
    init_project(tmp_path)
    installed_root = tmp_path / ".agents/skills/system-design/open-design"
    existing_secondary = next(installed_root.rglob("SKILL-secondary.md"))
    existing_secondary.unlink()
    assert (installed_root / "craft").is_dir()

    init_project(tmp_path)

    assert existing_secondary.exists()
    assert not list(installed_root.rglob("SKILL.md"))


def test_init_migrates_identifiable_open_design_resources(tmp_path: Path):
    """Remove nomes antigos de recursos internos durante a sincronização.
    Confirma que SKILL.md legado não permanece registrado no destino.
    """
    legacy = tmp_path / ".agents/skills/system-design/open-design/example/SKILL.md"
    resource = legacy.with_name("SKILL-secondary.md")
    resource.parent.mkdir(parents=True)
    legacy.write_text("recurso antigo\n", encoding="utf-8")
    resource.write_text("recurso pesquisável\n", encoding="utf-8")

    init_project(tmp_path)

    assert not legacy.exists()
    assert resource.exists()


def test_init_defers_language_specific_test_runner_to_setup(tmp_path: Path):
    """Mantém o init agnóstico e não escolhe um runner de linguagem antecipadamente.
    Chama init_project e verifica que a configuração inicial aguarda o setup da stack.
    """
    init_project(tmp_path)
    config = json.loads((tmp_path / ".looper/config.json").read_text())
    assert config["test_commands"] == []
    assert config["testing"]["profile"] == "mvp"
    assert config["backlog"]["bootstrap_task"] is True
    assert config["backlog"]["task_delivery_scope"] == "task"
    assert config["backlog"]["level_2_meaning"] == "Tela"
    assert config["backlog"]["level_3_meaning"] == "Regra de negócio e detalhes da tela"


def test_init_injects_agent_instruction_for_effective_development_mode(tmp_path: Path):
    """Renderiza no AGENTS.md a estratégia correspondente ao modo do init.
    Verifica o comportamento usando as entradas, fixtures e asserções específicas do cenário.
    """
    init_project(tmp_path, development_mode="separated")
    agents = (tmp_path / "AGENTS.md").read_text(encoding="utf-8")
    assert "O modo é separado" in agents
    assert "todos os nós L2 como frontend/view" in agents
    assert "o loop de testes não cria testes para L2" in agents
    assert "O modo é conjunto" not in agents

    init_project(tmp_path, development_mode="sequential")
    agents = (tmp_path / "AGENTS.md").read_text(encoding="utf-8")
    assert "O modo é conjunto" in agents
    assert "O modo é separado" not in agents


def test_init_cli_persists_mode_before_installing_agent_instructions(tmp_path: Path):
    """A flag do init atualiza config e AGENTS.md na mesma inicialização.
    Verifica o comportamento usando as entradas, fixtures e asserções específicas do cenário.
    """
    result = runner.invoke(app, ["init", str(tmp_path), "--development-mode", "separated"])

    assert result.exit_code == 0, result.output
    config = json.loads((tmp_path / ".looper/config.json").read_text(encoding="utf-8"))
    agents = (tmp_path / "AGENTS.md").read_text(encoding="utf-8")
    assert config["backlog"]["development_mode"] == "separated"
    assert "O modo é separado" in agents


def test_init_creates_static_analysis_without_frontend_policy(tmp_path: Path):
    """Inicializa análise geral sem criar um gate frontend.
    Confirma defaults de segurança e exceções sem política específica de interface.
    """
    init_project(tmp_path)

    config = json.loads((tmp_path / ".looper/config.json").read_text())
    assert "frontend" not in config["static_analysis"]
    assert config["static_analysis"]["exceptions"] == []


def test_init_creates_persistent_loop_instructions_without_overwriting_it(tmp_path: Path):
    """Cria a mensagem crítica vazia e preserva edição do projeto.
    Verifica o comportamento usando as entradas, fixtures e asserções específicas do cenário.
    """
    init_project(tmp_path)
    instructions = tmp_path / ".looper/loop-instructions.md"
    assert instructions.exists()
    assert instructions.read_text(encoding="utf-8") == ""
    instructions.write_text("Regra durável.", encoding="utf-8")
    init_project(tmp_path)
    assert instructions.read_text(encoding="utf-8") == "Regra durável."


def test_init_accepts_project_directory_argument(tmp_path: Path, monkeypatch):
    """Inicializa um projeto novo no diretório informado pelo usuário.
    Executa init com caminho relativo a outro diretório e confirma os artefatos no alvo.
    """
    monkeypatch.chdir(tmp_path)
    result = runner.invoke(app, ["init", "my-project"])

    assert result.exit_code == 0
    assert (tmp_path / "my-project/.looper/config.json").exists()
    assert (tmp_path / "my-project/.agents/skills/test-loop/SKILL.md").exists()
    assert not (tmp_path / ".looper").exists()


def test_init_rejects_file_as_project_directory(tmp_path: Path):
    """Rejeita um arquivo como destino de inicialização do projeto.
    Cria um arquivo e confirma que init falha sem escrever ao lado dele.
    """
    target = tmp_path / "not-a-directory"
    target.write_text("existing")

    result = runner.invoke(app, ["init", str(target)])

    assert result.exit_code == 1
    assert "diretório" in result.output.lower()


def test_init_keeps_framework_artifacts_in_looper_and_agent_skills_in_agents(tmp_path: Path):
    """Mantém artefatos do framework em .looper e skills de agentes em .agents/skills.
    Inicializa um projeto vazio e verifica que nenhum outro diretório ou arquivo é criado na raiz.
    """
    init_project(tmp_path)

    assert {path.name for path in tmp_path.iterdir()} == {".looper", ".agents", ".gitignore", "AGENTS.md"}
    assert (tmp_path / ".agents/skills/test-loop/SKILL.md").exists()
    assert (tmp_path / ".agents/conventions/README.md").exists()
    assert (tmp_path / ".agents/skills/implement-frontend/SKILL.md").exists()
    assert (tmp_path / ".agents/skills/implement-backend/SKILL.md").exists()
    assert not (tmp_path / ".agents/skills/implement-backlog").exists()
    assert (tmp_path / ".agents/skills/setup/SKILL.md").exists()
    assert not (tmp_path / ".agents/config.json").exists()
    assert (tmp_path / ".looper/config.json").exists()
    assert not (tmp_path / ".looper/draw.html").exists()
    assert (tmp_path / ".looper/draws/index.json").exists()
    assert (tmp_path / ".looper/draws/demo-inicial.json").exists()
    assert (tmp_path / ".looper/runs.html").exists()
    assert (tmp_path / ".looper/runs/index.json").exists()
    gitignore = (tmp_path / ".gitignore").read_text()
    assert ".env" in gitignore
    assert "*.pyc" in gitignore
    assert "__pycache__/" in gitignore
    assert ".cache/" in gitignore
    assert "*.cache" in gitignore
    assert ".coverage" in gitignore


def test_init_creates_conventions_index_without_overwriting_project_conventions(tmp_path: Path):
    """Cria o índice inicial e preserva convenções evoluídas pelo projeto.
    Executa init novamente depois de editar uma convenção local e confirma que o conteúdo permanece intacto.
    """
    init_project(tmp_path)
    assert sorted(path.name for path in (tmp_path / ".agents/conventions").glob("*.md")) == ["README.md"]
    convention = tmp_path / ".agents/conventions/backend.md"
    convention.write_text("# Backend\n\nDecisão confirmada do projeto.\n", encoding="utf-8")

    init_project(tmp_path)

    assert convention.read_text(encoding="utf-8") == "# Backend\n\nDecisão confirmada do projeto.\n"
    agents = (tmp_path / "AGENTS.md").read_text(encoding="utf-8")
    assert "## Convenções técnicas disponíveis" in agents
    assert "[Backend](.agents/conventions/backend.md)" in agents
    assert "Decisão confirmada do projeto." in agents


def test_init_update_does_not_inject_framework_conventions(tmp_path: Path):
    """Mantém a inicialização sem convenções padrão em novas sincronizações.
    Confirma que init repetido cria apenas o índice e preserva uma convenção do projeto.
    """
    init_project(tmp_path)
    project_convention = tmp_path / ".agents/conventions/project-rule.md"
    project_convention.write_text("---\nname: regra do projeto\ndescription: Decisão local.\n---\n", encoding="utf-8")

    init_project(tmp_path)

    assert project_convention.exists()
    assert not (tmp_path / ".agents/conventions/draw-specification-before-implementation.md").exists()
    assert not (tmp_path / ".agents/conventions/dynamic-screen-data.md").exists()
    assert sorted(path.name for path in (tmp_path / ".agents/conventions").glob("*.md")) == ["README.md", "project-rule.md"]


def test_init_injects_idempotent_instructions_for_all_agents(tmp_path: Path):
    """Atualiza os três arquivos locais de instruções sem duplicar o contrato Looper.
    Inicializa todas as integrações duas vezes e preserva o conteúdo previamente escrito pelo projeto.
    """
    (tmp_path / "AGENTS.md").write_text("# Regras do projeto\n\nNão remova este texto.\n", encoding="utf-8")

    init_project(tmp_path, integrations=("codex", "claude", "gemini"))
    first = {
        name: (tmp_path / name).read_text(encoding="utf-8")
        for name in ("AGENTS.md", "CLAUDE.md", "GEMINI.md")
    }
    init_project(tmp_path, integrations=("codex", "claude", "gemini"))

    for name, content in first.items():
        assert (tmp_path / name).read_text(encoding="utf-8") == content
        assert content.count("Looper:BEGIN AGENT INSTRUCTIONS") == 1
        assert "looper log" in content
        assert "commit" in content
        assert "push" in content
        assert "branch `main`" in content
        assert "uv tool install --force --editable ." not in content
        assert ".looper/design.html" in content
        assert "fonte obrigatória de decisões visuais" in content
        assert "Draws são a documentação oficial" in content
        assert "respeitando a hierarquia L2/L3" in content
    assert "Não remova este texto." in first["AGENTS.md"]


def test_init_uses_existing_claude_project_memory_file(tmp_path: Path):
    """Prefere a memória de projeto do Claude já existente quando ela está em .claude.
    Evita criar um segundo CLAUDE.md na raiz e preserva o conteúdo encontrado.
    """
    project_memory = tmp_path / ".claude/CLAUDE.md"
    project_memory.parent.mkdir()
    project_memory.write_text("# Claude do projeto\n", encoding="utf-8")

    init_project(tmp_path, integrations=("claude",))

    assert "Looper:BEGIN AGENT INSTRUCTIONS" in project_memory.read_text(encoding="utf-8")
    assert not (tmp_path / "CLAUDE.md").exists()


def test_init_preserves_existing_gitignore_and_does_not_duplicate_rules(tmp_path: Path):
    """Completa o gitignore existente sem apagar regras ou duplicar padrões Looper.
    Inicializa duas vezes um projeto com regra própria e conta uma ocorrência de cada padrão gerenciado.
    """
    gitignore = tmp_path / ".gitignore"
    gitignore.write_text("# regra do projeto\n*.log\n")

    init_project(tmp_path)
    init_project(tmp_path)

    content = gitignore.read_text()
    assert "# regra do projeto" in content
    assert "*.log" in content
    assert content.count(".env\n") == 1
    assert content.count("*.pyc\n") == 1


def test_init_ignores_packaged_skills_but_versions_extra_skills_and_conventions(tmp_path: Path):
    """Ignora skills empacotadas sem bloquear skills novas do projeto.
    Confirma também que convenções locais continuam versionáveis no Git.
    """
    init_project(tmp_path)
    official = tmp_path / ".agents/skills/system-design/SKILL.md"
    extra = tmp_path / ".agents/skills/projeto-local/SKILL.md"
    convention = tmp_path / ".agents/conventions/projeto.md"
    private_agent_file = tmp_path / ".agents/private.txt"
    run_file = tmp_path / ".looper/runs/2026-09-16/2026-09-16_summary.json"
    extra.parent.mkdir(parents=True)
    convention.write_text("regra local\n", encoding="utf-8")
    private_agent_file.write_text("estado local\n", encoding="utf-8")
    run_file.parent.mkdir(parents=True)
    run_file.write_text("{}\n", encoding="utf-8")

    subprocess.run(["git", "init"], cwd=tmp_path, capture_output=True, check=True)

    def ignored(path: Path) -> bool:
        """Consulta o estado de ignorância de um caminho no repositório.
        Usa o Git sem adicionar ou alterar arquivos versionados.
        """
        result = subprocess.run(
            ["git", "check-ignore", "--no-index", str(path.relative_to(tmp_path))],
            cwd=tmp_path,
            capture_output=True,
        )
        return result.returncode == 0

    assert ignored(official)
    assert not ignored(extra)
    assert not ignored(convention)
    assert ignored(private_agent_file)
    assert not ignored(run_file)


def test_init_restores_versionable_exceptions_after_broad_gitignore_rules(tmp_path: Path):
    """Preserva skills locais, convenções e runs mesmo após ignores amplos existentes.
    Inicializa um projeto com .agents e .looper já ignorados e verifica as exceções gerenciadas.
    """
    gitignore = tmp_path / ".gitignore"
    gitignore.write_text(".agents/\n.looper/\n")

    init_project(tmp_path)
    managed_gitignore = gitignore.read_text()
    local_skill = tmp_path / ".agents/skills/projeto-local/SKILL.md"
    local_skill.parent.mkdir(parents=True)
    local_skill.write_text("# Skill local\n", encoding="utf-8")
    local_convention = tmp_path / ".agents/conventions/projeto.md"
    local_convention.write_text("# Convenção local\n", encoding="utf-8")
    run_file = tmp_path / ".looper/runs/2026-09-16/summary.json"
    run_file.parent.mkdir(parents=True)
    run_file.write_text("{}\n", encoding="utf-8")
    ignored_agent_file = tmp_path / ".agents/private.txt"
    ignored_agent_file.write_text("privado\n", encoding="utf-8")

    subprocess.run(["git", "init"], cwd=tmp_path, capture_output=True, check=True)

    def ignored(path: Path) -> bool:
        """Consulta se um caminho está ignorado pelas regras do projeto.
        Usa o Git sem adicionar ou alterar arquivos versionados.
        """
        result = subprocess.run(
            ["git", "check-ignore", "--no-index", str(path.relative_to(tmp_path))],
            cwd=tmp_path,
            capture_output=True,
        )
        return result.returncode == 0

    assert not ignored(local_skill)
    assert not ignored(local_convention)
    assert not ignored(run_file)
    assert ignored(ignored_agent_file)

    init_project(tmp_path)
    assert gitignore.read_text() == managed_gitignore


def test_init_documents_tui_as_default_with_final_artifact_boundary(tmp_path: Path):
    """Publica TUI como padrão e separa o contexto por artefato final.
    Inicializa o projeto e verifica AGENTS.md e as skills de delegação instaladas.
    """
    init_project(tmp_path)

    agents = (tmp_path / "AGENTS.md").read_text(encoding="utf-8")
    subagents = (tmp_path / ".agents/skills/subagents/SKILL.md").read_text(encoding="utf-8")
    resolve_bug = (tmp_path / ".agents/skills/resolve-bug/SKILL.md").read_text(encoding="utf-8")

    assert "use sempre o Herdr com a TUI" in agents
    assert "não lê o scrollback" in subagents
    assert "leia apenas esse arquivo final" in subagents
    assert "TUI nativa do Herdr" in resolve_bug
    assert "relatório Markdown temporário" in resolve_bug
    assert "resolve-bug-report.md" in resolve_bug
    assert 'rm -f -- "$report_file"' in resolve_bug
    assert "Nunca leia `herdr agent read`" in resolve_bug
    assert "possível incompatibilidade" in resolve_bug
    assert "manifestos, lockfiles" in resolve_bug
    assert "evidências que a sustentem" in resolve_bug


def test_agents_are_loaded_from_markdown_templates():
    """Carrega as skills dos agentes a partir dos templates de arquivos SKILL.md.
    Chama agent_templates e valida a presença dos títulos dos agentes create-tests, implement e setup.
    """
    templates = {template.parent.name: template for template in agent_templates()}
    assert set(templates) == {
        "backend-developer",
        "global-design",
        "negative-spec",
        "test-loop",
        "test-application",
        "draw-interaction",
        "draw-feature",
        "draw-improve",
        "draw-system-level-1",
        "draw-system-level-2",
        "draw-system-level-3",
        "documentation-conventions",
        "implement-backend",
        "implement-frontend",
        "implement-change",
        "preview-front-end",
        "prototype",
        "playwright-human-cursor",
        "playwright-mcp",
        "rsi",
        "script-reuse",
        "resolve-bug",
        "playwright-testing",
        "mock-server",
        "system-design",
        "setup",
        "static-analysis",
        "subagents",
    }
    assert "# Test Loop" in templates["test-loop"].read_text()
    application_skill = " ".join(templates["test-application"].read_text().lower().split())
    assert "# test application" in application_skill
    assert "playwright" in application_skill and "lint" in application_skill and "pgtap" in application_skill
    assert "uma falha não autoriza repetir casos aprovados" in application_skill
    assert "validadores rápidos, rode-os novamente quando necessário" in application_skill
    assert "enquanto a aplicação não mudar" in application_skill
    assert "rode a suíte playwright completa uma vez" in application_skill
    assert "# Documentation & Conventions" in templates["documentation-conventions"].read_text()
    assert "# Backend Developer" in templates["backend-developer"].read_text()
    assert "# Negative Spec" in templates["negative-spec"].read_text()
    backend_root = Path("src/looper/templates/agents/backend-developer")
    assert (backend_root / "backend-logging/SKILL.md").exists()
    assert (backend_root / "backend-database-persistence/SKILL.md").exists()
    assert (backend_root / "backend-auth-security/SKILL.md").exists()
    assert "# Implement Frontend Agent" in templates["implement-frontend"].read_text()
    assert "# Implement Backend Agent" in templates["implement-backend"].read_text()
    assert "servidores locais" in templates["mock-server"].read_text()
    backend_skill = templates["backend-developer"].read_text().lower()
    assert "$backend-logging" in backend_skill
    assert "$backend-database-persistence" in backend_skill
    assert "$backend-auth-security" in backend_skill
    assert "skills independentes" in backend_skill
    assert "princípio de modularização, centralização e reutilização" in backend_skill
    assert "não duplique código" in backend_skill
    assert "uma única fonte de verdade" in backend_skill
    logging_skill = (Path("src/looper/templates/agents/backend-developer/backend-logging/SKILL.md")).read_text().lower()
    assert "exatamente quatro níveis" in logging_skill
    assert "`warn`" in logging_skill and "`info`" in logging_skill
    assert "redaction" in logging_skill
    assert "destinos" in logging_skill
    assert "princípio de modularização, centralização e reutilização" in logging_skill
    assert "não duplique" in logging_skill
    assert "credenciais inválidas" in backend_skill
    assert "console" in logging_skill
    persistence_skill = Path("src/looper/templates/agents/backend-developer/backend-database-persistence/SKILL.md").read_text().lower()
    for required in ("tipo temporal nativo", "timestamp", "nunca string", "decimal/numeric", "ddl gerado", "planos de execução"):
        assert required in persistence_skill
    assert "# Implement Change Agent" in templates["implement-change"].read_text()
    assert "looper backlog change" in templates["implement-change"].read_text().lower()
    assert "looper backlog complete <task-id>" in templates["implement-change"].read_text()
    assert "backlog-change-empty" in templates["implement-change"].read_text()
    assert "# Setup Agent" in templates["setup"].read_text()
    assert "open design" in templates["system-design"].read_text().lower()
    assert "skill principal" in templates["system-design"].read_text().lower()
    assert "# Playwright Testing" in templates["playwright-testing"].read_text()
    assert "complexidade ciclomática" in templates["static-analysis"].read_text()
    assert "long_function" in templates["static-analysis"].read_text()
    assert "acima de 150" in templates["static-analysis"].read_text()
    assert "Classe Deus" in templates["static-analysis"].read_text()
    assert "Etapa 1" in templates["static-analysis"].read_text()
    assert "hardcoded_secret" in templates["static-analysis"].read_text()
    assert "[REDACTED]" in templates["static-analysis"].read_text()
    assert "looper:allow-credential" in templates["static-analysis"].read_text()
    assert "allow_marked_test_credentials" in templates["static-analysis"].read_text()
    assert ".env" in templates["static-analysis"].read_text()
    assert "*.pyc" in templates["static-analysis"].read_text()
    assert "looper draw create" in templates["draw-feature"].read_text()
    assert "looper log" in templates["draw-feature"].read_text()
    for level in range(1, 4):
        assert "looper log" in templates[f"draw-system-level-{level}"].read_text()

    level_one = templates["draw-system-level-1"].read_text().lower()
    for required in ("nível 1", "parent_draw_ref", "parent_node_id", "root_draw_ref", "jornadas do usuário", "sem fluxos órfãos", "code_refs"):
        assert required in level_one
    level_two = templates["draw-system-level-2"].read_text().lower()
    for required in ("nível 2", "jornadas", "administrador", "permissões", "frontend/interface", "não implementado", "draw_ref", "draw.level2_missing_code_ref", "não deve bloquear"):
        assert required in level_two
    level_three = templates["draw-system-level-3"].read_text().lower()
    for required in ("nível 3", "dois lotes", "ponta a ponta", "tudo o que é possível fazer", "chat", "marketplace", "code_refs", "source_dependencies", "no mínimo quatro nós", "100 e 250 caracteres", "warning", "draw.level3_min_nodes", "draw.description_length", "description", "label", "edge.description", "obrigatoriedade de leitura do símbolo", "leitura prévia", "pode ser criado antes da implementação", "modo de especificação", "símbolo placeholder", "negative spec"):
        assert required in level_three

    for required in ("supabase", "rpc", "back-end", "external_logic", "technologies", "sql_procedure", "sql_function", "localização da regra", "todos os níveis", "frontend/interface", "static_analysis.exceptions", "looper:ignore", "draw.level2_missing_code_ref", "draw.level3_min_nodes", "draw.description_length", "menos de quatro nós", "menos de 100", "mais de 250", "somente `looper test` aplica o bloqueio", "triagem obrigatória dos achados", "falso positivo", "pergunte ao usuário", "teste de regressão"):
        assert required in templates["static-analysis"].read_text().lower()

    setup_content = templates["setup"].read_text()
    assert "núcleo do Looper permanece agnóstico" in setup_content
    assert "algoritmo deve ser próprio da stack detectada" in setup_content
    assert "Não começar pelo formato JSON" in setup_content
    assert "quality_findings" in setup_content
    assert "observed" in setup_content and "resolved" in setup_content and "unresolved" in setup_content
    assert "diretório do próprio projeto analisado" in setup_content
    assert "<project_root>/.looper/adapters/" in setup_content
    assert "não depender de serviço externo" in setup_content
    assert "personalizado para a linguagem e para a codebase" in setup_content
    assert "frontend-analysis" not in setup_content
    assert "static_analysis.exceptions" in setup_content

    backend_content = templates["implement-backend"].read_text()
    assert "Uso da análise estática para refatoração segura" in backend_content
    assert "101–150" in backend_content
    assert "valores antes/depois" in backend_content
    assert "300 linhas" in backend_content
    assert "não crie validação estática" in backend_content.lower()
    backend_developer_content = templates["backend-developer"].read_text().lower()
    assert "300 linhas" in backend_developer_content
    assert "não" in backend_developer_content and "validação estática" in backend_developer_content


def test_resolve_bug_skill_requires_end_to_end_report_contract():
    """Exige investigação observável e relatório temporário após a correção.
    Confirma subagente no Herdr, stack trace, níveis de log e limpeza do relatório.
    """
    content = " ".join(Path("src/looper/templates/agents/resolve-bug/SKILL.md").read_text(encoding="utf-8").lower().split())
    for required in (
        "herdr",
        "stack trace",
        "instrumentação diagnóstica",
        "`error`, `warn`, `info` e",
        "pesquisa, investiga, reproduz, corrige e testa",
        "relatório Markdown temporário",
        "resolve-bug-report.md",
        "possível incompatibilidade",
        "manifestos, lockfiles",
        "fontes oficiais",
        "evidências que a sustentem",
        "rm -f -- \"$report_file\"",
        "nunca leia `herdr agent read`",
        "--type bug",
    ):
        assert required.lower() in content


def test_resolve_bug_skill_forbids_nested_subagents_and_keeps_installed_copy_in_sync():
    """Mantém o subagente de resolve-bug como folha terminal da delegação.
    A fonte e a cópia instalada devem publicar o mesmo contrato anti-recursão.
    """
    source = Path("src/looper/templates/agents/resolve-bug/SKILL.md").read_text(encoding="utf-8")
    installed = Path(".agents/skills/resolve-bug/SKILL.md").read_text(encoding="utf-8")
    assert installed == source
    normalized = " ".join(source.lower().split())
    for required in (
        "um único subagente",
        "folha terminal",
        "ponta a ponta sozinho",
        "não pode criar, invocar, delegar ou solicitar outro subagente",
        "worker do herdr",
        "proibido iniciar nesting ou recursão de subagentes",
        "prompt único",
        "não deve iniciar ou pedir qualquer subdelegação",
    ):
        assert required in normalized


def test_test_and_implement_skills_require_symbols_and_static_analysis_gate():
    """Exige rastreabilidade de símbolos nas skills de teste e implementação.
    Confirma que ambas instruem o agente a executar `looper test` antes de concluir.
    """
    for name in ("implement-backend", "implement-frontend"):
        content = Path(f"src/looper/templates/agents/{name}/SKILL.md").read_text(encoding="utf-8").lower()
        assert "associar" in content and "símbolo" in content
        assert "code_refs" in content
        assert "looper test" in content
        assert "looper draw associate-reference" in content
        assert "draw.level2_missing_code_ref" in content
        assert "draw.empty_node_symbol" in content


def test_test_and_implement_skills_require_explicit_draw_association_each_loop():
    """Impede que as skills tratem arquivo/símbolo como associação automática.
    Exige o comando e a verificação em cada ciclo de entrega.
    """
    for name in ("implement-backend", "implement-frontend"):
        content = Path(f"src/looper/templates/agents/{name}/SKILL.md").read_text(encoding="utf-8").lower()
        assert "a associação não é automática" in content
        assert "em todo loop" in content or "neste loop" in content
        assert "cada nó entregue" in content
        assert "qualified_name" in content
        assert "looper draw symbols" in content
        assert "--draw-id <draw-id>" in content
        assert "--node-id <node-id>" in content
        assert "--qualified-name" in content
        assert "--source-dependency" in content
        assert "antes de `backlog complete`" in content
        assert "só pode ser o último comando do loop" in content

    test_content = Path("src/looper/templates/agents/test-loop/SKILL.md").read_text(encoding="utf-8").lower()
    assert "a associação não é automática" in test_content
    assert "cada nó entregue" in test_content
    assert "qualified_name" in test_content
    assert "looper draw symbols" in test_content
    assert "--qualified-name" in test_content


def test_implement_skill_requires_real_post_implementation_audit():
    """Impede que a verificação intermediária aprove código apenas por status.
    Exige leitura dos arquivos, comparação com o Draw, testes e evidências reais.
    """
    content = Path("src/looper/templates/agents/implement-backend/SKILL.md").read_text(encoding="utf-8").lower()

    for required in (
        "verificação intermediária da implementação",
        "auditoria obrigatória",
        "verification_interval",
        "arquivos e símbolos reais",
        "carregue esses arquivos no contexto",
        "compare a implementação com a especificação",
        "funciona de fato",
        "não pode concluir",
        "implementado",
        "parcial",
        "ausente",
        "bloqueado",
    ):
        assert required in content


def test_implementation_and_test_skills_are_limited_to_draw_backlog_loops():
    """Reserva skills de implementação/testes aos loops de Draw entregues pelo cursor.
    Pedidos comuns mantêm Draws e testes diretamente, sem abrir backlog ou acionar essas skills.
    """
    for name, trigger in (
        ("implement-frontend", "looper backlog frontend"),
        ("implement-backend", "looper backlog backend"),
        ("implement-change", "looper backlog change"),
    ):
        content = Path(f"src/looper/templates/agents/{name}/SKILL.md").read_text(encoding="utf-8").lower()
        assert "exclusivamente" in content
        assert trigger in content
        assert "não leia esta skill para edições comuns" in content or "não implemente uma task normal" in content

    test_skill = " ".join(Path("src/looper/templates/agents/test-loop/SKILL.md").read_text(encoding="utf-8").lower().split())
    assert "somente no loop de implementação/teste orientado por draws" in test_skill
    assert "não a use para pedidos comuns e isolados" in test_skill
    assert "pode ser chamada como interação comum" not in test_skill
    test_metadata = Path("src/looper/templates/agents/test-loop/agents/openai.yaml").read_text(encoding="utf-8").lower()
    assert "loop de implementação/teste baseado em draws" in test_metadata

    prototype = Path("src/looper/templates/agents/prototype/SKILL.md").read_text(encoding="utf-8").lower()
    assert "keep existing draws aligned" in prototype
    assert "draw questions are documentation" in prototype
    assert "$mock-server" in prototype

    mock_server = Path("src/looper/templates/agents/mock-server/SKILL.md").read_text(encoding="utf-8").lower()
    assert "não pergunte ao usuário só porque esses tópicos precisam ser documentados" in mock_server

    for name in ("draw-improve", "draw-interaction", "draw-system-level-1", "draw-system-level-2", "draw-system-level-3"):
        skill = " ".join(Path(f"src/looper/templates/agents/{name}/SKILL.md").read_text(encoding="utf-8").lower().split())
        assert "não a use" in skill or "não a invoque" in skill or "não acione esta skill" in skill or "use esta skill somente" in skill

    installed_instructions = Path("AGENTS.md").read_text(encoding="utf-8").lower()
    assert "$implement-change" in installed_instructions
    assert "roteamento de skills" in installed_instructions
    assert "perguntas nos draws são registros q&a" in installed_instructions
    assert "prototipação evolucionária" in installed_instructions
    assert "$test-loop" in installed_instructions
    assert "$implement-frontend" in installed_instructions
    assert "$implement-backend" in installed_instructions
    assert "somente no loop de implementação/teste orientado por draws" in installed_instructions
    assert "looper backlog complete <task-id>" in installed_instructions
    assert "o cursor não avança" in installed_instructions
    assert "implemente e teste ambos" in installed_instructions
    assert "não limita a entrega ao frontend" in installed_instructions


def test_agent_journey_draw_documents_common_and_prototype_first_routes():
    """Mantém o Draw de agentes coerente com os fluxos de implementação atuais.
    Distingue teste no backlog, manutenção comum de Draws e prototipação evolucionária.
    """
    draw = json.loads(Path(".looper/draws/looper-agent-journeys.json").read_text(encoding="utf-8"))
    nodes = {node["id"]: node for node in draw["nodes"]}
    assert nodes[6]["label"] == "$test-loop"
    assert "somente durante o loop" in nodes[6]["description"]
    assert "$test-application" in nodes[6]["questions"][0]["answer"]
    assert "pgTAP" in nodes[6]["questions"][0]["answer"]
    assert "$implement-change" in nodes[7]["questions"][-1]["answer"]
    assert "$test-loop" in nodes[7]["questions"][-1]["answer"]
    assert "$prototype" in nodes[16]["label"]
    assert "$mock-server" in nodes[16]["questions"][0]["answer"]
    assert "sem perguntar ao usuário apenas por existir uma pergunta no Draw" in nodes[16]["questions"][0]["answer"]
    assert any(edge["from"] == 1 and edge["to"] == 16 for edge in draw["edges"])
    common_edge = next(edge for edge in draw["edges"] if edge["id"] == 20)
    assert common_edge["to"] == 7
    assert any(flow["label"] == "Interação comum em projeto existente" for flow in draw["flows"])
    assert any(flow["label"] == "Prototipação evolucionária" for flow in draw["flows"])
    assert all(100 <= len(nodes[node_id]["description"].strip()) <= 250 for node_id in (6, 7, 16))
    static_analysis = next(node for node in draw["nodes"] if node["id"] == 8)
    assert "pergunte ao usuário se é real ou falso positivo" in static_analysis["questions"][-1]["answer"]


def test_contextual_memory_routes_durable_rules_to_the_right_document():
    """Mantém a memória do projeto seletiva e separa operação de design.
    Confirma que as skills orientam o registro durável sem transformar logs em contexto.
    """
    agents = Path("AGENTS.md").read_text(encoding="utf-8").lower()
    design = Path(".looper/design.html").read_text(encoding="utf-8").lower()

    assert "memória contextual seletiva" in agents
    assert "contratos, arquitetura, operação" not in agents
    assert ".agents/conventions/" in agents
    assert "não registre hipóteses" in agents
    assert "tokens" in design
    assert "4.5:1" in design
    assert "prefers-reduced-motion" in design
    for name in ("test-loop", "implement-backend", "implement-frontend"):
        skill = Path(f"src/looper/templates/agents/{name}/SKILL.md").read_text(encoding="utf-8").lower()
        assert "memória contextual seletiva" in skill
        assert ".looper/design.html" in skill
        assert "não registre" in skill


def test_skills_route_specific_technical_memory_to_conventions():
    """Impede que Skills voltem a despejar contratos e detalhes técnicos no AGENTS.md.
    Verifica o comportamento usando as entradas, fixtures e asserções específicas do cenário.
    """
    skill_paths = sorted(Path("src/looper/templates/agents").glob("*/SKILL.md"))
    contents = "\n".join(path.read_text(encoding="utf-8") for path in skill_paths)

    forbidden = (
        "registre no\n`AGENTS.md` o endpoint/contrato",
        "Registre contratos, arquitetura, operação, limites e escopo no `AGENTS.md`",
        "registe contratos gerais no `AGENTS.md`",
        "APIs e apps externos devem ser registrados no `AGENTS.md`",
        "Registre APIs/apps externos no `AGENTS.md`",
        "documenting a policy in CLAUDE.md or AGENTS.md",
    )
    for phrase in forbidden:
        assert phrase not in contents

    for skill_name in (
        "backend-developer",
        "implement-backend",
        "implement-frontend",
        "test-loop",
        "draw-interaction",
        "setup",
        "documentation-conventions",
    ):
        content = Path(f"src/looper/templates/agents/{skill_name}/SKILL.md").read_text(encoding="utf-8")
        assert ".agents/conventions/" in content, skill_name


def test_subagents_skill_contract():
    """Valida o contrato de subagentes com opções reais por CLI.
    Confirma o contrato de primeira chamada, retomada e espera observável.
    """
    # O contrato cobre tanto a primeira chamada quanto a retomada.
    # A espera deve ser bloqueante e acompanhável no Terminal do usuário.
    content = Path("src/looper/templates/agents/subagents/SKILL.md").read_text(encoding="utf-8")
    for required in ("codex exec", "claude -p", "agy -p", "--model", "--effort", "--resume", "--conversation", "herdr agent", "sem polling", "session_id"):
        assert required in content
    assert "herdr pane" in content
    normalized = " ".join(content.split()).lower()
    for required in (
        "princípio de modularização, centralização e reutilização",
        "não deve duplicar código",
        "artefato final registre os pontos reutilizados",
        "leitura curta de até 20 linhas",
        "não faça novas leituras automáticas",
        "prompt inicial completo",
        "timeout proporcional",
        "à complexidade",
        "não continue a sessão por rotina",
    ):
        assert required in normalized


def test_resolve_bug_skill_requires_reuse_over_duplication():
    """Publica modularização e reutilização na skill de correção de bugs.
    Garante critérios textuais de centralização e não duplicação.
    """
    # O que: garante que a skill de bugs prioriza módulos compartilhados.
    # Como: procura no texto os critérios de centralização e não duplicação.
    content = " ".join(Path("src/looper/templates/agents/resolve-bug/SKILL.md").read_text(encoding="utf-8").lower().split())
    for required in (
        "princípio de modularização, centralização e reutilização",
        "procure uma implementação compartilhada existente",
        "não duplique lógica",
    ):
        assert required in content


def test_subagents_skill_covers_native_herdr_commands():
    """Confirma que a skill subagents instrui os comandos nativos essenciais do Herdr.
    Valida ciclo de vida: split de pane, início do agente, prompt com wait, leitura e encerramento.
    """
    skill = Path("src/looper/templates/agents/subagents/SKILL.md").read_text(encoding="utf-8")
    for command in (
        "herdr status",
        "herdr agent list",
        "herdr pane split",
        "herdr agent start",
        "herdr agent prompt",
        "--wait",
        "herdr agent read",
        "herdr pane close",
    ):
        assert command in skill, f"comando ausente na skill: {command}"


def test_frontend_dynamic_data_contract_is_published_and_injected(tmp_path: Path, monkeypatch):
    """Publica o contrato de dados dinâmicos nas skills e no AGENTS gerado.
    Confirma JSON único, chave explícita e adaptador get_mock_fake nas fontes distribuídas.
    """
    from looper.core import ensure_agent_instructions

    repository_root = Path(__file__).resolve().parents[1]
    monkeypatch.chdir(tmp_path)
    source_skill = (repository_root / "src/looper/templates/agents/implement-frontend/SKILL.md").read_text(encoding="utf-8")
    installed_skill = (repository_root / ".agents/skills/implement-frontend/SKILL.md").read_text(encoding="utf-8")
    for content in (source_skill, installed_skill):
        assert "get_mock_fake" in content
        assert "JSON" in content
        assert "chave" in content.lower()
    assert "não crie um json por tela" in " ".join(source_skill.lower().split())

    ensure_agent_instructions(tmp_path, ("codex",))
    agent_instructions = (tmp_path / "AGENTS.md").read_text(encoding="utf-8")
    assert "Contrato de telas dinâmicas" in agent_instructions
    assert "get_mock_fake" in agent_instructions
    assert "sem salvar o símbolo da função de mock" in agent_instructions
    assert "para playwright, execute a suíte completa uma vez" in agent_instructions.lower()
    assert "repita somente os casos falhos" in agent_instructions.lower()
    assert "validadores rápidos podem ser executados novamente" in agent_instructions.lower()
    assert ".agents/conventions/dynamic-screen-data.md" not in agent_instructions
    assert "Contrato de telas dinâmicas" in agent_instructions


def test_frontend_modularity_policy_is_published_in_skills_and_init(tmp_path: Path):
    """Mantém a política de modularidade nas skills de frontend.
    Confirma que o init também a publica no AGENTS.md gerado.
    """
    source_root = Path("src/looper/templates/agents")
    for name in ("implement-frontend", "system-design"):
        content = (source_root / name / "SKILL.md").read_text(encoding="utf-8").lower()
        assert "modularidade" in content
        assert "css externo" in content
        assert "tailwind" in content
        assert "javascript e html" in content
        assert "divisão artificial" in content

    init_project(tmp_path)
    agents = (tmp_path / "AGENTS.md").read_text(encoding="utf-8").lower()
    assert "modularidade de frontend" in agents
    assert "não concentre toda a página em uma folha grande" in agents
    assert "adapte a estrutura sem forçar uma divisão artificial" in agents


def test_node_delivery_contract_covers_tests_and_full_implementation():
    """Mantém explícito que `node` entrega a tela e todos os comportamentos internos.
    Confirma a regra nas skills de testes e de implementação do backlog.
    """
    implement = Path("src/looper/templates/agents/implement-backend/SKILL.md").read_text(encoding="utf-8").lower()
    create_tests = Path("src/looper/templates/agents/test-loop/SKILL.md").read_text(encoding="utf-8").lower()
    normalized_implement = " ".join(implement.split())
    normalized_create_tests = " ".join(create_tests.split())

    for content in (implement, create_tests):
        assert "todos os subfluxos internos" in " ".join(content.split())
        assert "tela" in content
        assert "endpoints/handlers" in content
        assert "persistência" in content
        assert "integrações" in content
    assert "não reduz a cobertura à interface" in normalized_create_tests


def test_loop_skills_honor_disabled_test_phase():
    """Orienta os agentes a pular create-tests quando o init desabilitar testes.
    Mantém o cursor direcionado ao loop de implementação.
    """
    implement = Path("src/looper/templates/agents/implement-backend/SKILL.md").read_text(encoding="utf-8").lower()
    create_tests = Path("src/looper/templates/agents/test-loop/SKILL.md").read_text(encoding="utf-8").lower()
    for content in (implement, create_tests):
        assert "test_loop_enabled: false" in content
        assert "loop de implementação" in content or "loop somente de implementação" in content
    assert "$test-loop" in implement


def test_draw_system_level_three_medium_level_and_code_tasks():
    """Valida a descrição em médio nível e as tasks de código na skill de L3.
    Garante na skill publicada que os nós usem médio nível e detalhamento técnico em code_tasks.
    """
    content = Path("src/looper/templates/agents/draw-system-level-3/SKILL.md").read_text(encoding="utf-8").lower()

    for required in (
        "descrição em médio nível",
        "code_tasks",
        "tasks de código",
        "endpoints",
        "looper draw context --code",
        "declaração obrigatória de endpoints",
    ):
        assert required in content


def test_draw_system_level_three_surgical_execution_plan():
    """Estrutura o nível 3 como plano cirúrgico sem bootstrap ou status e com Q&A.
    Valida na skill publicada o caminho crítico de código, desacoplamento e Q&A técnico.
    """
    content = Path("src/looper/templates/agents/draw-system-level-3/SKILL.md").read_text(encoding="utf-8").lower()

    for required in (
        "plano de execução cirúrgico",
        "tasks de implementação",
        "spec kit",
        "caminho crítico de código",
        "escopo estrito de implementação",
        "fases de bootstrap de projeto desacopladas",
        "cenários de testes automatizados desacoplados",
        "proibição de metadados de status",
        "tarefa ainda não implementada",
        "concluída",
        "seção de q&a técnico pré-preenchida",
        "pares de perguntas e respostas operacionais",
        "casos de borda",
    ):
        assert required in content


def test_draw_system_level_three_endpoint_specification_and_context_injection():
    """Exige injeção de contexto global, endpoints obrigatórios e fim de ações genéricas.
    Valida na skill publicada a proibição de ações genéricas, declaração de rotas e consumo de contexto.
    """
    content = Path("src/looper/templates/agents/draw-system-level-3/SKILL.md").read_text(encoding="utf-8").lower()

    for required in (
        "injeção de contexto e especificação de endpoints",
        "fim das instruções genéricas",
        "envia mensagem via whatsapp cloud api",
        "declaração obrigatória de endpoints",
        "método http",
        "formato esperado de payload",
        "consumo do contexto global",
        "looper draw context",
    ):
        assert required in content


def test_documentation_conventions_skill_contract():
    """Valida o contrato formal da skill documentation-conventions e suas regras.
    Verifica no template o gatilho pré-L3, consulta oficial, convenções e pausa arquitetural.
    """
    path = Path("src/looper/templates/agents/documentation-conventions/SKILL.md")
    assert path.exists()
    content = path.read_text(encoding="utf-8").lower()

    for required in (
        "documentation-conventions",
        "gatilho de execução",
        "imediatamente antes da montagem das tasks do draw nível 3",
        "leitura e varredura técnica",
        "consulta obrigatória à documentação oficial",
        "compilação de convenções de projeto",
        ".agents/conventions/",
        "cabeçalho obrigatório",
        "parada para decisão arquitetural",
        "múltiplos caminhos",
        "pausar a execução imediatamente",
        "solicite uma definição humana explícita",
    ):
        assert required in content


def test_system_design_skill_uses_open_design_structure_and_local_library():
    """Valida o uso da estrutura do Open Design e extração da biblioteca local.
    Verifica no template publicado as 9 seções, biblioteca local e landing page demonstrativa.
    """
    path = Path("src/looper/templates/agents/system-design/SKILL.md")
    assert path.exists()
    content = path.read_text(encoding="utf-8").lower()

    for required in (
        "system-design",
        "open design",
        "biblioteca local do open design",
        "visual theme & atmosphere",
        "color",
        "typography",
        "spacing & rhythm",
        "layout & composition",
        "components & ui kits",
        "motion & interaction",
        "voice & brand",
        "anti-patterns",
        ".looper/design.html",
        "landing page demonstrativa",
        "craft",
        "design-systems",
        "design-templates",
        "anti-ai-slop",
    ):
        assert required in content


def test_system_design_skill_open_design_artifacts_installed_on_init(tmp_path: Path):
    """Garante que a inicialização cria a pasta e os artefatos de open-design na skill de system-design.
    Executa init_project em diretório temporário e confere a presença das pastas essenciais de craft e design-systems.
    """
    init_project(tmp_path)
    open_design_dir = tmp_path / ".agents" / "skills" / "system-design" / "open-design"
    assert open_design_dir.is_dir()
    assert (open_design_dir / "craft").is_dir()
    assert (open_design_dir / "craft" / "anti-ai-slop.md").is_file()
    assert (open_design_dir / "design-systems").is_dir()
    assert (open_design_dir / "design-templates").is_dir()


def test_draw_system_levels_keep_then_compatible_with_one_branch_family():
    """Mantém então como consequência certa sem permitir misturar se e ou.
    Lê cada template publicado e exige a convenção em todos os três níveis.
    """
    for level in range(1, 4):
        content = Path(f"src/looper/templates/agents/draw-system-level-{level}/SKILL.md").read_text(encoding="utf-8").lower()
        for required in (
            "convenção lógica de conexões",
            "consequência certa",
            "pode coexistir",
            "nunca misture `se` com `ou`",
            "pelo menos outro `se` correspondente",
            "nunca misture `ou` com `se`",
            "continuação inevitável",
        ):
            assert required in content, f"nível {level} não define {required}"


def test_implement_skill_triages_draw_diffs_before_declaring_no_change():
    """Exige que implement considere diffs de desenhos como contrato.
    Também impede concluir implementação sem uma alteração coerente pendente.
    """
    content = Path("src/looper/templates/agents/implement-backend/SKILL.md").read_text(encoding="utf-8").lower()

    for required in (
        "git diff -- .looper/draws",
        "git diff --cached -- .looper/draws",
        "arquivos não rastreados",
        "ler o json atual completo",
        "o diff de desenho é entrada de implementação",
        "pedido explícito de implementar",
        "fazer uma mudança coerente",
    ):
        assert required in content


def test_draw_improve_skill_is_incremental_and_hands_off_through_feature():
    """Limita cada melhoria do desenho e impede salto direto para produção.
    Confirma revisão humana, término sem alteração e sequência feature antes de implement.
    """
    content = Path("src/looper/templates/agents/draw-improve/SKILL.md").read_text(encoding="utf-8").lower()

    for required in (
        ".looper/draws/<draw-id>.json",
        ".looper/improvements/",
        "exatamente dez perguntas",
        "looper draw improve --pending",
        "status `applied`",
        "no máximo 3 novos nós",
        "já está bom",
        "um ciclo",
        "revisão",
        "$test-loop",
        "$implement-backend",
        "looper draw diff",
        "somente alterações em `.looper/draws/*.json`",
        "gate de lacunas abertas pelas respostas",
        "nova sessão de acompanhamento",
        "quantidade necessária",
        "não marcar a sessão atual como `applied`",
    ):
        assert required in content
    assert "não pular" in content
    assert "100" not in content


def test_draw_improve_skill_requires_global_consistency_groups_and_questions():
    """Exige revisão integral, agrupamento e perguntas arquiteturais.
    Impede que a skill apenas acrescente nós sem corrigir o desenho existente.
    """
    content = Path("src/looper/templates/agents/draw-improve/SKILL.md").read_text(encoding="utf-8").lower()

    for required in (
        "revisão global",
        "todos os nós, relações, grupos, fluxos",
        "corrigir descrições vagas",
        "organizar os nós em grupos",
        "groups",
        "exatamente dez perguntas",
        "opções neutras",
        "não alterar `.looper/draws/<draw-id>.json`",
    ):
        assert required in content


def test_draw_answer_owns_question_discovery_and_codebase_traceability():
    """Isola respostas endereçadas e exige evidência de símbolos reais.
    Confirma que a skill usa o localizador oficial e separa resposta de associação.
    """
    content = Path("src/looper/templates/agents/draw-interaction/SKILL.md").read_text(encoding="utf-8").lower()
    for required in (
        "looper draw questions",
        "somente sobre os itens json retornados",
        "draw_file",
        "question_id",
        "@looper",
        "codebase",
        "símbolos",
        "code_refs",
        "não deve continuar aberta",
        "mantém a pergunta aberta",
        "qualified_name",
    ):
        assert required in content
    improve = Path("src/looper/templates/agents/draw-improve/SKILL.md").read_text(encoding="utf-8").lower()
    assert "draw-interaction" in improve
    assert "não responde" in improve


def test_draw_feature_matches_always_interactive_viewer():
    """Mantém a skill base alinhada ao Draw sem modo separado de edição.
    Rejeita instruções antigas sobre ativar edição ou usar inspetor.
    """
    content = Path("src/looper/templates/agents/draw-feature/SKILL.md").read_text(encoding="utf-8").lower()

    assert "ative `editar desenho`" not in content
    assert "inspetor" not in content
    assert "salvar alterações" in content


def test_draw_skills_document_questions_and_answer_history():
    """Documenta os tipos de pergunta e a persistência das respostas.
    Garante que as skills compartilhadas exponham o contrato da interação.
    """
    for name in ("draw-feature", "draw-improve", "draw-interaction"):
        content = Path(f"src/looper/templates/agents/{name}/SKILL.md").read_text(encoding="utf-8").lower()
        required_items = ("questions", "choice", "boolean", "open", "answer", "histórico")
        if name == "draw-improve":
            required_items += ("sem resposta", ".looper/improvements/")
        if name == "draw-interaction":
            required_items += ("@looper", "`false` e `0`")
        for required in required_items:
            assert required in content, f"{name} não define {required}"


def test_draw_skills_preserve_system_hierarchy_and_terminal_unimplemented_paths():
    """Alinha os agentes de desenho à árvore de arquitetura, jornada e implementação.
    Confirma que pai, filho e folhas ainda não implementadas são tratados sem órfãos.
    """
    for name in ("draw-feature", "draw-improve", "draw-system-level-1", "draw-system-level-2", "draw-system-level-3"):
        content = Path(f"src/looper/templates/agents/{name}/SKILL.md").read_text(encoding="utf-8").lower()
        for required in ("parent_draw_ref", "draw_ref", "órfãos"):
            assert required in content, f"{name} não define {required}"


def test_feature_and_implement_skills_honor_draw_system_boundaries():
    """Impede que testes ou produção ignorem a árvore de desenhos do sistema.
    Confirma leitura de pais, filhos, referências e folhas não implementadas.
    """
    for name in ("test-loop", "implement-backend", "implement-frontend", "setup", "static-analysis"):
        content = Path(f"src/looper/templates/agents/{name}/SKILL.md").read_text(encoding="utf-8").lower()
        for required in ("draw-system", "parent_draw_ref", "parent_node_id", "root_draw_ref", "fluxo órfão"):
            assert required in content, f"{name} não define {required}"


def test_traceability_skills_cover_rpc_and_sql_implementations():
    """Cobre implementações RPC e SQL na checagem de símbolos.
    Mantém modelos como dependências opcionais, nunca como implementação principal.
    """
    for name in ("setup", "static-analysis"):
        content = Path(f"src/looper/templates/agents/{name}/SKILL.md").read_text(encoding="utf-8").lower()
        for required in ("rpc", "procedure", "sql", "arquivo", "model"):
            assert required in content, f"{name} não define {required}"


def test_setup_reports_missing_system_draw_without_creating_it():
    """Mantém setup separado da documentação arquitetural.
    Confirma que a verificação procura uma raiz, recomenda Draw System e não cria/edita o desenho.
    """
    content = Path("src/looper/templates/agents/setup/SKILL.md").read_text(encoding="utf-8").lower()
    for required in (".looper/draws/", "kind: \"system\"", "hierarchy.level: 1", "$draw-system-level-1", "não houver uma raiz de sistema", "não cria", "não deve editar o draw"):
        assert required in content


def test_agent_skills_are_self_contained_and_do_not_reference_internal_plan():
    """Exige frontmatter canônico e remove dependência do backlog interno das skills.
    Percorre todos os templates e valida metadados mínimos e autonomia das instruções.
    """
    templates = agent_templates()

    for template in templates:
        content = template.read_text(encoding="utf-8")
        assert content.startswith("---\nname:")
        assert "\ndescription:" in content.split("---", 2)[1]
        assert "general-plan" not in content.lower()


def test_delivery_agents_define_complete_production_test_contract():
    """Exige que setup, create-tests e implement cubram testes funcionais e não funcionais.
    Valida contratos para IA real, banco, desempenho, segurança, isolamento e pentest.
    """
    templates = {template.parent.name: template.read_text(encoding="utf-8").lower() for template in agent_templates()}

    for name in ("setup", "test-loop", "implement-backend"):
        content = templates[name]
        for required in ("teste live", "pgtap", "performance", "segurança", "isolamento", "pentest", "not_executed"):
            assert required in content, f"{name} não define {required}"
        for required in ("frontend", "markdown", "proporcional"):
            assert required in content, f"{name} não define a política proporcional para {required}"


def test_readme_documents_remote_install_and_interactive_integrations():
    """Mantém a documentação de instalação alinhada com a CLI pública.
    Verifica o comando remoto, a seleção múltipla e os três diretórios de integração.
    """
    readme = Path("README.md").read_text(encoding="utf-8")

    assert "uv tool install --force --refresh looper --from git+https://github.com/MasterA10/stdd.git@main" in readme
    assert "--all-integrations" in readme
    assert ".agents/skills/" in readme
    assert ".claude/skills/" in readme
    assert ".gemini/skills/" in readme
    assert "AGENTS.md" in readme
    assert "CLAUDE.md" in readme
    assert "GEMINI.md" in readme


def test_readme_documents_codex_skill_invocation():
    """Documenta como chamar as skills instaladas diretamente no terminal do Codex.
    Confirma que o README relaciona cada comando de skill ao objetivo do fluxo do Looper.
    """
    readme = Path("README.md").read_text(encoding="utf-8")

    for command in ("$setup", "$test-application", "$test-loop", "$draw-feature", "$draw-improve", "$draw-interaction", "$draw-system-level-1", "$draw-system-level-2", "$draw-system-level-3", "$static-analysis", "$implement-frontend", "$implement-backend", "$prototype"):
        assert command in readme
    assert ".agents/skills/<skill>/SKILL.md" in readme


def test_feature_skill_uses_tests_and_draw_json_without_markdown_copies():
    """Mantém testes e desenhos como fontes diretas da especificação da feature.
    Impede que a skill volte a criar request.md ou scenarios.md como cópias intermediárias.
    """
    content = (Path("src/looper/templates/agents/test-loop/SKILL.md")).read_text(encoding="utf-8")

    assert ".looper/draws/<draw-id>.json" in content
    assert "request.md" not in content
    assert "scenarios.md" not in content


def test_setup_skill_defines_global_alias_and_database_lifecycle():
    """Exige um alias global que inclua runners com preparação e limpeza de banco.
    Valida que falhas não interrompem as suítes seguintes e aparecem no resultado consolidado.
    """
    content = Path("src/looper/templates/agents/setup/SKILL.md").read_text(encoding="utf-8").lower()

    for required in ("alias global", "todas as suítes", "migrations", "cleanup", "não interrompe"):
        assert required in content


def test_mock_server_skill_requires_strict_outbound_and_webhook_contracts():
    """Exige que a skill modele autenticação, ativação e recebimento em sequência.
    Lê o template e verifica os requisitos críticos do contrato.
    """
    content = Path("src/looper/templates/agents/mock-server/SKILL.md").read_text(encoding="utf-8").lower()

    for required in (
        "matriz do contrato",
        "credenciais, formatos e permissões",
        "ativação do recebimento",
        "transição explícita de estado",
        "bloqueado até a ativação",
        "assinatura",
        "não faça forwarding",
        "evento duplicado",
        "estado de ativação",
        "pesquisa oficial e convenção obrigatória",
        ".agents/conventions/<provedor>.md",
        "pré-requisito -> operação dependente",
        "não crie automaticamente o recurso pai",
    ):
        assert required in content, f"mock-server não define {required}"


def test_init_injects_strict_mock_server_contract_instruction(tmp_path: Path):
    """Propaga a regra crítica para o construtor do AGENTS.md gerado pelo init.
    Inicializa um projeto temporário e verifica a instrução persistida.
    """
    init_project(tmp_path)
    agents = (tmp_path / "AGENTS.md").read_text(encoding="utf-8").lower()

    assert "$mock-server" in agents
    assert "recebimento por webhook" in agents
    assert "webhook ser ativado" in agents
    assert "crie ou atualize uma convenção" in agents
    assert "dependências entre recursos" in agents


def test_agent_skills_require_approval_for_expensive_or_mutating_setup():
    """Impede instalação, download e provisionamento sem autorização do usuário.
    Confirma que setup e implement preservam controle explícito em perfis flexíveis como MVP.
    """
    for name in ("setup", "implement-backend"):
        content = Path(f"src/looper/templates/agents/{name}/SKILL.md").read_text(encoding="utf-8").lower()
        for required in ("mvp", "aprovação explícita", "instalar", "baixar", "container", "criar banco"):
            assert required in content, f"{name} não define {required}"


def test_init_removes_retired_skills_automatically(tmp_path: Path):
    """Remove todas as skills legadas do histórico sem apagar skills atuais.
    Verifica o comportamento usando as entradas, fixtures e asserções específicas do cenário.
    """
    legacy_names = {
        "create-tests",
        "create-tests-backlog",
        "draw-answer",
        "draw-system",
        "e2e-tester",
        "feature",
        "framework-check",
        "framework-fix",
        "framework-implement",
        "framework-init",
        "framework-security-scan",
        "framework-test-create",
        "framework-tradeoff",
        "implement",
        "implement-backlog",
        "missing",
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
    for name in legacy_names:
        legacy_skill_dir = tmp_path / ".agents/skills" / name
        legacy_skill_dir.mkdir(parents=True)
        (legacy_skill_dir / "SKILL.md").write_text("conteudo obsoleto\n", encoding="utf-8")
    custom_skill = tmp_path / ".agents/skills/projeto-local/SKILL.md"
    custom_skill.parent.mkdir(parents=True)
    custom_skill.write_text("skill específica do projeto\n", encoding="utf-8")

    init_project(tmp_path)

    assert all(not (tmp_path / ".agents/skills" / name).exists() for name in legacy_names)
    assert custom_skill.read_text(encoding="utf-8") == "skill específica do projeto\n"
    assert (tmp_path / ".agents/skills/implement-frontend/SKILL.md").exists()
    assert (tmp_path / ".agents/skills/implement-backend/SKILL.md").exists()


def test_init_does_not_create_feature_or_implementation_commands():
    """Garante que a CLI pública do Looper expõe unicamente init e test.
    Invoca looper --help e assegura que create-tests e implement não constam na lista de comandos.
    """
    result = runner.invoke(app, ["--help"])
    assert result.exit_code == 0
    assert "init" in result.stdout
    assert "test" in result.stdout
    assert "create-tests" not in result.stdout
    assert "implement" not in result.stdout


def test_runs_viewer_is_read_only_and_uses_incremental_json_documents():
    """Mantém o viewer de runs restrito à leitura dos índices e relatórios JSON.
    Confirma que o template não contém comandos de gravação ou endpoints de alteração.
    """
    template = Path("src/looper/templates/runs/runs.html").read_text(encoding="utf-8")

    assert "fetch('runs/index.json')" in template
    assert "fetch(`runs/${day.summary}`)" in template
    assert "Contagem por execução" in template
    assert "Somente leitura" in template
    assert "method: 'PUT'" not in template
    assert "method: 'POST'" not in template
    assert "method: 'DELETE'" not in template
    assert "writeText" not in template


def test_playwright_testing_strict_validator_rules(tmp_path: Path):
    """Garante que a suíte Playwright opera como validador rigoroso.
    Verifica as regras de proibição de bypass, sementes de acesso e cobertura orgânica nas skills e no bloco compartilhado.
    """
    init_project(tmp_path)
    playwright_skill = (tmp_path / ".agents/skills/playwright-testing/SKILL.md").read_text(encoding="utf-8")
    assert "Validador Rigoroso" in playwright_skill
    assert "Proibição de Bypass de Dados" in playwright_skill
    assert "Exceção Única para Seeds de Acesso" in playwright_skill
    assert "Regra de Cobertura Orgânica" in playwright_skill
    assert "cliques, digitação e navegação real" in playwright_skill
    assert "Não rode o teste novo" in playwright_skill
    assert "isoladamente antes da suíte" in playwright_skill
    assert "identifique quais outros testes podem ter sido afetados" in playwright_skill

    test_app_skill = (tmp_path / ".agents/skills/test-loop/SKILL.md").read_text(encoding="utf-8")
    assert "Validador Rigoroso" in test_app_skill
    assert "Proibição de Bypass de Dados" in test_app_skill
    assert "Exceção Única para Seeds de Acesso" in test_app_skill
    assert "Regra de Cobertura Orgânica" in test_app_skill
    assert "Não rode o teste novo" in test_app_skill
    assert "isoladamente antes da suíte" in test_app_skill
    assert "identifique quais outros testes podem ter sido afetados" in test_app_skill

    agents_md = (tmp_path / "AGENTS.md").read_text(encoding="utf-8")
    assert "validador rigoroso" in agents_md.lower()
    assert "proibição de bypass de dados" in agents_md.lower()
    assert "exceção única para seeds de acesso" in agents_md.lower()
    assert "regra de cobertura orgânica" in agents_md.lower()


def test_playwright_mcp_skill_prefers_native_user_browser_and_is_not_for_tests():
    """Define a ordem de controle do navegador autenticado para tarefas do usuário.
    Mantém Playwright MCP como alternativa e separado de testes de regressão.
    """
    content = Path("src/looper/templates/agents/playwright-mcp/SKILL.md").read_text(encoding="utf-8").lower()
    for required in ("ferramentas oficiais", "codex", "claude code", "gemini cli", "abas existentes", "playwright mcp", "$playwright-testing", "não instale extensões"):
        assert required in content
    assert "opção válida, distinta de um script de teste" in content
    assert "pergunte se o usuário autoriza criar e refinar" in content
    assert "não autoriza por si só a executar mutações externas" in content


def test_draw_feature_disallows_implicit_invocation(tmp_path: Path):
    """Desativa a invocação automática da skill draw-feature.
    Verifica a policy allow_implicit_invocation desativada nos metadados instalados e no template.
    """
    init_project(tmp_path)
    metadata = (tmp_path / ".agents/skills/draw-feature/agents/openai.yaml").read_text(encoding="utf-8")
    assert "allow_implicit_invocation: false" in metadata

    template_metadata = Path("src/looper/templates/agents/draw-feature/agents/openai.yaml").read_text(encoding="utf-8")
    assert "allow_implicit_invocation: false" in template_metadata

    skill = (tmp_path / ".agents/skills/draw-feature/SKILL.md").read_text(encoding="utf-8")
    assert "Não invoque esta skill automaticamente" in skill


def test_resolve_bug_disallows_implicit_invocation(tmp_path: Path):
    """Desativa a invocação automática da skill resolve-bug.
    Confirma a policy nos metadados instalados e no template.
    """
    init_project(tmp_path)
    metadata = (tmp_path / ".agents/skills/resolve-bug/agents/openai.yaml").read_text(encoding="utf-8")
    template_metadata = Path("src/looper/templates/agents/resolve-bug/agents/openai.yaml").read_text(encoding="utf-8")
    assert "allow_implicit_invocation: false" in metadata
    assert "allow_implicit_invocation: false" in template_metadata
