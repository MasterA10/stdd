---
name: preview-front-end
description: "Gera uma prévia visual real com um modelo de geração de imagens e aguarda aprovação explícita antes de construir ou redesenhar uma interface."
---

# Preview Front End

Use esta skill antes de implementar uma tela nova ou fazer um redesenho visual relevante. O objetivo é validar a direção visual com a pessoa usuária antes de escrever a interface.

## Fluxo obrigatório

1. Entenda as telas e seu contexto no Draw ou no pedido. Em prototipação evolucionária, o pedido e o protótipo inicial podem anteceder um Draw completo; registre nos Draws as decisões visuais e de comportamento aceitas conforme o protótipo evoluir. Liste cada tela e cada modal relevante como um estado visual próprio, com objetivo, conteúdo, ações principais, dados e estados necessários.
2. Se o escopo envolver muitas telas, modais ou uma alteração ampla, estime e mostre essa lista e pergunte se a pessoa quer prévias para tudo ou somente para itens específicos. Aguarde a escolha antes de gerar; não reduza o escopo por conta própria. Para escopo pequeno, considere todos os itens identificados.
3. Consulte `.looper/design.html` e as convenções de interface do projeto. Use o Design System como única fonte para montar ou atualizar o meta prompt visual global salvo em `.looper/preview-design-prompt.md`. Esse meta prompt traduz em linguagem natural a identidade, paleta, tipografia, espaçamento, componentes, estados e acessibilidade do sistema. Ele descreve a linguagem visual compartilhada; nunca inclui conteúdo, dados, layout ou requisitos exclusivos de uma tela.
4. Para cada alvo, escreva um bloco separado com o contexto e os requisitos específicos daquela tela ou modal. Monte o pedido ao gerador sempre nesta ordem: primeiro o meta prompt global completo, depois as especificidades do alvo. Mantenha os dois blocos separados para que instruções de uma tela não contaminem o padrão global.
5. Escolha a ferramenta de geração de imagem disponível no ambiente: ImageGen no GPT, Nano Banana no Gemini ou outro modelo nativo de geração de imagens. Gere uma imagem por tela e por modal incluído no escopo, com conteúdo representativo e viewport adequado ao uso. Não substitua imagens por um wireframe textual.
6. Mostre as imagens à pessoa usuária, identificadas pela tela ou modal, e peça aprovação explícita ou ajustes. A aprovação de uma prévia específica confirma aquela tela; feedback sobre uma preferência visual geral pode atualizar o meta prompt. Preserve pedidos exclusivos de uma tela no bloco específico. Aguarde aprovação de todos os alvos incluídos antes de implementar.
7. Só comece a implementação depois das aprovações explícitas. Se a pessoa pedir mudanças, atualize os blocos correspondentes e gere novas prévias afetadas. Depois da implementação, use Playwright para abrir e navegar pela interface real. Use `npx playwright-cli snapshot` nos estados relevantes para conferir estrutura e conteúdo, e capture screenshots da aplicação com o suporte Playwright já usado pelo projeto. Compare cada captura com a imagem aprovada no mesmo viewport, rota, estado, posição de rolagem e conteúdo representativo. Repita captura, comparação e ajustes até a tela ficar praticamente idêntica à prévia aprovada; não encerre enquanto houver diferenças visuais claras. Atualize o meta prompt apenas quando o Design System mudar ou quando a pessoa aprovar uma nova regra visual global.

## Validação visual adversarial com subagente (opcional)

Para telas de alta criticidade visual, iterações difíceis ou quando a pessoa pedir uma revisão independente, pode-se usar um segundo agente dedicado somente à validação visual. Consulte `$subagents` (`.agents/skills/subagents/SKILL.md`) e faça a orquestração pelo Herdr, em uma pane visível com agente nativo.

- O agente principal continua responsável por implementar e ajustar a interface. O subagente recebe a prévia aprovada e a captura Playwright atual, compara as duas e devolve somente um parecer rigoroso com diferenças observadas e mudanças concretas sugeridas.
- A função do subagente é exclusivamente revisar: não editar código, estilos, Draws, Design System ou imagens; não implementar correções; não negociar o critério de fidelidade. Ele deve agir como um revisor carrasco, apontando até divergências pequenas que prejudiquem a semelhança.
- Envie no prompt inicial completo os arquivos/imagens de referência e da captura atual, tela ou modal, rota, viewport, estado, dados representativos e os padrões relevantes do Design System. Peça um relatório por diferença com região, prévia esperada, resultado observado, impacto e ajuste objetivo; conclua com `aprovada` ou `precisa iterar` e a justificativa.
- A ativação continua opcional e respeita a autorização para subagentes: use-a quando a pessoa pedir ou quando o escopo já autorizar; caso contrário, pergunte antes de iniciar o subagente. Se Herdr ou o agente visual não estiver disponível, faça a comparação com o agente principal e informe essa limitação.
- Para cada rodada, o principal aplica as recomendações compatíveis com o Design System, captura a tela novamente e solicita uma nova avaliação independente. Só finalize quando o parecer não apontar divergências visuais claras e a tela estiver praticamente idêntica à prévia; se persistir uma limitação real, registre-a e aproxime o resultado ao máximo.

## Meta prompt e imagens temporárias

- `.looper/preview-design-prompt.md` é o meta prompt visual persistente do projeto. Crie-o quando estiver ausente e atualize-o quando os documentos oficiais do Design System mudarem. Não derive a linguagem visual global de uma única tela ou screenshot.
- O meta prompt deve ser uma descrição autossuficiente em linguagem natural do Design System, reutilizável para qualquer tela e imagem. Não coloque instruções de conteúdo, nomes, dados, composição ou fluxo específicos de uma tela nesse arquivo.
- As especificidades de cada tela/modal pertencem somente ao bloco enviado depois do meta prompt e podem variar entre imagens.
- Imagens geradas são artefatos temporários: apresente-as na conversa, mantenha-as acessíveis apenas pelo tempo necessário à aprovação e comparação e descarte-as depois. Não as versione nem crie cópias persistentes no projeto, salvo pedido explícito da pessoa usuária.

Se não houver no ambiente nenhum modelo ou ferramenta capaz de gerar imagens, pare antes de implementar e informe o bloqueio. Não simule aprovação, não avance com a construção da interface e não invente uma imagem substituta.

## Regras para gerar a prévia

- A imagem precisa ser produzida por um modelo de geração de imagens. É proibido usar navegador, screenshot de página, HTML/CSS, SVG, canvas, desenho em código ou composição programática para fabricar a prévia.
- Esta proibição vale para criar a prévia inicial: após a aprovação, navegador, Playwright e screenshots da aplicação implementada podem e devem ser usados para inspecionar e comparar o resultado real.
- `snapshot` do Playwright documenta a estrutura e o estado acessível, mas não substitui screenshot nem comparação visual. Para cada alvo aprovado, confronte a imagem gerada e a captura real lado a lado e refine o layout, as proporções, o alinhamento, os espaçamentos, a tipografia, as cores, os ícones e a densidade até chegar a uma semelhança prática extrema.
- Busque fidelidade visual praticamente idêntica à prévia aprovada, sem violar tokens, fontes, componentes, acessibilidade ou outras convenções do Design System. O padrão do projeto prevalece quando algum detalhe da imagem gerada não puder ser reproduzido sem quebrar essas regras; aproxime o resultado ao máximo e explique qualquer diferença inevitável.
- Use o Design System e as convenções existentes como base. Reaproveite cores semânticas e componentes documentados; quando precisar propor cores ainda não definidas, apresente papéis claros (fundo, superfície, texto, borda, destaque e estados) para revisão.
- Preserve a tipografia definida pelo projeto: família principal, alternativas, pesos e escala tipográfica. Não introduza, importe ou carregue novas fontes sem pedido explícito da pessoa usuária.
- Reuse os padrões existentes de botões e CTAs, incluindo formato, tamanho, estados, rótulos e hierarquia entre ação primária e secundárias. Não crie um estilo paralelo para destacar uma ação.
- Dê prioridade a hierarquia clara, leitura rápida, ações principais fáceis de localizar e conteúdo sem redundância. Cada componente deve ajudar a entender ou concluir uma tarefa.
- Em sistemas de gestão, aproveite bem a área útil com agrupamento consistente, alinhamento, filtros próximos dos resultados, tabelas legíveis e densidade equilibrada. Destaque a ação primária e mantenha ações secundárias discretas.
- Em páginas de conteúdo ou marketing, organize título, contexto, conteúdo e chamada para ação numa ordem visual inequívoca, com respiro e níveis tipográficos coerentes.
- Use ícones familiares da biblioteca já adotada pelo projeto para ações reconhecíveis, com rótulos ou nomes acessíveis quando necessário. Não crie SVGs do zero, não use emoji como ícone ou decoração e evite ícones ambíguos.
- Em sistemas de gestão, escreva copy curta e fácil de escanear. Evite blocos de texto densos, instruções repetidas, títulos redundantes e rótulos que repetem informação já visível; use hierarquia, agrupamento e ícones da biblioteca para facilitar a leitura sem esconder contexto necessário.
- Evite cartões e métricas repetidos, excesso de cores de destaque, divisórias sem função, texto decorativo, controles ambíguos e informação importante indicada somente por cor.
- A prévia comunica a composição visual; não apresente elementos gerados como funcionalidades já implementadas. Preserve no código os requisitos de responsividade, acessibilidade e dados definidos pelo projeto.
