---
name: implement-frontend
description: "Desenvolve e implementa telas, layouts, componentes e transições de navegação (Nível 2) no backlog Looper; use para tasks de frontend liberadas por looper backlog frontend ou looper backlog task --frontend."
---

# Implement Frontend Agent

Esta skill pertence exclusivamente ao loop de implementação frontend do backlog (Nível 2 — Telas e Views).
Leia-a quando `looper backlog frontend` ou `looper backlog task --frontend` entregar uma task de Nível 2 (`backlog-task` ou `backlog-bootstrap-task`).
Não leia esta skill para edições comuns, perguntas, medições, refatorações livres ou qualquer pedido que não tenha sido entregue pelo cursor do backlog.

## Objetivo

Percorrer o backlog de telas (L2) até a conclusão da camada frontend, uma tela por vez:

```text
looper backlog frontend
  -> ler o contexto da tela L2
  -> consultar $preview-front-end, definir escopo e usar o meta prompt visual global
  -> gerar uma prévia por tela/modal com requisitos específicos em bloco separado
  -> aguardar aprovação explícita, implementar e iterar comparando a aplicação real
  -> consultar .looper/design.html e $system-design
  -> implementar a tela, seus estados visuais e os links/navegação de saída
  -> executar testes focados durante a implementação e a suíte completa uma vez no final do fluxo
  -> associar referências de código (looper draw associate-reference)
  -> looper backlog complete <task-id>
  -> repetir até backlog-layer-empty
```

## Escopo Estrito do Nível 2 (Frontend)

- **O que implementar**:
  1. A view/tela completa: layout, componentes visuais, tipografia, cores, espaçamento e acessibilidade.
  2. Estados de interface: carregamento, vazio, preenchido, sucesso, erro visual e desabilitado.
  3. Validação de formulários no cliente (inputs, máscaras, feedback visual imediato).
  4. Transições e navegação entre telas: links, rotas e redirecionamentos descritos no grafo de navegação do Draw.
- **O que NÃO implementar nesta fase**:
  - Não implementar controllers de backend, models, ORMs, regras de negócio complexas de servidor, persistência em banco de dados ou integrações com APIs externas.
  - Essas responsabilidades pertencem exclusivamente à fase de backend (Nível 3).

## Modularidade da Implementação Frontend

Organize a implementação em módulos reutilizáveis sempre que a stack oferecer esse
suporte:

- Em CSS externo, separe estilos por responsabilidade, componente ou tela relacionada
  e evite concentrar toda a página em uma folha grande. Preserve tokens globais em um
  ponto compartilhado e importe os módulos por uma entrada clara.
- Em Tailwind ou outra stack utility-first, siga a organização idiomática da stack;
  poucos arquivos CSS externos são aceitáveis quando os estilos vivem nas utilities,
  configurações ou componentes.
- Em JavaScript e HTML, extraia componentes, módulos e templates reutilizáveis quando
  houver suporte nativo. Não fragmente HTML estático sem benefício; quando a stack não
  permitir módulos de marcação, adapte a estrutura à realidade do projeto.
- Mantenha cada módulo com uma responsabilidade compreensível e reutilizável, evitando
  duplicação e arquivos monolíticos. A modularidade deve reduzir acoplamento sem impor
  uma divisão artificial à stack.

## Contrato de dados dinâmicos e mock fake

Antes de implementar a tela, classifique cada informação exibida como fixa ou
dinâmica. Informação dinâmica é qualquer valor que possa vir de API, banco,
sessão, configuração, evento, busca, cálculo ou outro estado externo — mesmo que
a implementação real ainda não exista.

Para toda tela que tenha ao menos um dado dinâmico:

1. Use um único JSON de dados fake do projeto, no caminho definido pelo contrato
   da aplicação (por padrão, `mock-fake.json` na raiz da aplicação). Não crie um JSON por
   tela nem espalhe objetos de fixture dentro dos componentes.
2. Acesse os dados somente por uma função/adaptador com o nome lógico
   `get_mock_fake`; a linguagem pode adaptar apenas o casing idiomático, como
   `getMockFake`, mas não deve traduzir ou trocar o nome.
3. Passe para essa função a chave ou caminho do JSON que identifica o payload da
   tela, por exemplo `dashboard.cards` ou `search.results`. A chave precisa ser
   explícita e rastreável; não use índice ou conteúdo hardcoded como substituto.
4. Mantenha a tela consumindo o mesmo contrato de dados que será usado depois
   pela API, banco ou integração. O mock fake substitui somente a fonte durante
## Contrato de telas dinâmicas e mock fake único

Classifique toda informação da tela como fixa ou dinâmica. Se a informação puder
mudar conforme API, banco, sessão, configuração, busca, evento, cálculo ou estado
externo, ela é dinâmica:

- Use um único JSON de mock fake do projeto e acesse sua chave/caminho exclusivamente
  por uma função com nome lógico `get_mock_fake` (ou casing idiomático como `getMockFake`).
- Não crie um JSON por tela nem espalhe payloads dinâmicos diretamente nos componentes.
- No L2, registre somente a chave e o formato esperado, sem salvar o símbolo da função
  de mock; no L3, durante a implementação do backend, associe os símbolos reais das funções,
  controllers, models e integrações.
- O mock fake serve para construir a view e deve manter contrato compatível com a fonte real,
  sem substituir regras, persistência ou integrações de backend.

Uma tela com dados fixos pode usar literais visuais, como título de seção ou texto
de ajuda, quando eles forem realmente invariáveis. Não use hardcode para mascarar
uma lista, perfil, preço, contador, status, resultado de busca, mensagem de API ou
qualquer outro valor que o usuário espera que mude. Os estados loading, vazio,
erro, sucesso e retry devem ser derivados do mesmo ponto de acesso e permanecer
testáveis.

## Recursos de Design e Frontend Obrigatórios

Antes de implementar telas novas ou fazer redesenhos visuais relevantes, siga
`$preview-front-end` (`.agents/skills/preview-front-end/SKILL.md`). Prefixe cada
pedido ao gerador com o meta prompt visual global em `.looper/preview-design-prompt.md`
e acrescente depois um bloco separado com os requisitos específicos da tela/modal.
Gere uma imagem por alvo incluído, apresente-as e aguarde aprovação explícita da
pessoa usuária antes de implementar. Em mudanças amplas, confirme quais itens
precisam de prévia. Imagens são temporárias e não devem ser versionadas. Não use
navegador ou código para fabricá-las. Sem ferramenta de geração de imagens, pare e
informe o bloqueio.

Após a aprovação e a implementação, use Playwright para navegar pela aplicação e
comparar cada tela e modal real com a imagem aprovada. Execute
`npx playwright-cli snapshot` na tela e nos estados relevantes para conferir
estrutura, conteúdo e acessibilidade; complemente o snapshot com screenshots da
aplicação capturadas pelo suporte Playwright já adotado pelo projeto. Compare a
captura e a prévia lado a lado, no mesmo viewport, rota, estado, rolagem e com
conteúdo representativo equivalente. O snapshot estrutural não substitui a
comparação visual.

Faça ciclos de ajuste, captura e comparação até a implementação ficar
praticamente idêntica à prévia aprovada. Revise proporções e posição dos blocos,
largura e altura dos componentes, alinhamento, espaçamento, tipografia, cores,
ícones, densidade de conteúdo e hierarquia das ações. Não conclua com diferenças
visuais claras ainda corrigíveis. Preserve o Design System do projeto durante
todas as iterações: fidelidade não autoriza fontes, cores, componentes ou estilos
fora dos padrões. Se uma diferença for inevitável por uma limitação real da stack
ou dos componentes aprovados, aproxime o resultado ao máximo e relate essa
diferença específica.

Use navegador e screenshots somente para inspecionar a interface implementada,
nunca para fabricar as prévias iniciais. Mantenha as capturas temporárias fora dos
artefatos versionados, salvo se o projeto já exigir evidências persistentes.

### Revisor visual independente opcional

Em telas de alta criticidade visual, quando as diferenças forem difíceis de
resolver ou quando a pessoa pedir uma segunda avaliação, acrescente um subagente
cuja única função seja validar visualmente. Leia `$subagents`
(`.agents/skills/subagents/SKILL.md`) e use o Herdr com um agente nativo em pane
visível. Peça autorização antes de iniciar se o pedido atual não tiver
autorizado subagentes.

O agente principal mantém toda a responsabilidade pela implementação. O
validador recebe a prévia aprovada e o screenshot Playwright da rodada atual e
devolve um parecer severo, objetivo e específico: diferenças por região,
referência esperada, desvio observado, impacto e correção sugerida. Atribua ao
validador somente essa revisão; ele não pode editar arquivos, implementar
correções, alterar o Design System ou fabricar/retocar imagens. Peça uma
conclusão explícita `aprovada` ou `precisa iterar`, sustentada pelas evidências.

Inclua no prompt completo a tela/modal, rota, viewport, estado, conteúdo
representativo e tokens/componentes pertinentes do projeto, junto dos dois
artefatos visuais. Após receber o parecer, o agente principal decide e aplica as
correções compatíveis com o Design System, faz nova captura e solicita outra
revisão independente. Continue até o revisor não apontar desvios claros e a
interface ficar praticamente idêntica à prévia. Se a orquestração Herdr não
estiver disponível, faça a comparação no agente principal e registre a
limitação.

Depois da aprovação, ao construir, refinar ou revisar telas e componentes:
1. **`.looper/design.html`**: Consulte e respeite obrigatoriamente identidade visual, tokens de tipografia, paleta de cores, espaçamentos, estados e contraste definidos no projeto segundo as convenções do Open Design.
2. **`$system-design` (`.agents/skills/system-design/SKILL.md`)**: Consulte tokens, estrutura de 9 seções do Open Design, padrões de componentes, hierarquia visual e decisões de acessibilidade documentadas no projeto e na biblioteca do Open Design.

Você pode adicionar novos guias ou recursos complementares de frontend na pasta `.agents/skills/` sem alterar as regras fundamentais.

## Escopo, Draws e Rastreabilidade

- Leia o Draw relacionado e seus subfluxos apenas na medida necessária para a task.
- Não implemente folhas do grupo de funcionalidades não implementadas sem escopo aprovado.
- Preserve `draw_ref`, `parent_draw_ref`, `parent_node_id` e `root_draw_ref`. Trate fluxo órfão como bloqueio em árvores `$draw-system-level-1` a `$draw-system-level-3`.
- A associação não é automática. Em todo loop, antes de `backlog complete`, associe explicitamente cada nó entregue aos arquivos e símbolos (`qualified_name`) reais da interface em `code_refs`, quando a rastreabilidade visual estiver disponível. Nunca associe o símbolo de `get_mock_fake` ou de outra função usada somente para fornecer dados fake no L2.
- Para associar cada nó, use o símbolo de tela/componente real:
  ```bash
  looper draw associate-reference --draw-id <draw-id> --node-id <node-id> \
    --qualified-name '<símbolo-real>' --source-dependency '<dependência-opcional>'
  ```
- Execute `looper draw symbols` e confira que a associação foi gravada no nó correto. Se estiver ausente ou vazia, deixe a task aberta.
- O `backlog complete <task-id>` só pode ser o último comando do loop.
- Após concluir a implementação, associe o arquivo e, quando possível, o componente/função real no `code_refs`; o gate `looper test` valida `draw.level2_missing_code_ref` e `draw.empty_node_symbol` somente para nós cuja implementação esteja concluída.

## Memória contextual seletiva

Antes de `backlog complete`, verifique se a implementação confirmou uma regra reutilizável. Registre tipografia, cores, espaçamento, estados, animações e interações no `.looper/design.html`; registre contratos e detalhes técnicos reutilizáveis em `.agents/conventions/`. Mantenha o `AGENTS.md` curto, com visão geral e regras operacionais. Não registre hipóteses ou segredos.

## Cursor e Conclusão

1. Execute `looper backlog frontend` para receber a próxima tela.
2. Cada task frontend entrega **exatamente 1 tela por vez** (`batch_size = 1`).
3. Após cada tela, execute somente os testes focados na task e conclua com
   `looper backlog complete <task-id>` quando essa validação passar. Reserve a
   suíte completa para uma única execução após o último item do fluxo. Se a suíte
   completa equivalente já tiver rodado depois das últimas alterações — inclusive
   por `npx playwright test` — não a repita via `looper test`; rode novamente
   apenas os testes afetados por alterações posteriores.
4. Registre o trabalho com:
   ```bash
   looper log "Implementa tela da task <task-id>" --type implementacao
   ```
5. Repita até receber `kind: "backlog-layer-empty"` com `layer: "frontend"`.
