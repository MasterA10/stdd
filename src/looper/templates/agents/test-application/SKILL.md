---
name: test-application
description: Orienta Playwright, lint e outras validações do projeto, como pgTAP; evita repetir testes Playwright aprovados quando apenas testes ou harness estão sendo corrigidos.
---

# Test Application

Use esta skill para decidir como validar a aplicação com os runners e gates que o
projeto realmente possui. Isso pode incluir Playwright, lint, type-check, análise
estática, pgTAP, testes unitários, integração ou comandos próprios do repositório;
descubra a configuração existente antes de escolher comandos. Para planejar cobertura
baseada em Draws dentro do loop de implementação/teste, use `$test-loop`.

## Escolha do escopo

- Identifique os testes que cobrem a mudança e rode apenas esses testes quando o
  impacto estiver claro.
- Inclua os demais validadores exigidos pelo projeto, como lint, type-check, análise
  estática e suítes de banco (por exemplo, pgTAP), respeitando os runners e a forma de
  execução já configurados.
- Rode a suíte Playwright completa uma vez quando a validação da aplicação toda for
  necessária ou quando não estiver claro quais testes foram afetados.
- Lint, type-check, análise estática e outras validações rápidas podem ser executadas
  novamente quando isso ajudar a confirmar uma correção.
- Para Playwright, escolha um único comando final para aquela execução, como
  `looper test --playwright` ou `npx playwright test`. Não rode ambos para repetir a
  mesma suíte.

## Tratamento dos resultados

- Registre quais testes passaram e quais falharam na primeira execução.
- Se os testes Playwright passaram, encerre a validação sem executá-los de novo.
- Se alguns testes Playwright falharam e a aplicação não mudou, investigue e ajuste
  somente os testes, fixtures ou harness com falha. Depois rode apenas os casos que
  falharam. Preserve os resultados aprovados; não repita a suíte inteira.
- Para lint e demais validadores rápidos, rode-os novamente quando necessário para
  confirmar que os ajustes passaram.
- Se a falha revelar um defeito na aplicação e o código de produção for corrigido,
  rode novamente o teste Playwright que reproduziu o defeito para confirmar a
  regressão corrigida. Rode também os outros testes afetados pela mudança de produção.
  Uma nova execução completa só se justifica quando a correção ampliar ou tornar
  incerto o impacto.
- Se um teste falhar por ambiente ou pré-condição ausente, registre-o como bloqueado
  ou não executado; não o conte como aprovação nem repita testes aprovados.

## Playwright

Interaja com a aplicação pela interface real. Use `npx playwright-cli` para explorar
ou diagnosticar o fluxo e Playwright Test para regressões automatizadas. Não simule
ações de UI por requisições HTTP artificiais ou injeção de dados no banco; seeds de
usuário são permitidos apenas para autenticação quando a aplicação não oferece
autocadastro.

Após qualquer execução Playwright, anote o resultado por teste. Uma falha não autoriza
repetir casos aprovados enquanto a aplicação não mudar. Se houver mudança de produção,
reavalie o impacto e execute de novo somente os testes necessários para validar essa
mudança.

## Relato

Informe os comandos executados, os testes aprovados e reexecutados, a causa das falhas
e qualquer bloqueio. Não declare a aplicação aprovada com testes falhos, bloqueados ou
não executados apresentados como sucesso.
