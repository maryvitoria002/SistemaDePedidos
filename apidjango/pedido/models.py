from django.db import models
import uuid
from decimal import Decimal
from django.db.models import F, Sum

# Create your models here.

class StatusPedido(models.TextChoices):
    CRIADO = 'CRIADO',
    PAGO = 'PAGO',
    CANCELADO = 'CANCELADO',

class StatusPagamento(models.TextChoices):
    PENDENTE = 'PENDENTE'
    PAGO = 'PAGO'
    CANCELADO = 'CANCELADO'

class FormaPagamento(models.TextChoices):
    PIX = 'PIX'
    CARTAO_CREDITO = 'CARTAO_CREDITO'
    BOLETO = 'BOLETO'

class Pedido(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)  
    cliente = models.ForeignKey(
        'cliente.Cliente',
        on_delete=models.CASCADE,
        related_name='pedidos',
    )
    status = models.CharField(max_length=10, choices=StatusPedido.choices, default=StatusPedido.CRIADO)
    status_pagamento = models.CharField(
        max_length=10,
        choices=StatusPagamento.choices,
        default=StatusPagamento.PENDENTE,
    )
    forma_pagamento = models.CharField(
        max_length=20,
        choices=FormaPagamento.choices,
        blank=True,
        null=True,
    )
    valor_pago = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0,
    )
    percentual_desconto_comercial = models.DecimalField(
        max_digits=6,
        decimal_places=4,
        default=Decimal('0.00'),
    )
    valor_desconto_comercial = models.DecimalField(
        max_digits=12,
        decimal_places=4,
        default=Decimal('0.00'),
    )
    valor_com_desconto = models.DecimalField(
        max_digits=12,
        decimal_places=4,
        default=Decimal('0.00'),
    )
    ajuste_pagamento = models.DecimalField(
        max_digits=12,
        decimal_places=4,
        default=Decimal('0.00'),
    )
    valor_final = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal('0.00'),
    )
    produtos = models.ManyToManyField('produto.Produto', through='PedidoProduto', related_name='pedidos')
    @property
    def valor_total(self):
        return self.itens.aggregate(
            total=Sum(F('quantidade') * F('preco_unitario'))
        )['total'] or Decimal('0.00')

class PedidoProduto(models.Model):
    id = models.BigAutoField(
        auto_created=True,
        primary_key=True,
        serialize=False,
        verbose_name='ID',
    )
    pedido = models.ForeignKey(Pedido, on_delete=models.CASCADE, related_name='itens')
    produto = models.ForeignKey(
        'produto.Produto',
        on_delete=models.SET_NULL,
        blank=True,
        null=True,
    )
    nome_produto = models.CharField(max_length=100)
    preco_unitario = models.DecimalField(max_digits=10, decimal_places=2)
    quantidade = models.PositiveIntegerField(default=1)

