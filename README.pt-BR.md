# Milha Conferida: um pipeline de agentes que confere cada promoção de milhas antes de publicar

🇺🇸 [Read in English](README.md)

A **Milha Conferida** é um canal de Instagram sobre milhas e pontos. Cada post sai de um pipeline diário de agentes de IA que coleta as ofertas, confere cada uma no site oficial do programa, dá uma nota, escreve e desenha o conteúdo e publica pela API oficial do Instagram, **só depois que uma pessoa aprova o lote exato**.

Eu desenhei o produto, as regras e a operação, e construí o sistema com agentes de programação (Claude Code) em dezembro de 2026. Ele roda em produção desde o lançamento do canal, no fim de dezembro de 2026. Este repositório é uma vitrine pública: explica a arquitetura e as decisões. O código que roda, as fontes e as credenciais ficam num repositório privado.

---

## O problema

O conteúdo de milhas no Brasil tem muito ruído. Blogs e perfis repetem as mesmas promoções, muitos posts estão vencidos ou sem as condições (só primeira compra, só assinante de clube, forma de pagamento), e poucos programas grandes dominam o feed enquanto os menores somem.

A aposta de produto: **um canal que só publica o que conferiu no site oficial no mesmo dia**, com todas as condições escritas e com um esforço deliberado de variedade.

## O que o sistema faz todo dia

```mermaid
flowchart LR
    A[1. Coletar<br/>feeds de blogs + páginas oficiais] --> B[2. Conferir<br/>site oficial, no mesmo dia]
    B --> C[3. Pontuar<br/>régua do analista 0-100]
    C --> D[4. Criar<br/>carrossel, stories, X, vídeo]
    D --> E{Aprovação humana<br/>do lote exato}
    E -- sim, hash gravado --> F[5. Publicar<br/>API do Instagram / API do X]
    E -- não --> G[Nada é publicado]
    F --> H[(Base de histórico<br/>anti-repetição)]
    H --> D
```

| Etapa | Agente | O que faz |
|---|---|---|
| 1. Coletar | Coletor | Lê os feeds RSS de blogs especializados, separa oferta de notícia e extrai os números (pontos por real, % de bônus, milhas). Extração opcional com LLM para textos fora do padrão. |
| 2. Conferir | Validador + coletor oficial | Segue cada oferta até um domínio oficial de uma lista fechada (cerca de 60 programas), lê a página no dia e confere: está ativa, o prazo não venceu, o número aparece lá. Também lê direto uma lista de páginas oficiais de campanha. Navegador sem janela só para páginas que dependem de JavaScript. |
| 3. Pontuar | Analista | Põe cada item em uma categoria, filtra ruído, calcula o custo do milheiro só quando o texto traz preço e quantidade, e pontua relevância, urgência e diversidade. Saída: um JSON por item com a conta inteira e o motivo de descarte. |
| 4. Criar | Redator, arte, vídeo | Escreve carrossel, stories e posts do X, desenha os slides (JPEG 1080x1350) e um vídeo vertical. Uma checagem final barra palavras proibidas ("lucro", "garantido", "investimento") e posts acima dos limites das redes. |
| 5. Publicar | Publicadores do Instagram e do X | Só publicam um lote cujo hash de aprovação bate. Por padrão rodam em ensaio. |

Tudo roda no **GitHub Actions**, com agendamento. O pacote do dia chega para revisão num horário fixo, e nada sai sozinho.

## A régua de pontuação

A régua foi escrita como a especificação de um analista sênior de fidelidade e implementada em código determinístico (também serve de prompt para um LLM).

```
score = relevância (0-45) + urgência (0-20) + diversidade anti-viés (0-25) + penalidade (-20 a 0)
```

| Componente | Como pontua |
|---|---|
| Relevância | Transferência bonificada de 80%+ ou valor excepcional: 35-45. Bônus de 50-79% ou boa oferta de clube: 20-34. Bônus baixo ou oferta restrita: 5-19. Campanhas de pontos por gasto têm faixa própria, calibrada. |
| Urgência | Termina hoje: 20. Amanhã: 15. Em 2 a 7 dias: 10. Depois ou sem prazo: 5. Vencida: 0. |
| Diversidade (anti-viés) | Hotéis, locadoras, cruzeiros, programas internacionais e fintechs menores: cerca de 22. Bancos de cobertura média: cerca de 12. Os programas mais cobertos: 3. |
| Penalidade | Só fonte não oficial: -10. Oferta genérica e muito comum: -10. |

| Fila editorial | Score | Destino |
|---|---|---|
| `publicar_agora` | 70+ | Carrossel do feed |
| `banco_de_pautas` | 40-69 | Stories, ou completa o carrossel |
| `descartado` | abaixo de 40, ruído ou vencida | Fora, com o motivo registrado |

Além da nota, limites fixos mantêm o pacote útil: **8 ofertas por dia** (5 no carrossel, 3 stories), **no máximo 2 do mesmo programa** enquanto houver alternativa, e a **regra de ouro**: sem confirmação oficial, sem post, seja qual for a nota.

Detalhes e um exemplo de saída: [docs/scoring.md](docs/scoring.md).

## Pessoa no circuito, garantida pelo código

A IA escreve e desenha, uma pessoa decide o que vai a público. A aprovação não é uma mensagem em que o sistema confia; é uma impressão digital criptográfica do lote exato.

```mermaid
sequenceDiagram
    participant P as Pipeline
    participant H as Revisor humano
    participant Pub as Publicador
    participant IG as API do Instagram
    P->>P: Monta o lote (imagens + legendas)
    P->>H: Pacote do dia + relatório da nota + hash
    H->>Pub: "Sim" a este lote
    Pub->>Pub: Grava approval.json com o SHA-256 do lote
    Pub->>Pub: Recalcula o hash e confere as regras
    alt hash igual, mesmo dia, regras ok
        Pub->>IG: Cria os containers e publica
        Pub->>Pub: Grava na base de histórico
    else algo mudou
        Pub-->>H: Recusa. Nada publicado.
    end
```

Regras que o publicador não quebra (não há opção para pular):

- Sem arquivo de aprovação, ou com hash diferente do lote de agora: não publica. Qualquer mudança numa imagem ou legenda depois do "sim" pede novo "sim".
- Lote com ofertas só publica no mesmo dia em que foi conferido.
- Post já publicado nunca sai de novo.
- Legenda acima de 2.200 caracteres, mais de 30 hashtags, mais de 10 imagens ou arquivo que não é JPEG: para.
- Só publica. Nunca curte, segue, comenta ou manda mensagem.

Ilustração curta: [examples/approval_gate.py](examples/approval_gate.py).

## Memória anti-repetição

Uma base de histórico registra cada oferta publicada, por rede e formato, com uma chave estável (programa + parceiro) e a condição. O redator lê essa base antes de escolher o conteúdo do dia:

- **nova** na rede: preferência;
- **condição nova** (outro número ou regra): entra, marcada no slide;
- **último dia** da oferta: entra uma vez, como lembrete;
- **volta** depois de 7 dias fora daquela rede: entra depois das novas;
- menos de 3 ofertas novas: não sai carrossel naquele dia, em vez de completar com repetidas.

## Decisões de produto

- **Ampliar fontes em vez de afrouxar a regra.** Quando os primeiros dias deram poucas ofertas conferidas, a resposta foi mais fontes oficiais (de alguns blogs para cerca de 60 programas), não aceitar oferta sem conferência.
- **Respeitar os sites.** Programas que bloqueiam leitura automática não são lidos direto. O sistema nunca contorna verificação de robô nem login. Essas ofertas só entram quando outra página oficial as mostra.
- **Só APIs oficiais.** Instagram e X só pelas APIs oficiais, com tokens guardados como secrets cifrados, nunca no código.
- **Toda decisão registrada** com data, o que se decidiu e por quê, para as regras continuarem explicáveis.
- **Calibrar com dados.** A primeira versão da régua deixava passar poucas ofertas. Uma simulação sobre os itens reais do dia mostrou o motivo, e as faixas foram ajustadas (campanha por gasto ganhou faixa própria, o banco de pautas começa em 40).

## Números dos primeiros dias

- Cerca de 60 programas de fidelidade com domínio oficial aceito.
- Em 27/12/2026, uma rodada diária conferiu 95 itens e confirmou 29 nos sites oficiais.
- Até 60 páginas que dependem de JavaScript lidas por rodada, com navegador sem janela.
- Testes offline para o analista e os dois publicadores (sem internet, sem chamada real de API).

## Tecnologia

Python 3 · GitHub Actions (fluxos agendados e manuais) · Playwright (Chromium sem janela, só onde precisa) · openpyxl · Pillow · ffmpeg · Instagram Graph API · X API v2 (OAuth 2.0) · extração opcional com LLM pela Claude API · construído com Claude Code.

## O que aprendi

1. **Agente precisa mais de regra do que de prompt.** O maior salto de qualidade veio de escrever regras explícitas (o que conta como confirmado, o que é ruído, como pontuar) e fazer o código recusar o que fica fora delas.
2. **Pôr a pessoa no único ponto que importa.** Revisar o pipeline inteiro é lento. Aprovar um lote com hash por dia é rápido e ainda dá controle total do que vai a público.
3. **Confiança vem de mostrar a conta.** Cada pacote diário leva a nota detalhada e os motivos de descarte, então dá para checar uma decisão em segundos.
4. **Construir em dias, depois operar.** A primeira versão foi ao ar em cerca de três dias. A maior parte do valor veio depois, corrigindo o que as rodadas reais mostraram: condições faltando, ofertas repetidas, excesso de um só programa.
5. **Determinístico onde dá, IA onde precisa.** Extrair de texto bagunçado pode usar LLM; conferência, nota e a trava de publicação são código simples, que dá para testar.

---

*Repositório de vitrine. Código-fonte, lista de fontes, credenciais e dados da operação ficam privados.*
