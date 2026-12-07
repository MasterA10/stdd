---
name: subagents
description: Orquestra subagentes locais no Herdr, com escolha de agente e modelo, modo nativo de agentes, retomada de sessões e espera sem polling.
---

# Subagents

Use esta skill quando o agente principal precisar dividir uma tarefa em investigações ou execuções independentes. O agente principal define o contexto, dispara os subagentes, aguarda a barreira e só então avalia os resultados.

Quando o usuário pedir para spawnar um subagente, isso significa delegar a tarefa a
outro agente em uma pane própria do Herdr. Não envie o prompt para o agente
principal, para a própria conversa ou para uma sessão sem agente dedicado. A
ordem é obrigatória: crie uma pane separada, inicie nela um agente nativo com
nome próprio e, somente quando ele estiver pronto, envie o prompt completo para
esse agente com `herdr agent prompt`. Se não for possível criar a pane ou iniciar
o agente, informe o bloqueio em vez de simular uma delegação falando consigo
mesmo.

## Princípio de modularização, centralização e reutilização

Quando a tarefa do subagente tocar backend, se uma regra, validação, transformação, consulta,
integração, instrumentação ou fluxo puder ser reaproveitado, instrua o subagente a extraí-lo
para um módulo, serviço ou adaptador com interface clara, centralizar sua implementação e
reutilizá-lo em todos os consumidores. Antes de criar lógica nova, ele deve procurar uma
implementação compartilhada existente; não deve duplicar código em controllers, jobs,
endpoints, modelos ou integrações. Inclua esse princípio no prompt inicial e peça que o
artefato final registre os pontos reutilizados ou a justificativa objetiva quando não houver
reuso aplicável.

## Modos de Execução: TUI no Herdr vs Headless

O modo padrão é TUI interativa no Herdr, usando os próprios agentes nativos,
hooks e ciclo de vida do Herdr dentro de uma pane visível. O agente principal
acompanha primeiro os estados de ciclo de vida. Somente sob demanda, após
esperar um período proporcional à complexidade da tarefa, pode fazer uma única
leitura curta de até 20 linhas para confirmar progresso. Se essa leitura
mostrar que o subagente está trabalhando e avançando, não faça novas leituras
automáticas: deixe-o trabalhar até `idle`, `done` ou `blocked`.

Só repita a leitura diante de bloqueio, suspeita concreta de travamento,
mudança relevante de estado ou pedido do usuário. Não use polling, timeouts
curtos, `pane read`, `terminal session observe` ou scrollback para transportar
o contexto do subagente ao agente principal.

Ao iniciar, instrua o subagente a trabalhar autonomamente a partir de um único
prompt inicial completo, com escopo, critérios, testes e caminho do artefato
final. Depois da execução, leia somente esse artefato. Não peça comandos de
continuação ou finalização de rotina, não peça resumos no chat e não incorpore
pesquisas, leituras de arquivos ou scripts internos do subagente ao contexto do
agente principal.

1. **Modo Interativo (Janela interativa / TUI completa, padrão)**:
   - O subagente roda com a interface visual que o humano usaria (atalhos, status bar, menu, sessão interativa).
   - Ideal para acompanhar o processo na pane, mantendo o contexto produzido dentro da sessão do próprio agente.
   - Fluxo: `herdr pane split` -> `herdr agent start <nome> --kind <kind> --pane <id> -- <flags-yolo>` -> `herdr agent prompt <nome> "<prompt inicial completo com caminho do relatório final>" --wait`.

2. **Modo Direto / Resposta Limpa (Headless, exceção explícita)**:
   - Só use quando o usuário ou o contrato da tarefa pedir headless diretamente.
   - Nesse caso, execute o comando headless na pane e use `--output-last-message FILE` ou arquivo equivalente; ainda assim, leia somente o artefato final.
   - Para prompts longos, prefira stdin e `herdr pane send-text`; a leitura curta de progresso continua sujeita aos limites definidos acima.

## Comandos oficiais

> **Regra Obrigatória (Modo YOLO)**: Sempre execute os subagentes no modo totalmente autônomo e sem bloqueio de permissão ("modo yolo"):
> - No **Codex**, use `--yolo` quando essa flag existir no contrato local; em `codex exec`, use `--dangerously-bypass-approvals-and-sandbox` quando for a flag equivalente suportada pela versão instalada.
> - No **Agy**, nunca esqueça da flag `--dangerously-skip-permissions`.
> - No **Claude**, use `--dangerously-skip-permissions`.

Escolha o agente e o modelo antes de iniciar. Quando o usuário não informar outro modelo, use `gpt-6-luna` com esforço `high` para Codex. Ative busca web com `--search` para disponibilizar pesquisa ao agente. Para Gemini, use o CLI `agy` com `--model gemini-3.8-flash --effort low`. Para os demais agentes, mantenha o modelo explicitamente configurado ou remova a opção conforme o contrato local; não troque silenciosamente de provedor.

Codex, em modo não interativo:

```bash
codex exec --dangerously-bypass-approvals-and-sandbox --search --model {model} --config 'model_reasoning_effort="high"' -C {workdir} --output-last-message {file} "{prompt}"
codex exec resume {session_id} --dangerously-bypass-approvals-and-sandbox --search --model {model} --config 'model_reasoning_effort="high"' -C {workdir} --output-last-message {file} "{prompt}"
```

Para o padrão `gpt-6-luna` com esforço `high`, o comando explícito equivalente é:

```bash
codex exec --dangerously-bypass-approvals-and-sandbox --search --model gpt-6-luna --config 'model_reasoning_effort="high"' -C {workdir} --output-last-message {file} "{prompt}"
```

Use a flag autônoma equivalente suportada pela versão local para autoaprovação de comandos/escrita, `--output-last-message FILE` para a resposta final e `--json` somente quando outro programa precisar processar eventos JSONL. Para executar em uma pane sem abrir a TUI, use `herdr pane run <pane-id> codex exec ...`; para prompts longos, use `codex exec -` e forneça o texto por stdin. Confirme as opções com `codex exec --help` antes de executar, pois o contrato pode variar entre versões.

Claude Code, em modo print:

```bash
claude -p --model {model} --dangerously-skip-permissions --output-format json "{prompt}"
claude -p --resume {session_id} --model {model} --dangerously-skip-permissions --output-format json "{prompt}"
```

Use `--max-turns N`, `--permission-mode plan|acceptEdits|bypassPermissions` ou `--dangerously-skip-permissions` para não travar em solicitações de permissão. Claude não possui uma flag universal chamada `reasoning`; não invente `--effort` para ele. Ajustes de esforço dependem do modelo/versão e devem ser confirmados em `claude --help`.

Agy/Antigravity, em modo headless:

```bash
agy -p "{prompt}" --model {model} --effort {reasoning} --dangerously-skip-permissions
agy -p "{prompt}" --conversation {session_id} --model {model} --effort {reasoning} --dangerously-skip-permissions
```

`--effort` aceita `low`, `medium` ou `high`; `--agent NAME` seleciona um agente listado por `agy agents`; `--dangerously-skip-permissions` libera todas as ferramentas automaticamente. O primeiro resultado JSON contém `conversation_id`, que deve ser preservado como `{session_id}` para a continuação.

Para acompanhar a execução no Terminal, prefira o formato textual padrão e não use `--output-format json`. JSON deve ser usado somente quando outro programa precisar processar eventos e metadados; ele deixa o pane visualmente mais carregado.

Os nomes e flags acima são contratos de CLI, não texto livre. Antes de executar, confirme a versão instalada com `command -v`, `--version` e `--help`; se o contrato local divergir, pare e registre a divergência.

Fontes oficiais verificadas para o padrão do Codex: [modelo GPT-6 Luna e esforços de raciocínio](https://developers.openai.com/api/docs/models/gpt-6-luna) e [referência de configuração do Codex](https://developers.openai.com/codex/config-reference/). A CLI local também deve confirmar `--model`, `--config` e `--search` em `codex --help`/`codex exec --help` antes da execução.

## Orquestração nativa com Herdr

O Herdr é o gerenciador de workspace e terminal padrão para subagentes. Não são necessários scripts intermediários nem barreiras manuais: o Herdr oferece controle de painéis, detecção de ciclo de vida de agentes e sincronização bloqueante nativa.

### 1. Inspecionar o ambiente
Antes de disparar subagentes, confirme o status do Herdr e os agentes em execução:
```bash
herdr status
herdr agent list
```

### 2. Criar painel dedicado (sem roubar foco)
Crie um painel preservando o diretório de trabalho e mantendo o foco do usuário inalterado:
```bash
herdr pane split --current --direction right --cwd "$PWD" --no-focus
```
> O comando retorna um JSON contendo `.result.pane.pane_id` (por exemplo, `"w1:p2"`).
Esta pane deve ser distinta da pane do agente principal e será o destino do
subagente. Não submeta ainda o prompt e não o direcione à conversa do agente
principal.

### 3. Iniciar o agente nativo no pane (padrão)

Inicie o agente suportado (`agy`, `codex`, `claude` ou `gemini`) no painel
criado com um nome único e use a TUI nativa. **Sempre passe as flags do modo
YOLO após `--`**. Prepare um único prompt inicial autocontido, incluindo o
objetivo, os critérios de aceite, os testes e o caminho do artefato final:
- Para **Agy**: inclua `--dangerously-skip-permissions`
- Para **Codex**: inclua a flag autônoma suportada pela versão instalada, normalmente `--yolo` ou `--dangerously-bypass-approvals-and-sandbox`.

```bash
# Exemplo Agy com TUI, modo YOLO e modelo:
herdr agent start worker1 --kind agy --pane <pane-id> -- --dangerously-skip-permissions --model gemini-3.8-flash --effort low

# Exemplo Codex com TUI, busca web, GPT-6 Luna em esforço alto e modo YOLO:
herdr agent start worker1 --kind codex --pane <pane-id> -- --dangerously-bypass-approvals-and-sandbox --search --model gpt-6-luna --config 'model_reasoning_effort="high"'
```
O comando aguarda o subagente estar interativo e pronto para receber entrada (`interactive_ready`).
Confirme que o nome do agente iniciado está associado ao `pane-id` criado no
passo anterior; só então envie a tarefa a esse nome. Nunca use `herdr agent
prompt` para encaminhar a tarefa ao próprio agente principal.

### 4. Headless (exceção explícita)

Só use o modo headless quando o usuário ou o contrato da tarefa pedir essa
forma diretamente. Nesse caso, execute `codex exec`, `agy -p` ou equivalente na
pane e grave a resposta final em arquivo; não leia o scrollback.

### 5. Submeter o prompt inicial e aguardar (sem polling)
Envie o prompt completo uma única vez com `--wait`. Use um timeout proporcional
à complexidade; para tarefas longas, prefira um timeout amplo ou omita-o para
que o Herdr aguarde sem limite curto:
```bash
herdr agent prompt worker1 "Execute integralmente a tarefa X, valide os critérios e grave o relatório final em .looper/runs/<run-id>/subagent-result.md." --wait
```
Esse comando deve apontar para o agente nativo nomeado e iniciado na pane
dedicada. O agente principal apenas prepara e envia a instrução; não deve
reformular a delegação como um prompt para si mesmo nem executar a tarefa no
canal/pane principal como se fosse o subagente.
O Herdr aguarda nativamente até `idle`, `done` ou `blocked`, sem loops de
consulta. Não envie novos prompts para mandar o agente continuar ou finalizar
enquanto ele estiver trabalhando.

### 6. Acompanhar progresso e ler o resultado final
Para uma observação pontual, somente se necessário e depois de aguardar tempo
proporcional à tarefa, leia no máximo 20 linhas:
```bash
herdr agent read worker1 --source visible --lines 20
```
Se a leitura confirmar que o agente está trabalhando e avançando, pare de ler
e aguarde o estado final. Para coletar o resultado completo, leia apenas o
artefato solicitado no prompt:
```bash
test -s .looper/runs/<run-id>/subagent-result.md
sed -n '1,240p' .looper/runs/<run-id>/subagent-result.md
```
O arquivo deve conter o relatório final, decisões, arquivos/símbolos afetados,
testes e limitações. Se o arquivo não existir, trate a entrega como bloqueada;
não substitua o artefato por uma leitura do output intermediário.

### 7. Intervenção excepcional
Não continue a sessão por rotina. Só envie novas instruções se o agente ficar
`blocked`, houver erro real ou o usuário pedir uma alteração:
```bash
herdr agent prompt worker1 "Resolva o bloqueio identificado e retome a tarefa original." --wait
```
Para controle de teclas no terminal:
```bash
herdr agent send-keys worker1 ctrl+c
```

### 8. Encerrar e limpar o painel
Ao término da tarefa, encerre o painel descartável:
```bash
herdr pane close <pane-id>
```

Em falha, timeout ou cancelamento, consulte apenas metadados de ciclo de vida,
preserve o pane para inspeção humana e relate a ausência do artefato final. Só
leia o output da pane se o usuário pedir explicitamente essa investigação.
