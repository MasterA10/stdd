---
name: rsi
description: "Aprimora uma tarefa importante por ciclos verificáveis, registrando convenções detalhadas e criando automação quando ela for viável e útil."
---

# RSI — Recursive Self-Improvement

Use `$rsi` quando o usuário pedir explicitamente uma execução de autoaprimoramento recursivo para uma tarefa artesanal, crítica ou propensa a erros. Esta skill aprofunda e especializa o ciclo de `$script-reuse`: a tarefa só termina quando os critérios de aceite são demonstrados e o processo aprendido pode ser repetido.

## Preparação

1. Delimite o resultado pedido, os arquivos, sistemas e efeitos que fazem parte do escopo. Leia as instruções locais, o Draw relacionado, os scripts e convenções existentes, e identifique os gates aplicáveis.
2. Converta a intenção em critérios de aceite objetivos, observáveis e verificáveis. Inclua pré-condições, entradas, resultado esperado, casos de borda e sinais de falha relevantes. Registre os critérios no artefato de trabalho apropriado ou no plano de execução; pergunte ao usuário somente quando uma decisão essencial não puder ser inferida.
3. Inspecione o fluxo real antes de automatizá-lo. Reutilize comandos, testes e scripts existentes. Avalie se etapas repetíveis podem ser automatizadas com segurança e se isso reduz erros. Quando sim, aprimore o ponto de entrada existente ou crie script shell, Python ou comando/CLI conforme os padrões do projeto. Quando a tarefa depender de julgamento humano, interação manual ou outra condição que não possa ser automatizada de forma útil, não force um script: documente um procedimento detalhado e reproduzível na convenção. Automatize somente as etapas que puderem ser isoladas com segurança.
4. Se a tarefa repetível operar um navegador autenticado — inclusive deploy pela interface web — e houver um caminho plausível para automatizar com ferramenta oficial do runtime ou Playwright MCP, apresente essa possibilidade e pergunte se o usuário autoriza criar e refinar um script de navegador. Aguarde aprovação antes de começar esse script. Essa autorização cobre a criação da automação, não a execução de uma mutação externa; nunca persista cookies, tokens, credenciais ou dados de sessão.

## Ciclo recursivo

Repita o ciclo abaixo até que todos os critérios sejam satisfeitos no artefato final ou exista um bloqueio externo concreto:

1. Execute o fluxo real pelo ponto de entrada mais representativo e guarde evidência útil da execução, incluindo comando e resultado; não exponha segredos.
2. Quando algo falhar, registre o critério afetado, a saída ou comportamento observado, a causa confirmada e a menor correção que possa evitar repetição. Se a causa ainda for hipótese, investigue antes de escrever como fato.
3. Atualize a implementação, a automação existente quando aplicável, os testes e a convenção pertinente com a correção aprendida. Preserve casos que já passaram e adicione regressão para falhas reproduzíveis quando houver suporte apropriado.
4. Rode novamente o mesmo caminho que falhou e os critérios relacionados. Depois execute os gates do projeto exigidos para a mudança. Não esconda erros, ignore códigos de saída, pule etapas necessárias nem declare sucesso com base apenas em inspeção.
5. Consolide na convenção somente conhecimento durável confirmado. Não repita tentativas às cegas: use cada resultado para refinar o diagnóstico e o procedimento.

Não estabeleça um limite arbitrário de tentativas. Pare quando o aceite estiver demonstrado ou quando faltar uma decisão, acesso, credencial ou pré-requisito externo indispensável. Nesse caso, deixe a automação, quando existir, a convenção e o estado do trabalho coerentes com o que foi comprovado e reporte claramente os critérios bloqueados.

## Automação ou procedimento da tarefa

Toda execução de `$rsi` deve deixar um caminho reproduzível para repetir o trabalho. Use um script ou CLI quando a tarefa, ou parte dela, puder ser automatizada de modo confiável e útil. Se não houver automação adequada, a convenção detalhada é suficiente e deve explicar o procedimento manual com precisão suficiente para que tanto outro agente quanto uma pessoa consigam repeti-lo sem depender de contexto tácito ou reconstruir os passos por tentativa e erro. Não crie um wrapper vazio só para satisfazer esta skill.

Por exemplo, um deploy feito pela interface web do provedor pode ser executado manualmente ou por um script que controle o navegador autenticado, se o fluxo for determinístico e a ferramenta disponível permitir isso com segurança. Primeiro documente as telas, controles, sequência, pré-condições, opções, checkpoints e sinais de conclusão observados; quando houver caminho plausível para script, pergunte ao usuário se quer que você tente criá-lo. Após aprovação, refine-o com evidências do fluxo real. Não substitua a interface por chamadas HTTP não documentadas. Se o script não for viável, a convenção manual detalhada continua sendo um resultado válido. Nunca registre credenciais, tokens ou dados de sessão.

Quando houver script, ele deve:

- viver no diretório convencional do projeto e ter nome, ajuda ou instrução de uso claros;
- validar entradas e pré-requisitos, retornar código diferente de zero quando uma etapa necessária falhar e identificar a etapa no diagnóstico;
- chamar ferramentas e comandos oficiais do projeto em vez de duplicar sua lógica;
- usar padrões seguros, ser idempotente quando possível e explicar efeitos colaterais;
- aceitar parâmetros para diferenças reais de alvo ou ambiente, sem segredos embutidos ou argumentos sensíveis expostos;
- ser executado e validado pelo menos uma vez no caminho final, inclusive com entradas inválidas relevantes quando aplicável.

Para publicação, deploy, exclusão ou outras mutações externas, o script não concede autorização. Confirme o alvo e siga a autorização explícita exigida para a ação; ofereça modo de simulação quando o fluxo suportar. Não dispare uma ação externa sem autorização apenas para completar a validação.

## Convenção e evidências

Crie ou atualize uma convenção técnica focada na tarefa em `.agents/conventions/<assunto>.md`, com frontmatter YAML `name` e `description`, e atualize `.agents/conventions/README.md`. Escreva instruções que um agente e uma pessoa consigam executar sem adivinhar etapas, identificando explicitamente os pontos que exigem decisão humana ou contexto autenticado. Documente apenas o que foi confirmado:

- quando usar o procedimento e quais pré-requisitos precisa;
- entradas, saídas, estados e sequência operacional;
- como executar o script e quais opções são aceitas, ou o procedimento manual passo a passo quando não houver automação viável;
- falhas observadas, causa validada, diagnóstico e recuperação;
- critérios e comandos de verificação, efeitos colaterais, limites e recuperação segura.

Mantenha detalhes específicos na convenção, não no `AGENTS.md`. Evidências transitórias pertencem ao mecanismo de execução do projeto, como `.looper/`; exclua segredos e não transforme uma tentativa isolada em regra permanente. Atualize o Draw antes de qualquer mudança que altere comportamento ou fluxo documentado.

## Conclusão

Conclua somente quando cada critério tiver evidência de aprovação na versão final. Informe o que foi aprendido entre as iterações, os critérios aprovados ou bloqueados, o script criado ou atualizado quando a automação for viável — ou a razão concreta para manter o procedimento manual —, a convenção atualizada, os comandos de validação executados e qualquer limitação restante. Não reporte como concluído um fluxo cujo resultado não foi observado.
