# API consumida pelo Angular

Este documento descreve as rotas chamadas pelos serviços Angular em
`frontapidjango/src/app/api/`. O prefixo `/api` é usado pelo navegador e removido
pelo proxy de desenvolvimento antes de a requisição chegar ao Django.

| Ambiente | URL chamada pelo Angular | Destino Django |
|---|---|---|
| Desenvolvimento local | `http://localhost:4200/api` | `http://127.0.0.1:8000` |
| Docker Compose | `http://localhost:4200/api` | Serviço `backend:8000` |

Os exemplos abaixo usam o endereço do navegador, por exemplo
`GET /api/produto/`. O Django recebe o mesmo caminho sem `/api`, como
`/produto/`. Os corpos das requisições com dados são JSON (`Content-Type:
application/json`).

Estão documentadas as 18 operações declaradas pelos serviços Angular. As rotas
`PUT` de atualização de cliente e pedido estão disponíveis nesses serviços, mas
atualmente não são chamadas pelas telas; as outras 16 operações têm chamadas
nas telas. O painel `/admin/` não faz parte da API consumida pela interface.

## Formato de erros e convenções

- UUIDs são enviados como strings; valores monetários são strings decimais com
  duas casas.
- Erros de validação do Django REST Framework normalmente têm o formato
  `{"campo": ["mensagem"]}`. Erros gerais de validação usam
  `{"non_field_errors": ["mensagem"]}`.
- Regras de negócio capturadas pelas views usam `{"error": "mensagem"}`.
- Erros de paginação e de método HTTP usam `{"detail": "mensagem"}`.
- Respostas `204 No Content` não têm corpo.
- Nas consultas por ID, um recurso inexistente retorna `404 Not Found` sem
  conteúdo. Um método HTTP não permitido retorna `405 Method Not Allowed`.

## Produtos

Campos da representação de produto:

| Campo | Tipo | Obrigatório na criação | Somente leitura |
|---|---|---:|---:|
| `id` | UUID | Gerado pelo servidor | Sim |
| `nome` | string | Sim | Não |
| `preco` | decimal como string | Sim | Não |
| `tipo` | string: `FISICO` ou `DIGITAL` | Sim | Não |
| `peso` | decimal como string ou `null` | Para produto físico | Não |
| `estoque` | inteiro ou `null` | Para produto físico | Não |
| `tamanho_arquivo` | inteiro ou `null` | Para produto digital | Não |

O preço não pode ser negativo. Peso e tamanho de arquivo devem ser maiores que
zero. Estoque físico pode ser zero. Produto físico não aceita `tamanho_arquivo`;
produto digital não aceita `peso` nem `estoque`.

### Listar produtos

**Método e endereço:** `GET /api/produto/`

**Parâmetros de pesquisa:** `nome` (opcional), busca parcial sem diferenciar
maiúsculas de minúsculas. Não há paginação.

**Requisição:** `GET /api/produto/?nome=livro`

**Resposta `200 OK`:**

```json
[
  {
    "id": "8e437426-fb1b-4b79-b9a6-c3abca0b9301",
    "nome": "Livro de Python",
    "preco": "89.90",
    "tipo": "FISICO",
    "estoque": 10,
    "tamanho_arquivo": null,
    "peso": "0.50"
  }
]
```

### Consultar produto

**Método e endereço:** `GET /api/produto/<uuid:id>/`

**Parâmetro de caminho:** `id` (UUID do produto).

**Requisição:** `GET /api/produto/8e437426-fb1b-4b79-b9a6-c3abca0b9301/`

**Resposta `200 OK`:** um objeto de produto com os mesmos campos da listagem.
**Erro:** `404 Not Found` se o produto não existir.

### Criar produto

**Método e endereço:** `POST /api/produto/create/`

**Campos:** `nome`, `preco` e `tipo` são obrigatórios. Para `FISICO`, também são
obrigatórios `peso` e `estoque`; para `DIGITAL`, `tamanho_arquivo` é obrigatório.
`id` é gerado pelo servidor e não deve ser enviado.

**Exemplo de requisição (produto físico):**

```json
{
  "nome": "Livro de Python",
  "preco": "89.90",
  "tipo": "FISICO",
  "peso": "0.50",
  "estoque": 10
}
```

**Resposta `201 Created`:**

```json
{
  "id": "8e437426-fb1b-4b79-b9a6-c3abca0b9301",
  "nome": "Livro de Python",
  "preco": "89.90",
  "tipo": "FISICO",
  "estoque": 10,
  "tamanho_arquivo": null,
  "peso": "0.50"
}
```

**Erro `400 Bad Request`:** campos ausentes, formato inválido ou regras do tipo
de produto violadas. Exemplo:

```json
{
  "peso": ["Este campo é obrigatório."],
  "estoque": ["Este campo é obrigatório."]
}
```

### Atualizar produto

**Método e endereço:** `PUT /api/produto/<uuid:id>/update/`

**Parâmetro de caminho:** `id` (UUID do produto).
**Corpo:** atualização parcial; envie um ou mais campos editáveis da
representação. `id` é somente leitura.

**Requisição:**

```json
{
  "preco": "99.90",
  "estoque": 15
}
```

**Resposta `200 OK`:** objeto atualizado, no mesmo formato da resposta de
criação; por exemplo, após a requisição acima:

```json
{
  "id": "8e437426-fb1b-4b79-b9a6-c3abca0b9301",
  "nome": "Livro de Python",
  "preco": "99.90",
  "tipo": "FISICO",
  "estoque": 15,
  "tamanho_arquivo": null,
  "peso": "0.50"
}
```
**Erros:** `400 Bad Request` para corpo vazio ou dados inválidos; `404 Not Found`
se o produto não existir.

Corpo vazio:

```json
{
  "error": "Nenhum dado fornecido para atualização."
}
```

### Excluir produto

**Método e endereço:** `DELETE /api/produto/<uuid:id>/delete/`

**Parâmetro de caminho:** `id` (UUID do produto). Não há corpo de requisição.

**Resposta `204 No Content`:** sem corpo.
**Erro:** `404 Not Found` se o produto não existir.

Excluir um produto não apaga os itens históricos dos pedidos. Na resposta do
pedido, `itens[].produto` passa a ser `null`; `nome_produto` e `preco_unitario`
permanecem registrados.

## Clientes

Campos da representação de cliente:

| Campo | Tipo | Obrigatório na criação | Somente leitura |
|---|---|---:|---:|
| `id` | UUID | Gerado pelo servidor | Sim |
| `nome` | string, até 100 caracteres | Sim, não vazio | Não |
| `cpf` | string, até 11 caracteres | Não | Não |
| `email` | string de e-mail, até 100 caracteres | Sim, não vazio | Não |
| `telefone` | string, até 20 caracteres | Não | Não |
| `tipo` | `COMUM` ou `VIP` | Não; padrão `COMUM` | Não |

### Listar clientes

**Método e endereço:** `GET /api/cliente/`

**Parâmetros de pesquisa:** `nome` (opcional), busca parcial sem diferenciar
maiúsculas de minúsculas. Não há paginação.

**Requisição:** `GET /api/cliente/?nome=maria`

**Resposta `200 OK`:**

```json
[
  {
    "id": "a9ef67f0-2ac5-4e16-ad3b-dc966be8149c",
    "nome": "Maria Silva",
    "cpf": "12345678901",
    "email": "maria@example.com",
    "telefone": "11999999999",
    "tipo": "VIP"
  }
]
```

### Consultar cliente

**Método e endereço:** `GET /api/cliente/<uuid:id>/`

**Parâmetro de caminho:** `id` (UUID do cliente).

**Requisição:** `GET /api/cliente/a9ef67f0-2ac5-4e16-ad3b-dc966be8149c/`

**Resposta `200 OK`:** um objeto de cliente com os mesmos campos da listagem.
**Erro:** `404 Not Found` se o cliente não existir.

### Listar pedidos do cliente

**Método e endereço:** `GET /api/cliente/<uuid:id>/pedidos/`

**Parâmetro de caminho:** `id` (UUID do cliente). Não há parâmetros de pesquisa
nem paginação.

**Requisição:** `GET /api/cliente/a9ef67f0-2ac5-4e16-ad3b-dc966be8149c/pedidos/`

**Resposta `200 OK`:** array de pedidos, usando a representação descrita em
[Pedidos](#pedidos). Se não houver pedidos, retorna `[]`.
**Erro:** `404 Not Found` se o cliente não existir.

### Criar cliente

**Método e endereço:** `POST /api/cliente/create/`

**Campos obrigatórios:** `nome` e `email`. `cpf`, `telefone` e `tipo` são
opcionais; `tipo` assume `COMUM` quando omitido. `id` é gerado pelo servidor.

**Requisição:**

```json
{
  "nome": "Maria Silva",
  "cpf": "12345678901",
  "email": "maria@example.com",
  "telefone": "11999999999",
  "tipo": "VIP"
}
```

**Resposta `201 Created`:**

```json
{
  "id": "a9ef67f0-2ac5-4e16-ad3b-dc966be8149c",
  "nome": "Maria Silva",
  "cpf": "12345678901",
  "email": "maria@example.com",
  "telefone": "11999999999",
  "tipo": "VIP"
}
```

**Erro `400 Bad Request`:** campo obrigatório ausente ou dado inválido. Exemplo:

```json
{
  "email": ["Enter a valid email address."]
}
```

### Atualizar cliente

**Método e endereço:** `PUT /api/cliente/<uuid:id>/update/`

**Parâmetro de caminho:** `id` (UUID do cliente).
**Corpo:** atualização parcial; envie um ou mais campos editáveis. `id` é somente
leitura.

**Requisição:**

```json
{
  "nome": "Maria Santos",
  "tipo": "COMUM"
}
```

**Resposta `200 OK`:** objeto atualizado, no mesmo formato da resposta de
criação; por exemplo, após a requisição acima:

```json
{
  "id": "a9ef67f0-2ac5-4e16-ad3b-dc966be8149c",
  "nome": "Maria Santos",
  "cpf": "12345678901",
  "email": "maria@example.com",
  "telefone": "11999999999",
  "tipo": "COMUM"
}
```
**Erros:** `400 Bad Request` para corpo vazio ou dados inválidos; `404 Not Found`
se o cliente não existir.

Corpo vazio:

```json
{
  "error": "Nenhum dado fornecido para atualização."
}
```

### Excluir cliente

**Método e endereço:** `DELETE /api/cliente/<uuid:id>/delete/`

**Parâmetro de caminho:** `id` (UUID do cliente). Não há corpo de requisição.

**Resposta `204 No Content`:** sem corpo.
**Erro:** `404 Not Found` se o cliente não existir.

A exclusão do cliente também exclui os pedidos associados, devido ao
relacionamento em cascata.

## Pedidos

Campos devolvidos pelo serializer do pedido:

| Campo | Tipo | Entrada/saída |
|---|---|---|
| `id` | UUID | Somente leitura; gerado pelo servidor |
| `cliente` | UUID | Entrada na criação; não pode ser alterado |
| `status` | `CRIADO`, `PAGO` ou `CANCELADO` | Entrada opcional na criação; atualizações não podem definir `PAGO` ou `CANCELADO` |
| `produtos` | array de UUIDs | Somente leitura |
| `itens` | array de itens | Entrada na criação; não pode ser alterado depois |
| `valor_total` | decimal como string | Somente leitura; total calculado a partir dos preços históricos |
| `status_pagamento` | `PENDENTE`, `PAGO` ou `CANCELADO` | POST de criação ignora; gravável no PUT |
| `forma_pagamento` | `PIX`, `CARTAO_CREDITO`, `BOLETO` ou `null` | POST de criação ignora; gravável no PUT |
| `valor_pago` | decimal como string | POST de criação ignora; gravável no PUT |

Cada item de resposta contém:

| Campo | Tipo | Entrada/saída |
|---|---|---|
| `produto` | UUID ou `null` | UUID na criação; pode ser `null` após exclusão do produto |
| `quantidade` | inteiro maior que zero | Obrigatório na criação; não pode ser alterado |
| `nome_produto` | string | Somente leitura; snapshot salvo no pedido |
| `preco_unitario` | decimal como string | Somente leitura; snapshot salvo no pedido |

O serializer **não retorna** `percentual_desconto_comercial`,
`valor_desconto_comercial`, `valor_com_desconto`, `ajuste_pagamento` nem
`valor_final`. Esses campos de cálculo não devem ser incluídos nos exemplos de
resposta da API.

### Listar pedidos

**Método e endereço:** `GET /api/pedido/`

**Parâmetros de pesquisa e paginação:**

| Parâmetro | Tipo | Obrigatório | Descrição |
|---|---|---:|---|
| `cliente` | UUID | Não | Filtra pelo cliente |
| `status` | string | Não | `CRIADO`, `PAGO` ou `CANCELADO` |
| `page` | inteiro | Não | Página iniciando em 1; padrão 1 |

Os filtros são aplicados antes da paginação. Cada página contém até 10 pedidos,
ordenados pelo UUID. Não existe parâmetro `page_size`.

**Requisição:** `GET /api/pedido/?cliente=a9ef67f0-2ac5-4e16-ad3b-dc966be8149c&status=CRIADO&page=2`

**Resposta `200 OK`:**

```json
{
  "count": 11,
  "next": null,
  "previous": "http://127.0.0.1:8000/pedido/?cliente=a9ef67f0-2ac5-4e16-ad3b-dc966be8149c&status=CRIADO&page=1",
  "results": [
    {
      "id": "4b9e8ef5-a8d5-4478-8b7e-bc7ca58a4d60",
      "cliente": "a9ef67f0-2ac5-4e16-ad3b-dc966be8149c",
      "status": "CRIADO",
      "produtos": ["8e437426-fb1b-4b79-b9a6-c3abca0b9301"],
      "itens": [
        {
          "produto": "8e437426-fb1b-4b79-b9a6-c3abca0b9301",
          "quantidade": 2,
          "nome_produto": "Livro de Python",
          "preco_unitario": "89.90"
        }
      ],
      "valor_total": "179.80",
      "status_pagamento": "PENDENTE",
      "forma_pagamento": null,
      "valor_pago": "0.00"
    }
  ]
}
```

`count` é a quantidade total após os filtros; `next` e `previous` são URLs das
páginas adjacentes ou `null`; `results` contém a página atual.
**Erro de paginação:** `404 Not Found` com `{"detail": "Invalid page."}` para
uma página inválida.

### Consultar pedido

**Método e endereço:** `GET /api/pedido/<uuid:id>/`

**Parâmetro de caminho:** `id` (UUID do pedido).

**Requisição:** `GET /api/pedido/4b9e8ef5-a8d5-4478-8b7e-bc7ca58a4d60/`

**Resposta `200 OK`:** um objeto de pedido com os mesmos campos de cada elemento
de `results` na listagem.
**Erro:** `404 Not Found` se o pedido não existir.

### Criar pedido

**Método e endereço:** `POST /api/pedido/create/`

**Campos obrigatórios:** `cliente` e uma das alternativas:

1. `itens`: array não vazio de objetos com `produto` (UUID existente) e
   `quantidade` (inteiro maior que zero); ou
2. o formato legado para um item: `produto` (UUID existente) e `quantidade`
   (inteiro maior que zero).

Não envie os dois formatos juntos. `status` é opcional e só pode ser `CRIADO`.
`id`, `produtos`, `valor_total`, `nome_produto` e `preco_unitario` são gerados
ou calculados e não são campos de entrada.

**Requisição:**

```json
{
  "cliente": "a9ef67f0-2ac5-4e16-ad3b-dc966be8149c",
  "itens": [
    {
      "produto": "8e437426-fb1b-4b79-b9a6-c3abca0b9301",
      "quantidade": 2
    }
  ]
}
```

**Resposta `201 Created`:** objeto de pedido no formato da listagem/consulta,
com `itens`, snapshots de nome e preço, total e estados iniciais `status:
"CRIADO"` e `status_pagamento: "PENDENTE"`.

**Erros `400 Bad Request`:** validação de campos ou regra de negócio. Exemplos:

```json
{
  "non_field_errors": [
    "Informe itens ou os campos produto e quantidade."
  ]
}
```

```json
{
  "error": "Estoque insuficiente para o produto Livro de Python."
}
```

O pedido e a redução de estoque são atômicos: se algum item falhar, nenhum
pedido parcial é salvo. Produtos físicos exigem estoque suficiente; produtos
digitais não consomem estoque. Linhas repetidas para o mesmo produto são
consideradas em conjunto para validar o estoque.

### Atualizar pedido

**Método e endereço:** `PUT /api/pedido/<uuid:id>/update/`

**Parâmetro de caminho:** `id` (UUID do pedido).
**Corpo:** atualização parcial. `cliente`, `produto`, `quantidade` e `itens` não
podem ser alterados. `status` só pode ser `CRIADO`; use as rotas de pagamento e
cancelamento para as transições correspondentes.

**Requisição:**

```json
{
  "status": "CRIADO"
}
```

**Resposta `200 OK`:** objeto de pedido atualizado.
**Erros:** `400 Bad Request` para corpo vazio, campos imutáveis, status
inválido ou pedido pago/cancelado; `404 Not Found` se o pedido não existir.

Corpo vazio:

```json
{
  "error": "Nenhum dado fornecido para atualização."
}
```

Observação de implementação: o serializer também aceita
`status_pagamento`, `forma_pagamento` e `valor_pago` no `PUT`; esses campos são
gravados diretamente pela atualização, mas não são somente leitura no contrato
atual. Para registrar pagamento pelo fluxo da aplicação, use
`POST /api/pedido/<uuid:id>/pagar/`.

### Excluir pedido

**Método e endereço:** `DELETE /api/pedido/<uuid:id>/delete/`

**Parâmetro de caminho:** `id` (UUID do pedido). Não há corpo de requisição.

**Resposta `204 No Content`:** sem corpo.
**Erros:** `400 Bad Request` se o pedido estiver pago ou cancelado;
`404 Not Found` se o pedido não existir.

Ao excluir um pedido ainda não pago/cancelado, o estoque de produtos físicos
associados é devolvido.

### Pagar pedido

**Método e endereço:** `POST /api/pedido/<uuid:id>/pagar/`

**Parâmetro de caminho:** `id` (UUID do pedido).
**Campo obrigatório:** `forma_pagamento`: `PIX`, `CARTAO_CREDITO` ou `BOLETO`.
O Angular envia um objeto JSON, não um corpo vazio.

**Requisição:**

```json
{
  "forma_pagamento": "PIX"
}
```

**Resposta `200 OK`:** objeto de pedido completo. Abaixo, `valor_pago` mostra o
total após o ajuste de pagamento; os demais campos seguem o formato da consulta:

```json
{
  "id": "4b9e8ef5-a8d5-4478-8b7e-bc7ca58a4d60",
  "cliente": "a9ef67f0-2ac5-4e16-ad3b-dc966be8149c",
  "status": "PAGO",
  "produtos": ["8e437426-fb1b-4b79-b9a6-c3abca0b9301"],
  "itens": [
    {
      "produto": "8e437426-fb1b-4b79-b9a6-c3abca0b9301",
      "quantidade": 2,
      "nome_produto": "Livro de Python",
      "preco_unitario": "89.90"
    }
  ],
  "valor_total": "179.80",
  "status_pagamento": "PAGO",
  "forma_pagamento": "PIX",
  "valor_pago": "153.73"
}
```

O valor pago aplica o ajuste sobre o valor com desconto comercial: cliente VIP
recebe 10% de desconto; compras de pelo menos R$ 500 recebem 5%; aplica-se o
maior desconto comercial. Depois, PIX reduz 5%, cartão de crédito acrescenta
3% e boleto não altera o valor. Neste exemplo, o cliente VIP paga
`179.80 * 0.90 * 0.95 = 153.73`. O serializer não expõe separadamente o
desconto ou o ajuste.

**Erros:** `400 Bad Request` para forma ausente/inválida, pedido sem itens,
cancelado ou já pago; `404 Not Found` se o pedido não existir. Exemplos:

```json
{
  "forma_pagamento": "Este campo é obrigatório."
}
```

```json
{
  "error": "Forma de pagamento inválida."
}
```

### Cancelar pedido

**Método e endereço:** `POST /api/pedido/<uuid:id>/cancelar/`

**Parâmetro de caminho:** `id` (UUID do pedido).
**Corpo:** o Angular envia `{}`; não são necessários campos.

**Requisição:** `POST /api/pedido/4b9e8ef5-a8d5-4478-8b7e-bc7ca58a4d60/cancelar/`
com corpo `{}`.

**Resposta `200 OK`:** objeto de pedido completo, incluindo `itens` e os campos
de histórico; os estados passam a `status: "CANCELADO"` e
`status_pagamento: "CANCELADO"`. Exemplo:

```json
{
  "id": "4b9e8ef5-a8d5-4478-8b7e-bc7ca58a4d60",
  "cliente": "a9ef67f0-2ac5-4e16-ad3b-dc966be8149c",
  "status": "CANCELADO",
  "produtos": ["8e437426-fb1b-4b79-b9a6-c3abca0b9301"],
  "itens": [
    {
      "produto": "8e437426-fb1b-4b79-b9a6-c3abca0b9301",
      "quantidade": 2,
      "nome_produto": "Livro de Python",
      "preco_unitario": "89.90"
    }
  ],
  "valor_total": "179.80",
  "status_pagamento": "CANCELADO",
  "forma_pagamento": null,
  "valor_pago": "0.00"
}
```

**Erros:** `400 Bad Request` se já estiver cancelado ou pago; `404 Not Found`
se o pedido não existir. Exemplo:

```json
{
  "error": "Um pedido pago não pode ser cancelado."
}
```

Ao cancelar, o estoque de produtos físicos existentes é devolvido uma única vez.
