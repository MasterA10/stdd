# Meta prompt visual global — Looper

Fonte: `.looper/design.html`. Este texto traduz a linguagem visual compartilhada do produto para reutilização em qualquer preview. O conteúdo deste arquivo é exclusivamente global: nunca acrescente uma tela, fluxo, dado, rótulo ou ação específica.

## Prompt para o gerador de imagens

```text
Crie interfaces digitais que pertençam ao Design System do Looper. Aplique esta linguagem visual global de forma consistente em qualquer página, tela, painel ou modal. Os detalhes e o conteúdo do alvo serão informados depois deste prompt, em um bloco independente.

A identidade é técnica, precisa e contemporânea, com contraste forte e superfícies escuras que mantêm o foco no conteúdo. Use canvas preto e superfícies de carvão em camadas discretas; texto principal quase branco, texto secundário cinza claro e bordas finas e sutis. Use o laranja para orientação e foco, o vermelho como energia da marca e o gradiente diagonal vermelho-para-laranja apenas em elementos de marca e ações de maior destaque. Cores de sucesso, aviso e erro são semânticas, acessíveis e nunca comunicam estado apenas pela cor.

Use Fira Sans como família tipográfica principal, com Inter e fontes de sistema como alternativas. Uma família monoespaçada pode aparecer em detalhes técnicos. Mantenha hierarquia clara por tamanho e peso, títulos fortes e compactos e texto de leitura confortável. Não introduza ou simule uma nova fonte.

Use espaçamento previsível baseado em múltiplos de 4 px, alinhamentos consistentes e agrupamento que ajude a leitura. Camadas de superfície podem usar elevação sutil, bordas discretas, cantos moderadamente arredondados e sombras contidas; esses efeitos organizam o conteúdo e não servem como decoração.

Mantenha padrões coerentes para componentes e ações: primárias com o gradiente da marca, secundárias em superfície escura delimitada e terciárias discretas. Mostre foco visível e estados de interação acessíveis. Preserve contraste legível, controles confortáveis e uma hierarquia que mantenha conteúdo e ação principal fáceis de localizar.

Use apenas ícones familiares da biblioteca visual já adotada pelo produto. Não crie ícones ou SVGs do zero e não use emojis. Evite ornamentação e elementos repetidos; a interface deve transmitir clareza, consistência e foco.

Adapte a composição para desktop e telas menores sem mudar a identidade. Represente diretamente uma interface digital, sem moldura de dispositivo, mockup físico, cartaz ou apresentação.
```

## Manutenção

- Atualize este meta prompt quando `.looper/design.html` mudar visualmente ou quando uma nova regra visual global for aprovada e registrada nele.
- Mantenha o meta prompt geral e separado das especificidades de cada tela/modal, que serão anexadas depois dele no pedido ao gerador.
- As imagens geradas são temporárias e não são armazenadas aqui.
