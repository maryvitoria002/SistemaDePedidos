from django.db import transaction
from decimal import Decimal, ROUND_HALF_UP

from .models import Pedido, PedidoProduto
from .discounts import DescontoComercial
from .payments import PaymentFactory
from produto.models import Produto, TipoProduto

CENTAVO = Decimal('0.01')


class PedidoRepository:
    def __init__(self, pedido_manager=None, item_manager=None):
        self.pedido_manager = pedido_manager or Pedido.objects
        self.item_manager = item_manager or PedidoProduto.objects

    def listar(self, cliente_id=None, status=None):
        pedidos = self.pedido_manager.prefetch_related(
            'itens__produto',
        ).all().order_by('id') # ordenar por id para manter a consistência da paginação
        if cliente_id:
            pedidos = pedidos.filter(cliente_id=cliente_id)
        if status:
            pedidos = pedidos.filter(status=status)
        return pedidos

    def buscar(self, pedido_id):
        return self.pedido_manager.prefetch_related('itens__produto').get(pk=pedido_id)

    def criar(self, **dados):
        return self.pedido_manager.create(**dados)

    def criar_item(self, **dados):
        return self.item_manager.create(**dados)

    def excluir(self, pedido):
        pedido.delete()


class PedidoService:
    def __init__(self, repository=None):
        self.repository = repository or PedidoRepository()

    def listar(self, cliente_id=None, status=None):
        return self.repository.listar(cliente_id, status)

    def buscar(self, pedido_id):
        return self.repository.buscar(pedido_id)

    @transaction.atomic
    def calcular_orcamento(self, *, cliente, itens, forma_pagamento):
        linhas = []
        subtotal = Decimal('0')
        for item in itens:
            produto = item['produto']
            quantidade = item['quantidade']
            preco_unitario = item.get(
                'preco_unitario',
                produto.preco,
            ).quantize(CENTAVO)
            valor_item = (preco_unitario * quantidade).quantize(CENTAVO)
            subtotal += valor_item
            linhas.append({
                'produto': produto.pk,
                'nome_produto': produto.nome,
                'quantidade': quantidade,
                'preco_unitario': preco_unitario,
                'valor_total': valor_item,
            })

        subtotal = subtotal.quantize(CENTAVO)
        percentual = DescontoComercial.calcular(cliente, subtotal)
        valor_desconto = (subtotal * percentual).quantize(
            CENTAVO,
            rounding=ROUND_HALF_UP,
        )
        valor_com_desconto = (subtotal - valor_desconto).quantize(CENTAVO)
        valor_final = (
            PaymentFactory.calcular(
                forma_pagamento,
                valor_com_desconto,
            ).quantize(CENTAVO, rounding=ROUND_HALF_UP)
            if forma_pagamento
            else valor_com_desconto
        )

        return {
            'valor_total': subtotal,
            'percentual_desconto_comercial': percentual,
            'valor_desconto_comercial': valor_desconto,
            'valor_com_desconto': valor_com_desconto,
            'forma_pagamento': forma_pagamento,
            'ajuste_pagamento': (valor_final - valor_com_desconto).quantize(CENTAVO),
            'valor_final': valor_final,
            'itens': linhas,
        }

    @transaction.atomic
    def criar(
        self,
        *,
        cliente,
        produto=None,
        quantidade=None,
        itens=None,
        status=None,
        forma_pagamento=None,
    ):
        itens_normalizados = []

        if itens:
            itens_normalizados = [
                (item['produto'], item['quantidade'])
                for item in itens
            ]
        elif produto is not None and quantidade is not None:
            itens_normalizados = [(produto, quantidade)]
        else:
            raise ValueError('Informe pelo menos um item para o pedido.')

        totais_por_produto = {}
        for produto_item, quantidade_item in itens_normalizados:
            if quantidade_item <= 0:
                raise ValueError('A quantidade do pedido deve ser maior que zero.')
            totais_por_produto[produto_item.id] = (
                totais_por_produto.get(produto_item.id, 0) + quantidade_item
            )

        for produto_id, quantidade_total in totais_por_produto.items():
            produto_item = Produto.objects.select_for_update().get(pk=produto_id)
            if produto_item.tipo == TipoProduto.FISICO:
                if produto_item.estoque is None:
                    raise ValueError(
                        f'O produto {produto_item.nome} não possui estoque informado.'
                    )
                if produto_item.estoque < quantidade_total:
                    raise ValueError(
                        f'Estoque insuficiente para o produto {produto_item.nome}.'
                    )

        dados = {'cliente': cliente}
        if status is not None:
            dados['status'] = status
        if forma_pagamento is not None:
            dados['forma_pagamento'] = forma_pagamento
        pedido = self.repository.criar(**dados)

        for produto_item, quantidade_item in itens_normalizados:
            produto_atualizado = Produto.objects.select_for_update().get(pk=produto_item.id)
            if produto_atualizado.tipo == TipoProduto.FISICO:
                produto_atualizado.estoque -= quantidade_item
                produto_atualizado.save(update_fields=['estoque'])

            self.repository.criar_item(
                pedido=pedido,
                produto=produto_atualizado,
                quantidade=quantidade_item,
                preco_unitario=produto_atualizado.preco,
            )
        orcamento = self.calcular_orcamento(
            cliente=cliente,
            itens=[
                {
                    'produto': item.produto,
                    'quantidade': item.quantidade,
                    'preco_unitario': item.preco_unitario,
                }
                for item in pedido.itens.select_related('produto')
            ],
            forma_pagamento=forma_pagamento,
        )
        pedido.percentual_desconto_comercial = orcamento['percentual_desconto_comercial']
        pedido.valor_desconto_comercial = orcamento['valor_desconto_comercial']
        pedido.valor_com_desconto = orcamento['valor_com_desconto']
        pedido.ajuste_pagamento = orcamento['ajuste_pagamento']
        pedido.valor_final = orcamento['valor_final']
        pedido.save(update_fields=[
            'percentual_desconto_comercial',
            'valor_desconto_comercial',
            'valor_com_desconto',
            'ajuste_pagamento',
            'valor_final',
        ])
        return pedido

    def atualizar(self, pedido, **dados):
        if pedido.status == 'PAGO':
            raise ValueError('Um pedido pago não pode ser alterado.')
        if pedido.status == 'CANCELADO':
            raise ValueError('Um pedido cancelado não pode ser alterado.')
        for campo, valor in dados.items():
            setattr(pedido, campo, valor)
        pedido.save()
        return pedido

    @transaction.atomic
    def pagar(self, pedido, forma_pagamento):
        if pedido.status == 'CANCELADO':
            raise ValueError('Um pedido cancelado não pode receber pagamento.')
        if not pedido.itens.exists():
            raise ValueError('O pedido deve possuir pelo menos um item.')
        if pedido.status == 'PAGO':
            raise ValueError('O pedido já está pago.')

        if pedido.forma_pagamento and pedido.forma_pagamento != forma_pagamento:
            raise ValueError(
                'A forma de pagamento escolhida na confirmação do pedido não pode ser alterada.'
            )
        if pedido.forma_pagamento:
            valor = pedido.valor_final
        else:
            valor = PaymentFactory.calcular(
                forma_pagamento,
                pedido.valor_com_desconto,
            ).quantize(CENTAVO, rounding=ROUND_HALF_UP)
            pedido.forma_pagamento = forma_pagamento
            pedido.ajuste_pagamento = (
                valor - pedido.valor_com_desconto
            ).quantize(CENTAVO)
            pedido.valor_final = valor
        pedido.forma_pagamento = forma_pagamento
        pedido.valor_pago = valor
        pedido.status_pagamento = 'PAGO'
        pedido.status = 'PAGO'
        pedido.save(update_fields=[
            'forma_pagamento',
            'valor_pago',
            'ajuste_pagamento',
            'valor_final',
            'status_pagamento',
            'status',
        ])
        return pedido

    @transaction.atomic
    def cancelar(self, pedido):
        if pedido.status == 'PAGO':
            raise ValueError('Um pedido pago não pode ser cancelado.')
        if pedido.status == 'CANCELADO':
            raise ValueError('O pedido já está cancelado.')

        pedido = Pedido.objects.select_for_update().prefetch_related('itens__produto').get(pk=pedido.pk)
        for item in pedido.itens.all():
            produto = Produto.objects.select_for_update().get(pk=item.produto_id)
            if produto.tipo == TipoProduto.FISICO:
                produto.estoque = (produto.estoque or 0) + item.quantidade
                produto.save(update_fields=['estoque'])

        pedido.status = 'CANCELADO'
        pedido.status_pagamento = 'CANCELADO'
        pedido.save()
        return pedido

    @transaction.atomic
    def excluir(self, pedido):
        if pedido.status in ('PAGO', 'CANCELADO'):
            raise ValueError('Pedidos pagos ou cancelados não podem ser excluídos.')

        pedido = Pedido.objects.select_for_update().prefetch_related('itens__produto').get(pk=pedido.pk)
        for item in pedido.itens.all():
            produto = Produto.objects.select_for_update().get(pk=item.produto_id)
            if produto.tipo == TipoProduto.FISICO:
                produto.estoque = (produto.estoque or 0) + item.quantidade
                produto.save(update_fields=['estoque'])
        self.repository.excluir(pedido)
