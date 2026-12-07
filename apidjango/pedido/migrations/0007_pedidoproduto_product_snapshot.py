import django.db.models.deletion
from django.db import migrations, models


def snapshot_existing_product_names(apps, schema_editor):
    PedidoProduto = apps.get_model('pedido', 'PedidoProduto')
    database = schema_editor.connection.alias
    itens = PedidoProduto.objects.using(database).select_related('produto')
    for item in itens.iterator():
        item.nome_produto = item.produto.nome
        item.save(using=database, update_fields=['nome_produto'])


class Migration(migrations.Migration):

    dependencies = [
        ('pedido', '0006_pedido_price_snapshots'),
    ]

    operations = [
        migrations.AddField(
            model_name='pedidoproduto',
            name='nome_produto',
            field=models.CharField(max_length=100, null=True),
        ),
        migrations.RunPython(snapshot_existing_product_names, migrations.RunPython.noop),
        migrations.AlterField(
            model_name='pedidoproduto',
            name='nome_produto',
            field=models.CharField(max_length=100),
        ),
        migrations.AlterField(
            model_name='pedidoproduto',
            name='produto',
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                to='produto.produto',
            ),
        ),
    ]
