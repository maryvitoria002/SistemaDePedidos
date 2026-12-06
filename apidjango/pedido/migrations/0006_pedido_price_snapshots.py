from decimal import Decimal, ROUND_HALF_UP

from django.db import migrations, models


CENTAVO = Decimal('0.01')


def congelar_precos_e_totais(apps, schema_editor):
    Pedido = apps.get_model('pedido', 'Pedido')
    PedidoProduto = apps.get_model('pedido', 'PedidoProduto')
    banco = schema_editor.connection.alias

    for item in PedidoProduto.objects.using(banco).select_related('produto').iterator():
        item.preco_unitario = item.produto.preco
        item.save(update_fields=['preco_unitario'], using=banco)

    for pedido in Pedido.objects.using(banco).select_related('cliente').prefetch_related('itens'):
        subtotal = sum(
            (
                item.preco_unitario * item.quantidade
                for item in pedido.itens.all()
            ),
            Decimal('0'),
        ).quantize(CENTAVO)
        percentual = Decimal('0.10') if pedido.cliente.tipo == 'VIP' else Decimal('0')
        if subtotal >= Decimal('500.00'):
            percentual = max(percentual, Decimal('0.05'))
        desconto = (subtotal * percentual).quantize(
            CENTAVO,
            rounding=ROUND_HALF_UP,
        )
        valor_com_desconto = (subtotal - desconto).quantize(CENTAVO)

        if pedido.status == 'PAGO' and pedido.valor_pago:
            valor_final = pedido.valor_pago
        elif pedido.forma_pagamento == 'PIX':
            valor_final = (valor_com_desconto * Decimal('0.95')).quantize(
                CENTAVO,
                rounding=ROUND_HALF_UP,
            )
        elif pedido.forma_pagamento == 'CARTAO_CREDITO':
            valor_final = (valor_com_desconto * Decimal('1.03')).quantize(
                CENTAVO,
                rounding=ROUND_HALF_UP,
            )
        else:
            valor_final = valor_com_desconto

        pedido.percentual_desconto_comercial = percentual
        pedido.valor_desconto_comercial = desconto
        pedido.valor_com_desconto = valor_com_desconto
        pedido.ajuste_pagamento = (valor_final - valor_com_desconto).quantize(CENTAVO)
        pedido.valor_final = valor_final
        pedido.save(update_fields=[
            'percentual_desconto_comercial',
            'valor_desconto_comercial',
            'valor_com_desconto',
            'ajuste_pagamento',
            'valor_final',
        ], using=banco)


class Migration(migrations.Migration):

    dependencies = [
        ('pedido', '0005_pedido_forma_pagamento_pedido_status_pagamento_and_more'),
    ]

    operations = [
        migrations.AddField(
            model_name='pedidoproduto',
            name='preco_unitario',
            field=models.DecimalField(decimal_places=2, max_digits=10, null=True),
        ),
        migrations.AddField(
            model_name='pedido',
            name='percentual_desconto_comercial',
            field=models.DecimalField(decimal_places=4, max_digits=5, default=0, null=True),
        ),
        migrations.AddField(
            model_name='pedido',
            name='valor_desconto_comercial',
            field=models.DecimalField(decimal_places=2, max_digits=12, default=0, null=True),
        ),
        migrations.AddField(
            model_name='pedido',
            name='valor_com_desconto',
            field=models.DecimalField(decimal_places=2, max_digits=12, default=0, null=True),
        ),
        migrations.AddField(
            model_name='pedido',
            name='ajuste_pagamento',
            field=models.DecimalField(decimal_places=2, max_digits=12, default=0, null=True),
        ),
        migrations.AddField(
            model_name='pedido',
            name='valor_final',
            field=models.DecimalField(decimal_places=2, max_digits=12, default=0, null=True),
        ),
        migrations.RunPython(congelar_precos_e_totais, migrations.RunPython.noop),
        migrations.AlterField(
            model_name='pedidoproduto',
            name='preco_unitario',
            field=models.DecimalField(decimal_places=2, max_digits=10),
        ),
        migrations.AlterField(
            model_name='pedido',
            name='percentual_desconto_comercial',
            field=models.DecimalField(decimal_places=4, default=0, max_digits=5),
        ),
        migrations.AlterField(
            model_name='pedido',
            name='valor_desconto_comercial',
            field=models.DecimalField(decimal_places=2, default=0, max_digits=12),
        ),
        migrations.AlterField(
            model_name='pedido',
            name='valor_com_desconto',
            field=models.DecimalField(decimal_places=2, default=0, max_digits=12),
        ),
        migrations.AlterField(
            model_name='pedido',
            name='ajuste_pagamento',
            field=models.DecimalField(decimal_places=2, default=0, max_digits=12),
        ),
        migrations.AlterField(
            model_name='pedido',
            name='valor_final',
            field=models.DecimalField(decimal_places=2, default=0, max_digits=12),
        ),
    ]
