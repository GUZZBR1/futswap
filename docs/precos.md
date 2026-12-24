# Preços e margem (2026-12-24)

Os valores ficam em `web/app/config.js`. São uma hipótese para aprender com compradores reais, não um preço validado.

## Custo

| Item | Valor usado | De onde vem |
| --- | --- | --- |
| Dólar | R$5,88 | cotação de 24/12/2026 (R$5,65) mais 4% de conversão |
| Imagem (prévia ou foto) | US$0,03 | folga sobre klein-4b em A10 com contêiner frio; não medido por foto |
| Vídeo 720p | US$0,30 | medido: US$0,157 de inferência na H100 mais US$0,07 de carga, com folga |
| Cartão | 3,99% + R$0,39 | stripe.com/br/pricing |
| Assinatura | +0,7% | stripe.com/br/pricing |
| Imposto | 6% | suposição de Simples Nacional; confirmar com contador |

Cada crédito dá 3 prévias; a tabela supõe que todas são usadas.

## Margem por venda

| Produto | Preço | Stripe | Imposto | GPU | Sobra | Margem |
| --- | --- | --- | --- | --- | --- | --- |
| Foto avulsa | R$12,90 | R$0,90 | R$0,77 | R$0,53 | R$10,69 | 83% |
| Vídeo avulso | R$29,90 | R$1,58 | R$1,79 | R$2,29 | R$24,23 | 81% |
| Passe Livre, 5 vídeos (pior caso) | R$39,90 | R$2,26 | R$2,39 | R$11,46 | R$23,79 | 60% |
| Passe Livre, 2 vídeos e 3 fotos | R$39,90 | R$2,26 | R$2,39 | R$5,29 | R$29,96 | 75% |
| Reação avulsa | R$9,90 | R$0,79 | R$0,59 | R$0,00 | R$8,52 | 86% |
| Passe Reações | R$19,90 | R$1,32 | R$1,19 | R$0,00 | R$17,38 | 87% |

Com os preços anteriores o Passe Livre (R$29) ficava em 48% no pior caso.

Fora da conta: anúncios, moderação, reembolsos e custos fixos (hospedagem; a Vercel exige plano Pro para uso comercial).

## Quanto pagam

Ofertas brasileiras de foto com IA encontradas em 24/12/2026: 3 fotos por R$19,90 (Foto Studio IArt), 5 fotos por
R$39,90 (Retratou), 1 foto por R$20 (vendedor no Instagram), planos de R$37 a R$87 por mês (PhotoGen). O principal
substituto é de graça: fazer a foto no ChatGPT ou Gemini com um prompt pronto, tendência já coberta pela imprensa.
Por isso a foto avulsa caiu para R$12,90 e o vídeo, que é mais difícil de fazer sozinho, ficou em R$29,90.

## O que medir

- Quantos que abrem o pagamento compram, por produto.
- Quantos vídeos cada assinante usa por mês (decide se 5 créditos cabem em R$39,90).
- Tentativas por entrega: se passar de 1,5, refazer a conta.
