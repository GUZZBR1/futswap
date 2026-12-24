# FutSwap (protótipo da landing page)

    npm install
    npm run dev                      # desenvolvimento
    npm run build && npm start       # produção

- `app/config.js`: preços, vagas, vendas, link de pagamento e modo demo.
- `app/page.js`: textos e seções.
- `app/compra.js`: compra sem sair da página. Sem `.env.local` (veja `.env.example`) ela é simulada.
- `app/compositor.js`: estúdio liberado depois da compra. Envia a foto à API, mostra a prévia e só anima a aprovada.
- `app/reacoes/`: página de reações prontas, igual à principal, com planos próprios em `/reacoes/planos`. `app/pecas.js` tem o que as duas usam.
- `app/galeria.js`: os 24 templates de reação e o que este navegador já comprou; o vídeo toca ao passar o mouse.
  `app/templates.json` é gerado por `python -m harness.library export`; os clipes, pelas outras etapas do mesmo comando.

## Rodar com a API, sem gastar GPU

Na raiz: `VIRAL_GRANT_KEY=teste VIRAL_BETA_VIDEO=1 VIRAL_COOKIE_SECURE=0 uv run uvicorn api.main:app`.
Aqui: copie `.env.example` para `.env.local`, ponha `VIRAL_GRANT_KEY=teste` e rode `npm run dev`.

## Antes de publicar

- [ ] `demo: false` e vendas reais em `app/config.js`
- [ ] Resultados e depoimentos reais em `app/page.js` (hoje são exemplos)
- [ ] Chaves do Stripe, webhook gravando o acesso no servidor e um login para "Entrar"
- [ ] Reescrever `app/ref/chunks/reel.css`, que vem do site de referência
- [ ] Autorização para os escudos dos clubes e para o nome do Neymar, ou remover
- [ ] Confirmar as promessas (cenas novas toda semana, sem marca d'água)
