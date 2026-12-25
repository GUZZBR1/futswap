# Preços e margem (2026-12-24)

Os valores ficam em `web/app/config.js`. Só vídeo é vendido. São uma hipótese para aprender com compradores reais, não um preço validado.

## Custo

| Item | Valor usado | De onde vem |
| --- | --- | --- |
| Dólar | R$5,88 | cotação de 24/12/2026 (R$5,65) mais 4% de conversão |
| Imagem | US$0,07 | Qwen em RTX-PRO-6000, contêiner frio: ~40 s de carga, ~20 s para 3 tentativas, 5 s ocioso |
| Vídeo de 5 s | US$0,14 | Wan I2V-A14B em RTX-PRO-6000, contêiner frio: 129 s medidos mais 5 s ocioso |
| Cartão | 3,99% + R$0,39 | stripe.com/br/pricing |
| Assinatura | +0,7% | stripe.com/br/pricing |
| Imposto | 6% | suposição de Simples Nacional; confirmar com contador |

O pior caso é todo pedido pegar a GPU fria: US$0,21 por vídeo, R$1,23. Com pedidos seguidos a carga some e cai para
cerca de US$0,08. Só a GPU entra na conta; CPU e memória do Modal são cobradas à parte e não foram medidas.

O modelo anterior (klein + FastWan) custava perto de US$0,06, mas trocava o rosto da pessoa: semelhança média de 0,41
no vídeo, contra 0,70 agora. A GPU é 4% do preço do avulso: a margem se ganha no valor de cada compra, não nela.

## Margem por venda

| Produto | Preço | Stripe | Imposto | GPU | Sobra | Margem |
| --- | --- | --- | --- | --- | --- | --- |
| Vídeo avulso | R$29,90 | R$1,58 | R$1,79 | R$1,23 | R$25,30 | 85% |
| Pacote de 3, uma vez | R$59,90 | R$2,78 | R$3,59 | R$3,69 | R$49,84 | 83% |
| Passe Livre, 5 vídeos | R$49,90 | R$2,73 | R$2,99 | R$6,15 | R$38,03 | 76% |

O Passe custava R$39,90 (sobrariam R$29,10 com os modelos novos). Quem já assina continua no preço antigo.

Fora da conta: anúncios, moderação, reembolsos, licença de marcas e custos fixos (hospedagem; a Vercel exige plano
Pro para uso comercial).

## O que medir

- Quantos que abrem o pagamento compram, por produto.
- Quantos vídeos cada assinante usa por mês.
- Prévias por vídeo entregue.
