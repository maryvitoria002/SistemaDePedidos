import django.db.models.deletion
from django.db import migrations, models


def snapshot_existing_prices(apps, schema_editor):
    PedidoProduto = apps.get_model('pedido', 'PedidoProduto')
    database = schema_editor.connection.alias
    itens = PedidoProduto.objects.using(database).select_related('produto')
    for item in itens.iterator():
        item.preco_unitario = item.produto.preco
        item.save(using=database, update_fields=['preco_unitario'])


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
        migrations.RunPython(snapshot_existing_prices, migrations.RunPython.noop),
        migrations.AlterField(
            model_name='pedidoproduto',
            name='preco_unitario',
            field=models.DecimalField(decimal_places=2, max_digits=10),
        ),
    ]
