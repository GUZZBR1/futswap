# FutSwap (protótipo da landing page)

    npm install
    npm run dev                      # desenvolvimento
    npm run build && npm start       # produção

- `app/config.js`: preços, vagas, vendas, link de pagamento e modo demo.
- `app/page.js`: textos e seções.

## Antes de publicar

- [ ] `demo: false` e vendas reais em `app/config.js`
- [ ] Resultados e depoimentos reais em `app/page.js` (hoje são exemplos)
- [ ] Link de pagamento em `checkoutUrl` e um login para o botão "Entrar"
- [ ] Reescrever `app/ref/chunks/reel.css`, que vem do site de referência
- [ ] Autorização para os escudos dos clubes e para o nome do Neymar, ou remover
- [ ] Confirmar as promessas (cenas novas toda semana, sem marca d'água)
