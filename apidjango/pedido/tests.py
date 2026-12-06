from django.test import TestCase
from rest_framework.test import APITestCase
from decimal import Decimal
from cliente.models import Cliente
from produto.models import Produto
from .models import Pedido
from .services import PedidoService
from .discounts import DescontoComercial
from .payments import PaymentFactory


class PedidoSearchTests(APITestCase):
    def test_filtra_pedidos_por_cliente_e_status(self):
        maria = Cliente.objects.create(nome='Maria', email='maria-filter@example.com')
        joao = Cliente.objects.create(nome='Joao', email='joao-filter@example.com')
        Pedido.objects.create(cliente=maria, status='CRIADO')
        Pedido.objects.create(cliente=maria, status='PAGO')
        Pedido.objects.create(cliente=joao, status='CRIADO')

        response = self.client.get('/pedido/', {
            'cliente': str(maria.id),
            'status': 'CRIADO',
        })

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data['results']), 1)
        self.assertEqual(response.data['results'][0]['cliente'], maria.id)
        self.assertEqual(response.data['results'][0]['status'], 'CRIADO')

    def test_filtra_pedidos_apenas_por_status(self):
        maria = Cliente.objects.create(nome='Maria', email='maria-status@example.com')
        Pedido.objects.create(cliente=maria, status='CRIADO')
        Pedido.objects.create(cliente=maria, status='CANCELADO')

        response = self.client.get('/pedido/', {'status': 'CANCELADO'})

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            [pedido['status'] for pedido in response.data['results']],
            ['CANCELADO'],
        )

    def test_pagina_lista_pedidos_com_metadados(self):
        cliente = Cliente.objects.create(
            nome='Maria',
            email='maria-pagination@example.com',
        )
        for _ in range(12):
            Pedido.objects.create(cliente=cliente)

        primeira_pagina = self.client.get('/pedido/')
        segunda_pagina = self.client.get('/pedido/', {'page': 2})

        self.assertEqual(primeira_pagina.status_code, 200)
        self.assertEqual(primeira_pagina.data['count'], 12)
        self.assertIsNone(primeira_pagina.data['previous'])
        self.assertIsNotNone(primeira_pagina.data['next'])
        self.assertEqual(len(primeira_pagina.data['results']), 10)

        self.assertEqual(segunda_pagina.status_code, 200)
        self.assertEqual(len(segunda_pagina.data['results']), 2)
        self.assertIsNotNone(segunda_pagina.data['previous'])
        self.assertIsNone(segunda_pagina.data['next'])

    def test_filtros_sao_aplicados_antes_da_paginacao(self):
        cliente = Cliente.objects.create(
            nome='Maria',
            email='maria-filter-pagination@example.com',
        )
        outro_cliente = Cliente.objects.create(
            nome='Joao',
            email='joao-filter-pagination@example.com',
        )
        for _ in range(11):
            Pedido.objects.create(cliente=cliente, status='CRIADO')
        Pedido.objects.create(cliente=cliente, status='PAGO')
        Pedido.objects.create(cliente=outro_cliente, status='CRIADO')

        response = self.client.get('/pedido/', {
            'cliente': str(cliente.id),
            'status': 'CRIADO',
            'page': 2,
        })

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['count'], 11)
        self.assertEqual(len(response.data['results']), 1)
        self.assertEqual(response.data['results'][0]['cliente'], cliente.id)
        self.assertEqual(response.data['results'][0]['status'], 'CRIADO')


class PedidoReviewAPITests(APITestCase):
    def setUp(self):
        self.produto = Produto.objects.create(
            nome='Produto revisado',
            preco='100.00',
            tipo='DIGITAL',
            tamanho_arquivo=100,
        )

    def test_revisao_calcula_desconto_comercial_e_ajuste_de_pagamento(self):
        casos = (
            ('COMUM', 'PIX', '0.0000', '0.00', '100.00', '-5.00', '95.00'),
            ('COMUM', 'CARTAO_CREDITO', '0.0000', '0.00', '100.00', '3.00', '103.00'),
            ('VIP', 'PIX', '0.1000', '10.00', '90.00', '-4.50', '85.50'),
            ('VIP', 'CARTAO_CREDITO', '0.1000', '10.00', '90.00', '2.70', '92.70'),
        )

        for indice, caso in enumerate(casos):
            tipo, forma, percentual, desconto, liquido, ajuste, final = caso
            cliente = Cliente.objects.create(
                nome=f'Cliente {indice}',
                email=f'revisao-{indice}@example.com',
                tipo=tipo,
            )
            response = self.client.post('/pedido/revisar/', {
                'cliente': str(cliente.id),
                'itens': [{'produto': str(self.produto.id), 'quantidade': 1}],
                'forma_pagamento': forma,
            }, format='json')

            self.assertEqual(response.status_code, 200)
            self.assertEqual(
                Decimal(str(response.data['percentual_desconto_comercial'])),
                Decimal(percentual),
            )
            self.assertEqual(str(response.data['valor_desconto_comercial']), desconto)
            self.assertEqual(str(response.data['valor_com_desconto']), liquido)
            self.assertEqual(str(response.data['ajuste_pagamento']), ajuste)
            self.assertEqual(str(response.data['valor_final']), final)
            self.assertEqual(
                str(response.data['itens'][0]['preco_unitario']),
                '100.00',
            )

    def test_pedido_confirmado_mantem_preco_apos_alterar_produto(self):
        cliente = Cliente.objects.create(
            nome='Cliente comum',
            email='snapshot@example.com',
        )
        response = self.client.post('/pedido/create/', {
            'cliente': str(cliente.id),
            'itens': [{'produto': str(self.produto.id), 'quantidade': 2}],
            'forma_pagamento': 'PIX',
        }, format='json')

        self.assertEqual(response.status_code, 201)
        pedido_id = response.data['id']
        self.produto.preco = Decimal('250.00')
        self.produto.save(update_fields=['preco'])

        detalhe = self.client.get(f'/pedido/{pedido_id}/')
        self.assertEqual(detalhe.status_code, 200)
        self.assertEqual(detalhe.data['itens'][0]['preco_unitario'], '100.00')
        self.assertEqual(
            detalhe.data['itens'][0]['valor_total'],
            Decimal('200.00'),
        )
        self.assertEqual(detalhe.data['valor_total'], '200.00')
        self.assertEqual(detalhe.data['valor_final'], '190.00')

        pagamento = self.client.post(
            f'/pedido/{pedido_id}/pagar/',
            {'forma_pagamento': 'PIX'},
            format='json',
        )
        self.assertEqual(pagamento.status_code, 200)
        self.assertEqual(pagamento.data['valor_pago'], '190.00')


class PedidoServiceTests(TestCase):
    def test_reduz_estoque_na_criacao_e_retorna_no_cancelamento(self):
        cliente = Cliente.objects.create(nome='Maria', email='estoque@example.com')
        produto = Produto.objects.create(
            nome='Livro',
            preco='10.00',
            tipo='FISICO',
            peso='1.00',
            estoque=5,
        )

        pedido = PedidoService().criar(
            cliente=cliente,
            produto=produto,
            quantidade=2,
        )
        produto.refresh_from_db()
        self.assertEqual(produto.estoque, 3)

        PedidoService().cancelar(pedido)
        produto.refresh_from_db()
        self.assertEqual(produto.estoque, 5)

    def test_cria_pedido_com_multiplos_produtos(self):
        cliente = Cliente.objects.create(nome='Maria', email='multi@example.com')
        livro = Produto.objects.create(
            nome='Livro',
            preco='10.00',
            tipo='FISICO',
            peso='1.00',
            estoque=5,
        )
        curso = Produto.objects.create(
            nome='Curso',
            preco='20.00',
            tipo='DIGITAL',
            tamanho_arquivo=100,
        )

        pedido = PedidoService().criar(
            cliente=cliente,
            itens=[
                {'produto': livro, 'quantidade': 2},
                {'produto': curso, 'quantidade': 1},
            ],
        )

        self.assertEqual(pedido.itens.count(), 2)
        self.assertEqual(pedido.valor_total, Decimal('40.00'))
        livro.refresh_from_db()
        self.assertEqual(livro.estoque, 3)

    def test_nao_cria_pedido_sem_estoque_suficiente(self):
        cliente = Cliente.objects.create(nome='Maria', email='semestoque@example.com')
        produto = Produto.objects.create(
            nome='Livro',
            preco='10.00',
            tipo='FISICO',
            peso='1.00',
            estoque=1,
        )

        with self.assertRaises(ValueError):
            PedidoService().criar(
                cliente=cliente,
                produto=produto,
                quantidade=2,
            )

    def test_cria_pedido_com_item(self):
        cliente = Cliente.objects.create(nome='Maria', email='maria@example.com')
        produto = Produto.objects.create(
            nome='Livro',
            preco='10.00',
            tipo='FISICO',
            peso='1.00',
            estoque=2,
        )

        pedido = PedidoService().criar(
            cliente=cliente,
            produto=produto,
            quantidade=2,
        )

        self.assertEqual(pedido.itens.count(), 1)
        self.assertEqual(pedido.valor_total, 20)

    def test_cliente_vip_recebe_maior_desconto_comercial(self):
        cliente = Cliente.objects.create(
            nome='Maria VIP',
            email='vip@example.com',
            tipo='VIP',
        )
        produto = Produto.objects.create(
            nome='Produto caro',
            preco='600.00',
            tipo='FISICO',
            peso='1.00',
            estoque=1,
        )
        pedido = PedidoService().criar(
            cliente=cliente,
            produto=produto,
            quantidade=1,
        )

        self.assertEqual(DescontoComercial.maior_desconto(pedido), Decimal('0.10'))
        self.assertEqual(pedido.valor_com_desconto, Decimal('540.00'))

    def test_pix_aplica_desconto_apos_desconto_comercial(self):
        cliente = Cliente.objects.create(
            nome='Maria',
            email='maria2@example.com',
        )
        produto = Produto.objects.create(
            nome='Produto',
            preco='600.00',
            tipo='FISICO',
            peso='1.00',
            estoque=1,
        )
        pedido = PedidoService().criar(
            cliente=cliente,
            produto=produto,
            quantidade=1,
        )
        valor = PaymentFactory.calcular('PIX', pedido.valor_com_desconto)

        self.assertEqual(valor, Decimal('541.50'))

    def test_cartao_aplica_acrescimo_de_tres_porcento(self):
        valor = PaymentFactory.calcular('CARTAO_CREDITO', Decimal('100.00'))
        self.assertEqual(valor, Decimal('103.00'))

    def test_pagar_cartao_registra_valor_pago_com_acrescimo(self):
        cliente = Cliente.objects.create(nome='Maria', email='cartao@example.com')
        produto = Produto.objects.create(
            nome='Produto',
            preco='100.00',
            tipo='FISICO',
            peso='1.00',
            estoque=1,
        )
        pedido = PedidoService().criar(
            cliente=cliente,
            produto=produto,
            quantidade=1,
        )

        pedido = PedidoService().pagar(pedido, 'CARTAO_CREDITO')

        self.assertEqual(pedido.valor_pago, Decimal('103.00'))

    def test_cartao_aplica_acrescimo_depois_do_desconto_vip(self):
        cliente = Cliente.objects.create(
            nome='Maria VIP',
            email='cartao-vip@example.com',
            tipo='VIP',
        )
        pedido = PedidoService().criar(
            cliente=cliente,
            itens=[
                {
                    'produto': Produto.objects.create(
                        nome='Toalha',
                        preco='13.00',
                        tipo='FISICO',
                        peso='1.00',
                        estoque=3,
                    ),
                    'quantidade': 3,
                },
                {
                    'produto': Produto.objects.create(
                        nome='Jacubitaba',
                        preco='20.00',
                        tipo='FISICO',
                        peso='1.00',
                        estoque=2,
                    ),
                    'quantidade': 2,
                },
                {
                    'produto': Produto.objects.create(
                        nome='The last of us',
                        preco='31.00',
                        tipo='FISICO',
                        peso='1.00',
                        estoque=1,
                    ),
                    'quantidade': 1,
                },
            ],
        )

        pedido = PedidoService().pagar(pedido, 'CARTAO_CREDITO')

        self.assertEqual(pedido.valor_total, Decimal('110.00'))
        self.assertEqual(pedido.valor_com_desconto, Decimal('99.00'))
        self.assertEqual(pedido.valor_pago, Decimal('101.97'))

    def test_boleto_nao_altera_valor(self):
        valor = PaymentFactory.calcular('BOLETO', Decimal('100.00'))
        self.assertEqual(valor, Decimal('100.00'))

    def test_pedido_pago_nao_pode_ser_atualizado(self):
        cliente = Cliente.objects.create(nome='Maria', email='maria3@example.com')
        produto = Produto.objects.create(
            nome='Produto',
            preco='100.00',
            tipo='FISICO',
            peso='1.00',
            estoque=1,
        )
        pedido = PedidoService().criar(cliente=cliente, produto=produto, quantidade=1)
        pedido = PedidoService().pagar(pedido, 'PIX')

        with self.assertRaises(ValueError):
            PedidoService().atualizar(pedido, status='CRIADO')

    def test_pedido_cancelado_nao_pode_receber_pagamento(self):
        cliente = Cliente.objects.create(nome='Maria', email='maria4@example.com')
        produto = Produto.objects.create(
            nome='Produto',
            preco='100.00',
            tipo='FISICO',
            peso='1.00',
            estoque=1,
        )
        pedido = PedidoService().criar(cliente=cliente, produto=produto, quantidade=1)
        pedido = PedidoService().cancelar(pedido)

        with self.assertRaises(ValueError):
            PedidoService().pagar(pedido, 'PIX')

