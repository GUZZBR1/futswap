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
| Acesso vitalício, 1º lote | R$39,90 | R$1,98 | R$2,39 | R$0,00 | R$35,53 | 89% |
| Acesso vitalício, último lote | R$129,90 | R$5,57 | R$7,79 | R$0,00 | R$116,54 | 90% |
| Reação avulsa | R$14,90 | R$0,98 | R$0,89 | R$0,00 | R$13,03 | 87% |
| Vídeo avulso com o cliente | R$34,90 | R$1,78 | R$2,09 | R$2,29 | R$28,74 | 82% |
| Passe Livre, 3 vídeos (pior caso) | R$49,90 | R$2,73 | R$2,99 | R$6,88 | R$37,30 | 75% |

O Passe Livre saiu de 60% no pior caso (5 criações por R$39,90) para 75% (3 vídeos por R$49,90).

## Acesso vitalício por lote

10 vagas a R$39,90, 20 a R$59,90, 30 a R$79,90, 50 a R$99,90 e depois R$129,90. A contagem vem das vendas
confirmadas (`/v1/sales`), separada entre teste e produção, e o checkout cobra o lote do momento. Compras simultâneas
no fim de um lote podem pagar o preço anterior. Reembolso tira a venda da conta.

É receita uma vez só, no lugar de R$19,90 por mês: entra mais caixa no começo e menos ao longo do tempo. Vale medir.
O VolumeReel, referência do modelo, cobra US$99 por mais de 3.000 clipes; aqui são 24.

Fora da conta: anúncios, moderação, reembolsos e custos fixos (hospedagem; a Vercel exige plano Pro para uso comercial).

## Quanto pagam

Sem pesquisa de preço para vídeo com o cliente dentro. O RideFX cobra US$12 a 69 por mês por cerca de 5 a 25 vídeos
(consultado em 24/12/2026), em outro nicho.

## O que medir

- Quantos que abrem o pagamento compram, por produto.
- Quantos vídeos cada assinante usa por mês (decide se 3 vídeos por R$49,90 seguram o assinante).
- Tentativas por entrega: se passar de 1,5, refazer a conta.
