# Preços e margem (2026-12-24)

Os valores ficam em `web/app/config.js`. Só vídeo é vendido. São uma hipótese para aprender com compradores reais, não um preço validado.

## Custo

| Item | Valor usado | De onde vem |
| --- | --- | --- |
| Dólar | R$5,88 | cotação de 24/12/2026 (R$5,65) mais 4% de conversão |
| Prévia (imagem) | US$0,03 | folga sobre klein-4b em A10 com contêiner frio; não medido por foto |
| Vídeo de 5 s | US$0,03 | FastWan TI2V em L40S: 16 a 17 s de inferência medidos, com folga para a carga |
| Cartão | 3,99% + R$0,39 | stripe.com/br/pricing |
| Assinatura | +0,7% | stripe.com/br/pricing |
| Imposto | 6% | suposição de Simples Nacional; confirmar com contador |

Cada crédito dá 3 prévias; a tabela supõe que todas são usadas (US$0,12 por vídeo, R$0,71).

## Margem por venda

| Produto | Preço | Stripe | Imposto | GPU | Sobra | Margem |
| --- | --- | --- | --- | --- | --- | --- |
| Vídeo avulso | R$29,90 | R$1,58 | R$1,79 | R$0,71 | R$25,82 | 86% |
| Passe Livre, 5 vídeos | R$39,90 | R$2,26 | R$2,39 | R$3,53 | R$31,72 | 79% |

Fora da conta: anúncios, moderação, reembolsos, licença de marcas e custos fixos (hospedagem; a Vercel exige plano
Pro para uso comercial).

## O que medir

- Quantos que abrem o pagamento compram, por produto.
- Quantos vídeos cada assinante usa por mês.
- Prévias por vídeo entregue.
