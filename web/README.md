# FutSwap (protótipo da landing page)

    npm install
    npm run dev                      # desenvolvimento
    npm run build && npm start       # produção

- `app/config.js`: preços, vagas, vendas, link de pagamento e modo demo.
- `app/page.js`: textos e seções.
- `app/compra.js`: compra sem sair da página. Sem `.env.local` (veja `.env.example`) ela é simulada.
- `app/compositor.js`: estúdio liberado depois da compra. A geração ainda não chama a API.

## Antes de publicar

- [ ] `demo: false` e vendas reais em `app/config.js`
- [ ] Resultados e depoimentos reais em `app/page.js` (hoje são exemplos)
- [ ] Chaves do Stripe, webhook gravando o acesso no servidor e um login para "Entrar"
- [ ] Reescrever `app/ref/chunks/reel.css`, que vem do site de referência
- [ ] Autorização para os escudos dos clubes e para o nome do Neymar, ou remover
- [ ] Confirmar as promessas (cenas novas toda semana, sem marca d'água)
