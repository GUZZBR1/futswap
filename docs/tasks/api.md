# Tarefa: API do MVP de foto

> Registro histórico do pedido que criou a API. O estado atual está no `README.md` da raiz.

Leia `harness/contracts.py`, `harness/run.py`, `workers/image/app.py` e a seção "Contrato público proposto" em `docs/frontend/frontend-architecture.md` do repositório do frontend (só leitura; os tipos TypeScript de lá são o formato das respostas).

Arquivos: `api/`, `tests/test_api_*.py` e `pyproject.toml` (só para dependências, com `uv add`). Não altere mais nada. Não faça commit.

## Escopo
Somente foto. FastAPI, SQLite (`sqlite3` da biblioteca padrão) e arquivos em disco, em `VIRAL_DATA_DIR` (padrão `artifacts/api`). Sem fila externa, sem ORM, sem login, sem LLM. Pagamento fora do MVP: `payment` e `price` ficam ausentes e o pedido entra direto na fila.

## Arquivos
- `api/schemas.py`: modelos Pydantic públicos, com JSON em camelCase, iguais aos tipos do contrato.
- `api/catalog.py`: catálogo fixo com três experiências: `gol-no-estadio`, `selfie-na-arquibancada`, `chute-no-gramado`. Cada uma tem um input `photo` obrigatório (JPEG, PNG ou WebP, até 10 MB, lado menor de pelo menos 512 px) e um input `text` opcional, até 200 caracteres, com detalhes do pedido. O prompt interno de cada uma vem de `CENAS` em `experiments/teste1_foto.py`, com o texto do usuário anexado. Estádio genérico, uniforme sem marca, outras pessoas fictícias.
- `api/engine.py`: função que recebe `WorkerRequest` e devolve `WorkerResponse`. `VIRAL_ENGINE=fake` (padrão) devolve uma imagem local 832x1024 com o texto "SIMULAÇÃO"; `VIRAL_ENGINE=modal` usa `harness.run.call_remote`. Qualquer outro valor impede o início.
- `api/moderation.py`: recusa, antes de gerar, texto com nudez, conteúdo sexual, violência explícita ou ódio, por lista de termos com texto normalizado (minúsculas, sem acento, palavra inteira). Comentário curto dizendo que é o mínimo e não analisa a foto.
- `api/store.py`: tabelas `uploads` e `orders`, e os arquivos.
- `api/main.py`: rotas e processamento.

## Rotas (prefixo `/v1`)
- `GET /experiences`, `GET /experiences/{slug}`.
- `POST /intents` `{text}`: 0 a 3 sugestões por palavras-chave; o texto original vai em `prefilled`.
- `POST /uploads` multipart: valida pelo conteúdo com Pillow, não pela extensão; aplica a rotação EXIF, regrava sem metadados e devolve `uploadId`. Limite o tamanho durante a leitura e o número de pixels (40 MP).
- `POST /orders`, com cabeçalho `Idempotency-Key` obrigatório: `{experienceSlug, inputs, uploadId, acceptedTermsVersion}`. O mesmo cabeçalho com o mesmo corpo devolve o mesmo pedido; com corpo diferente, 409. Grava o aceite (versão, data e SHA-256 da foto) e usa o id desse registro como `provenance_id`. Devolve o pedido e um token aleatório também em cookie `HttpOnly`, `SameSite=Lax`, `Secure` configurável. Guarde só o hash do token.
- `GET /orders/{id}`, `GET /orders/{id}/result`, `POST /orders/{id}/retry` (só em `failed`, no máximo 2), `DELETE /orders/{id}` (apaga foto, resultado e texto). Todas exigem o token, por cookie ou `Authorization: Bearer`; token errado e pedido inexistente respondem o mesmo 404.

## Processamento
- Uma thread de trabalho por processo consome os pedidos `queued` do SQLite, um por vez. Na inicialização, pedido preso em `processing` vira `failed`, sem nova geração automática, para não gastar GPU duas vezes.
- Se o pedido for apagado durante a geração, o resultado é descartado.
- Limites: `VIRAL_MAX_DAILY_JOBS` (padrão 50, persistente no SQLite, conta também as novas tentativas) e no máximo 20 pedidos na fila. Acima disso, 429 com mensagem clara.
- Foto e resultado expiram em 24 h; a thread apaga os arquivos vencidos.
- `failure.code`: `generation_failed`, `interrupted`. Modelo, GPU, custo e mensagem interna nunca vão na resposta pública; vão para o `report` gravado no SQLite.

## Testes e verificação
Sem rede e sem GPU, com `TestClient` e pasta temporária. Cubra: caminho completo até `ready`; rotação e remoção de EXIF; arquivo falso com extensão de imagem; token errado; idempotência; limite diário; moderação; exclusão durante a geração; reinício com pedido preso; nenhuma informação interna na resposta.
Rode `uv run pytest -q` e depois suba a API de verdade com `VIRAL_ENGINE=fake uv run uvicorn api.main:app`, faça um pedido completo por HTTP e encerre só o processo que você iniciou.

É proibido usar `VIRAL_ENGINE=modal`, `--execute` ou qualquer comando `modal`. Confira a documentação oficial do FastAPI quando tiver dúvida. Código simples e direto.

Relatório (até 200 palavras): arquivos, saída real dos testes, resultado do pedido por HTTP, diferenças em relação ao contrato do frontend e o que não conseguiu confirmar.
