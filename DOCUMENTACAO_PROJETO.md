# Guia de navegação do projeto

Este documento explica onde cada responsabilidade está implementada no **Sistema de Pedidos**. Use-o como um mapa rápido antes de alterar o código.

## 1. Visão geral

O projeto possui duas aplicações:

```text
sistema-pedidos/
├── apidjango/       # Backend: API REST, regras de negócio e banco
├── frontapidjango/  # Frontend: telas Angular
├── compose.yaml     # Executa backend e frontend juntos
└── README.md        # Instalação e comandos principais
```

O fluxo normal é:

```text
Tela Angular
  -> serviço em frontapidjango/src/app/api/
  -> proxy /api
  -> rota principal em apidjango/pedidosis/urls.py
  -> rota do recurso em cliente/, produto/ ou pedido/
  -> view
  -> serializer (validação e JSON)
  -> service/repository (operação e regra de negócio)
  -> model
  -> SQLite
```

## 2. Se eu quiser alterar...

| Quero alterar... | Começo por... |
|---|---|
| Uma tela, formulário ou texto visual | O `.html` e o `.ts` da pasta da tela em `frontapidjango/src/app/` |
| Estilos da aplicação inteira | [`frontapidjango/src/styles.css`](frontapidjango/src/styles.css) |
| Estilos do layout principal | [`frontapidjango/src/app/app.css`](frontapidjango/src/app/app.css) |
| Qual tela abre em cada URL | [`frontapidjango/src/app/app.routes.ts`](frontapidjango/src/app/app.routes.ts) |
| Os campos enviados/recebidos no frontend | [`frontapidjango/src/app/models.ts`](frontapidjango/src/app/models.ts) |
| Uma chamada HTTP do frontend | O serviço correspondente em [`frontapidjango/src/app/api/`](frontapidjango/src/app/api/) |
| O endereço base ou tradução de erros HTTP | [`frontapidjango/src/app/api/http-api.ts`](frontapidjango/src/app/api/http-api.ts) |
| Uma URL/endereço da API | `urls.py` do recurso e depois [`apidjango/pedidosis/urls.py`](apidjango/pedidosis/urls.py) |
| Campos de clientes | [`apidjango/cliente/models.py`](apidjango/cliente/models.py) |
| Validação de clientes | [`apidjango/cliente/serializers.py`](apidjango/cliente/serializers.py) |
| Campos e tipos de produtos | [`apidjango/produto/models.py`](apidjango/produto/models.py) |
| Regras de produto físico/digital | [`apidjango/produto/validators.py`](apidjango/produto/validators.py) |
| Campos, status e relacionamentos de pedidos | [`apidjango/pedido/models.py`](apidjango/pedido/models.py) |
| Criação, pagamento, cancelamento ou estoque | [`apidjango/pedido/services.py`](apidjango/pedido/services.py) |
| Descontos comerciais | [`apidjango/pedido/discounts.py`](apidjango/pedido/discounts.py) |
| Formas de pagamento | [`apidjango/pedido/payments.py`](apidjango/pedido/payments.py) |
| Formato/validação dos dados da API | `serializers.py` do recurso |
| Configuração do Django, banco ou CORS | [`apidjango/pedidosis/settings.py`](apidjango/pedidosis/settings.py) |
| Banco após mudar um model | Criar migration em `migrations/` com `manage.py makemigrations` |
| Execução com Docker | [`compose.yaml`](compose.yaml) e os dois `Dockerfile` |
| Testes do backend | `tests.py` dentro de `cliente`, `produto` ou `pedido` |
| Testes do frontend | Arquivos `*.spec.ts` dentro de `frontapidjango/src/` |

## 3. Backend Django (`apidjango/`)

### 3.1 Configuração do projeto

- [`manage.py`](apidjango/manage.py): ponto de entrada dos comandos Django (`runserver`, `test`, `migrate`).
- [`pedidosis/settings.py`](apidjango/pedidosis/settings.py): apps instalados, banco SQLite, CORS, hosts, arquivos estáticos e configurações gerais.
- [`pedidosis/urls.py`](apidjango/pedidosis/urls.py): registra o prefixo de cada recurso:
  - `/produto/`
  - `/cliente/`
  - `/pedido/`
  - `/admin/`
- [`pedidosis/asgi.py`](apidjango/pedidosis/asgi.py) e [`pedidosis/wsgi.py`](apidjango/pedidosis/wsgi.py): pontos de entrada para servidores ASGI/WSGI.
- [`db.sqlite3`](apidjango/db.sqlite3): banco local usado fora do Docker. No Docker, o caminho pode ser substituído pela variável `DB_NAME`.
- [`requirements.txt`](apidjango/requirements.txt): dependências Python.

### 3.2 Estrutura repetida dos recursos

Cada domínio segue, em geral, esta divisão:

1. `models.py`: tabelas, campos, relacionamentos e enums.
2. `serializers.py`: valida entrada e converte models para JSON.
3. `views.py`: recebe HTTP, chama serializer/service e devolve status/resposta.
4. `urls.py`: liga URLs às views.
5. `services.py`: concentra operações de domínio e acesso por repository.
6. `admin.py`: registro do model no painel Django, quando necessário.
7. `tests.py`: testes do comportamento do recurso.
8. `migrations/`: histórico das alterações de banco. Não edite migrations antigas; gere uma nova.

### 3.3 Clientes (`apidjango/cliente/`)

- [`models.py`](apidjango/cliente/models.py): `Cliente`, com UUID, nome, CPF, email, telefone e tipo `COMUM`/`VIP`.
- [`serializers.py`](apidjango/cliente/serializers.py): exige nome e email não vazios.
- [`services.py`](apidjango/cliente/services.py): `ClienteRepository` e `ClienteService` para listar, buscar, criar, atualizar e excluir.
- [`views.py`](apidjango/cliente/views.py): CRUD e consulta de pedidos do cliente.
- [`urls.py`](apidjango/cliente/urls.py): endpoints sob `/cliente/`.

Para criar uma nova regra de validação de cliente, prefira o serializer. Para uma operação que altera dados ou envolve outra entidade, prefira o service.

### 3.4 Produtos (`apidjango/produto/`)

- [`models.py`](apidjango/produto/models.py): `Produto` e `TipoProduto` (`FISICO` ou `DIGITAL`).
- [`serializers.py`](apidjango/produto/serializers.py): valida nome, preço e delega regras específicas ao validator.
- [`validators.py`](apidjango/produto/validators.py):
  - físico exige `peso` e `estoque`, não aceita `tamanho_arquivo`;
  - digital exige `tamanho_arquivo`, não aceita `peso` nem `estoque`.
- [`services.py`](apidjango/produto/services.py): operações de persistência do produto.
- [`views.py`](apidjango/produto/views.py) e [`urls.py`](apidjango/produto/urls.py): CRUD sob `/produto/`.

Se um novo tipo de produto for criado, altere o enum do model, o validator correspondente, o serializer e os formulários do frontend.

### 3.5 Pedidos (`apidjango/pedido/`)

- [`models.py`](apidjango/pedido/models.py):
  - `Pedido`: cliente, status, pagamento e produtos;
  - `PedidoProduto`: tabela intermediária com produto e quantidade;
  - propriedades `valor_total` e `valor_com_desconto`.
- [`serializers.py`](apidjango/pedido/serializers.py): aceita criação com `itens` ou com o formato legado `produto` + `quantidade`; impede mudar cliente, produto ou quantidade depois da criação.
- [`services.py`](apidjango/pedido/services.py): é o principal ponto das regras:
  - cria pedido dentro de transação;
  - soma itens repetidos;
  - trava/valida estoque e baixa estoque físico;
  - paga e atualiza status/valor;
  - cancela e devolve estoque;
  - impede alterações indevidas e exclusão de pedidos pagos/cancelados.
- [`discounts.py`](apidjango/pedido/discounts.py): escolhe o maior desconto entre VIP (10%) e compra a partir de R$ 500 (5%).
- [`payments.py`](apidjango/pedido/payments.py): estratégias PIX (-5%), cartão (+3%) e boleto (sem ajuste). Para adicionar uma forma, crie uma estratégia e registre-a em `PaymentFactory`.
- [`views.py`](apidjango/pedido/views.py) e [`urls.py`](apidjango/pedido/urls.py): CRUD, pagamento e cancelamento sob `/pedido/`.

Regra importante: status `PAGO` e `CANCELADO` deve ser alterado pelos endpoints próprios, não por atualização genérica.

### 3.6 API: onde encontrar cada rota

As rotas completas, parâmetros, exemplos e formatos de erro da API consumida pelo Angular estão em [`API_ROUTES.md`](API_ROUTES.md). O resumo é:

| Recurso | Lista | Cria | Consulta por ID | Atualiza | Exclui | Ações |
|---|---|---|---|---|---|---|
| Cliente | `GET /cliente/` | `POST /cliente/create/` | `GET /cliente/<id>/` | `PUT /cliente/<id>/update/` | `DELETE /cliente/<id>/delete/` | `GET /cliente/<id>/pedidos/` |
| Produto | `GET /produto/` | `POST /produto/create/` | `GET /produto/<id>/` | `PUT /produto/<id>/update/` | `DELETE /produto/<id>/delete/` | — |
| Pedido | `GET /pedido/` | `POST /pedido/create/` | `GET /pedido/<id>/` | `PUT /pedido/<id>/update/` | `DELETE /pedido/<id>/delete/` | `POST /pagar/`, `POST /cancelar/` |

O prefixo `/api` usado pelo frontend é removido pelo proxy. Portanto, no navegador o frontend chama `/api/produto/`, mas o Django recebe `/produto/`.

## 4. Frontend Angular (`frontapidjango/`)

### 4.1 Arquivos de entrada e configuração

- [`src/main.ts`](frontapidjango/src/main.ts): inicializa o Angular.
- [`src/index.html`](frontapidjango/src/index.html): documento HTML base.
- [`src/app/app.ts`](frontapidjango/src/app/app.ts), [`app.html`](frontapidjango/src/app/app.html) e [`app.css`](frontapidjango/src/app/app.css): layout principal, menu e área das páginas.
- [`src/app/app.config.ts`](frontapidjango/src/app/app.config.ts): providers do router, HTTP, configuração da API e tratamento de erros.
- [`src/app/app.routes.ts`](frontapidjango/src/app/app.routes.ts): rotas das telas.
- [`src/app/models.ts`](frontapidjango/src/app/models.ts): interfaces `Produto`, `Cliente`, `Pedido` e `PedidoItem`.

### 4.2 Serviços de API

Todos ficam em [`src/app/api/`](frontapidjango/src/app/api/):

- [`product-api.ts`](frontapidjango/src/app/api/product-api.ts): CRUD de produtos.
- [`client-api.ts`](frontapidjango/src/app/api/client-api.ts): CRUD de clientes e pedidos do cliente.
- [`order-api.ts`](frontapidjango/src/app/api/order-api.ts): CRUD, pagamento e cancelamento de pedidos.
- [`http-api.ts`](frontapidjango/src/app/api/http-api.ts): prefixo `/api` e conversão de erros para mensagens amigáveis.

Uma tela não deve montar URLs HTTP diretamente; altere ou adicione o método no serviço correspondente.

### 4.3 Telas

Cada tela normalmente tem um `.ts` (estado e chamadas), um `.html` (estrutura visual) e, quando necessário, estilos:

- `products/`: catálogo, cadastro e listagem de produtos.
- `product-detail/`: detalhes, edição, exclusão e criação de pedido a partir de um produto.
- `clients/`: cadastro, listagem, exclusão e pedidos associados a um cliente.
- `orders/`: criação e listagem de pedidos, inclusive múltiplos itens.
- `order-detail/`: detalhes do pedido e resolução dos IDs para nomes de cliente/produto.
- `payment/`: seleção da forma de pagamento e confirmação.

Para mudar um texto, campo ou botão, comece pelo HTML da tela. Para mudar o que acontece ao clicar, altere o `.ts` da mesma pasta e, se a chamada da API mudar, o serviço em `api/`.

### 4.4 Proxy e execução

- [`proxy.conf.json`](frontapidjango/proxy.conf.json): desenvolvimento local; `/api` aponta para `127.0.0.1:8000`.
- [`proxy.docker.json`](frontapidjango/proxy.docker.json): Docker; `/api` aponta para o serviço `backend:8000`.
- [`angular.json`](frontapidjango/angular.json): build, servidor e testes Angular.
- [`package.json`](frontapidjango/package.json): scripts e dependências.

## 5. Docker e ambiente

- [`compose.yaml`](compose.yaml): inicia `backend` na porta `8000` e `frontend` na porta `4200`; executa migrations e espera o healthcheck do backend antes de iniciar o frontend.
- [`apidjango/Dockerfile`](apidjango/Dockerfile): imagem Python, dependências, arquivos estáticos e servidor Django.
- [`frontapidjango/Dockerfile`](frontapidjango/Dockerfile): imagem Node, `npm ci` e servidor Angular com proxy Docker.

Para alterar portas, nomes dos serviços, variáveis de ambiente ou volumes, comece pelo `compose.yaml` e confira os dois Dockerfiles.

## 6. Banco e migrations

Quando um model for alterado:

```powershell
cd apidjango
python manage.py makemigrations
python manage.py migrate
```

Não altere manualmente `db.sqlite3` para implementar regra de negócio. Os models e migrations são a fonte do esquema; os services são a fonte das operações de negócio.

## 7. Testes e validação

Backend:

```powershell
cd apidjango
python manage.py test cliente
python manage.py test produto
python manage.py test pedido
```

Frontend:

```powershell
cd frontapidjango
npm test -- --watch=false
npm run build
```

Ao alterar uma regra:

1. atualize o teste do domínio correspondente;
2. valide o serializer se a entrada/saída mudou;
3. valide o service se a regra envolve estoque, status, descontos ou pagamento;
4. valide o serviço e a tela Angular se o contrato HTTP mudou.

## 8. Pastas geradas ou de dependências

Não edite diretamente:

- `apidjango/venv/`: ambiente virtual Python;
- `frontapidjango/node_modules/`: dependências instaladas pelo npm;
- `frontapidjango/.angular/`: cache do Angular;
- `frontapidjango/dist/`: saída gerada de build;
- arquivos `.pyc` e outros caches.

Para mudar o comportamento do projeto, edite o código-fonte em `apidjango/` ou `frontapidjango/src/` e gere novamente os artefatos.

