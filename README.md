# FutSwap

Vídeos de futebol com IA a partir da foto do cliente, com a camisa do time dele.

## Partes

| Pasta | O que é | Onde roda |
| --- | --- | --- |
| `web/` | Site em Next.js: vitrine, pagamento (Stripe) e estúdio | Vercel |
| `api/` | FastAPI com SQLite e arquivos: pedidos, créditos e biblioteca | Railway |
| `workers/` | Geração em GPU (imagem, vídeo, texto para vídeo) | Modal |
| `harness/` | Linha de comando para gerar, medir e publicar modelos | sua máquina |

O navegador fala com o site, que repassa `/v1/*` para a API. O pagamento é confirmado pelo servidor do site
(retorno do Checkout e webhook), que concede os créditos na API com `VIRAL_GRANT_KEY`. A API chama os workers no
Modal quando `VIRAL_ENGINE=modal`.

## Rodar sem gastar GPU

    VIRAL_GRANT_KEY=teste VIRAL_BETA_VIDEO=1 VIRAL_COOKIE_SECURE=0 uv run uvicorn api.main:app
    cd web && cp .env.example .env.local && npm install && npm run dev   # ponha VIRAL_GRANT_KEY=teste

## Testes

    uv run pytest -q                                   # ffmpeg instalado roda também os testes de vídeo
    cd web && npm run lint && npm test && npm run build

## Publicar

O push na `main` do repositório ligado publica sozinho, e só o que mudou:

| Onde | Publica quando muda | Como está configurado |
| --- | --- | --- |
| Vercel (site) | `web/` | Root Directory `web` e Ignored Build Step no projeto |
| Railway (API) | `api/`, `harness/`, `workers/`, `assets/`, `deploy/api/`, `pyproject.toml`, `uv.lock` | Watch Paths e Dockerfile Path nas configurações do serviço |

Se a mudança mexer nos dois e o site depender da API, confira a API no ar antes.

À mão, quando precisar:

- Workers: `modal deploy workers/<nome>/app.py` (não tem deploy automático).
- Biblioteca de reações nova (`artifacts/library`, fora do git, gerada por `python -m harness.library`):
  `cd deploy/api && sh publicar.sh --service api`. A API guarda uma cópia no volume.
- Site sem passar pelo git: `vercel deploy --prod` na raiz do repositório.

No webhook da Stripe: `checkout.session.completed`, `checkout.session.async_payment_succeeded`, `invoice.paid`,
`customer.subscription.deleted`, `charge.refunded`, `charge.dispute.created`.

## Variáveis

Os modelos estão em `.env.example` (API) e `web/.env.example` (site).

## Acesso sem login

Cada compra é uma carteira, e quem tem o token dela gasta os créditos, baixa as reações e abre o portal da
assinatura. O link de acesso e o id da sessão de pagamento (válido por 7 dias para recuperar o token) valem como
senha. Um login de verdade ainda não existe.

## Antes de cobrar de verdade

- Só vídeo é vendido. Cada cena do site tem um template em `CLIPS` (`api/catalog.py`); reações prontas saíram do site.
- As camisas levam o escudo do clube (`assets/templates/clubes`). Escudo é marca registrada: vender exige autorização.
- `/termos` e `/privacidade` descrevem o que o sistema faz, mas ainda precisam da revisão de um advogado.
- Conferência: o texto passa pelo Groq antes de cobrar; idade aparente, rosto e nudez são conferidos no worker de imagem.
