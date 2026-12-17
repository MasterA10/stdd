---
name: script-reuse
description: Encontra, usa e melhora scripts de projeto para tarefas repetíveis como build, testes, análise e deploy, reduzindo erros de comandos refeitos manualmente.
---

# Script Reuse

Use esta skill sempre que executar ou preparar uma rotina repetível de build, teste, lint, análise, migração, empacotamento ou deploy. Se o projeto já mostra que uma tarefa vai voltar a acontecer, deixe um ponto de entrada executável para ela — por exemplo, um script shell ou Python, ou um comando/CLI do projeto — em vez de depender de uma sequência reconstruída a cada vez.

## Fluxo

1. Procure primeiro nos scripts do repositório, alvos de `Makefile`, tarefas do gerenciador de pacotes, CI e documentação. Leia o que o comando realmente faz e prefira o ponto de entrada oficial do projeto.
2. Execute o caminho existente com os parâmetros adequados. Não copie um procedimento longo para um comando ad hoc se o projeto já tiver uma automação equivalente.
3. Se um script falhar, investigue a causa e corrija o próprio script quando a falha revelar uma fragilidade reutilizável. Reexecute o mesmo ponto de entrada e confirme que o resultado está correto; não esconda a falha com `|| true`, saída ignorada ou etapas puladas.
4. Se a rotina ainda não tiver automação e for provável que se repita, crie um ponto de entrada no local e na linguagem convencionais do projeto. Escolha shell para orquestração curta, Python para validações ou lógica estruturada, e o CLI existente quando ele já cobrir o fluxo. Builds, deploys e sequências recorrentes de preparação são bons candidatos quando o próprio projeto indica que serão repetidos. Mantenha o escopo focado e componha comandos existentes em vez de duplicar lógica.
5. Dê ao ponto de entrada um nome e uma forma de uso previsíveis; documente parâmetros, pré-requisitos e efeitos. Se a rotina precisar de diferentes ambientes ou alvos, exponha essas diferenças como argumentos validados em vez de editar o script a cada execução.
6. Quando mudar comportamento, argumentos, pré-requisitos ou efeitos do script, atualize sua ajuda ou documentação de uso. Registre decisões de execução recorrentes onde o projeto mantém suas convenções.

## Automação de tarefas no navegador

- Se uma tarefa pedida pelo usuário for determinística, provavelmente se repetir e envolver o navegador autenticado, avalie se é possível automatizar as interações por meio da ferramenta oficial do runtime ou do Playwright MCP. Um fluxo pela interface web, como um deploy, não deve ser tratado como impossível de automatizar só por acontecer no navegador.
- Antes de criar esse script de navegador, descreva a oportunidade e pergunte se o usuário autoriza tentar. Só depois da aprovação, inspecione o fluxo real e construa a automação de forma iterativa, reaproveitando um ponto de entrada existente se houver. Scripts para executar tarefas do usuário são distintos de scripts de teste.
- Se não for tecnicamente viável ou seguro reutilizar o contexto autenticado, mantenha uma convenção manual detalhada. Nunca grave cookies, tokens, credenciais ou dados de sessão. A aprovação para criar automação não substitui a autorização para executar um deploy ou outra mutação externa.

## Qualidade da automação

- Faça o script falhar com código diferente de zero quando uma etapa necessária falhar, mostre qual etapa ocorreu e preserve mensagens úteis para diagnóstico.
- Aceite parâmetros explícitos para diferenças reais entre ambientes; valide-os e escolha padrões seguros. Evite caminhos absolutos, estado oculto e dependência acidental do diretório atual.
- Mantenha a rotina previsível e, quando possível, idempotente. Explique pré-requisitos e efeitos colaterais que possam surpreender quem executa.
- Não grave credenciais ou dados sensíveis no código, argumentos visíveis, logs ou arquivos versionados. Consuma segredos do mecanismo já adotado pelo projeto.
- Para deploys e outras ações externas, confira o alvo e o modo de execução antes de agir, respeite a autorização do usuário e inclua uma opção de simulação quando o provedor permitir. Um script reutilizável não concede autorização para publicar ou alterar sistemas externos.
- Não crie um wrapper para um comando simples que já seja claro, estável e fácil de repetir. Automatize quando reduzir erros, consolidar várias etapas ou deixar o processo reproduzível; evite abstração sem benefício concreto.

## Encerramento

Ao concluir, informe qual ponto de entrada foi reutilizado ou aprimorado, os arquivos alterados e a validação executada. Se a rotina continua falhando por uma dependência externa ou configuração ausente, reporte a causa e o passo bloqueado sem declarar sucesso.
