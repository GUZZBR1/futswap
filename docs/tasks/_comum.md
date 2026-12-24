# Regras comuns de implementação

O projeto conecta modelos abertos pré-treinados em GPU serverless (Modal) para gerar fotos e vídeos personalizados de futebol.

- Leia antes `harness/contracts.py`. É o contrato fixo: não altere; se ele impedir algo, relate.
- Edite só os arquivos da sua tarefa. Outros agentes trabalham em paralelo. Não toque em `pyproject.toml`. Não faça commit.
- Confira APIs, parâmetros e licenças na documentação oficial, não de memória. O que não conseguir confirmar vai no relatório; nunca invente.
- É proibido rodar `modal run`, `modal deploy` ou `modal serve`, baixar pesos ou gastar créditos, mesmo que exista login no Modal.
- Não use InsightFace, antelopev2, buffalo, inswapper, CodeFormer nem NLFPose: são não comerciais.
- Código simples e direto, sem camadas extras.

## Requisitos de todo worker
- App `viral-<kind>`, classe `Worker`, método `generate`: recebe `WorkerRequest.model_dump()` e devolve `WorkerResponse.model_dump()`.
- Pesos em um Volume do Modal, baixados por função separada.
- Revisão do Hugging Face e commit git fixados por hash real, consultado na API.
- Escala a zero, `max_containers=1`, timeout definido, `scaledown_window` curto, sem retries.
- Tempos do contrato e pico de VRAM medidos. `cold_start` verdadeiro só na primeira chamada do contêiner.
- Exceção de geração vira status `error` com a mensagem.
- Dependências pesadas importadas só dentro do contêiner.
- Testes sem rede e sem GPU.

## Relatório final (até 200 palavras)
Arquivos feitos, saída real dos testes, licença de cada peso com URL, GPU escolhida e por quê, e o que não conseguiu confirmar.
