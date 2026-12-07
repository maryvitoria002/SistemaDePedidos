from decimal import Decimal

from django.db import migrations, models


class AddFieldIfMissing(migrations.AddField):
    def database_forwards(self, app_label, schema_editor, from_state, to_state):
        model = to_state.apps.get_model(app_label, self.model_name)
        with schema_editor.connection.cursor() as cursor:
            columns = {
                column.name
                for column in schema_editor.connection.introspection.get_table_description(
                    cursor,
                    model._meta.db_table,
                )
            }
        field = model._meta.get_field(self.name)
        if field.column in columns:
            return
        super().database_forwards(app_label, schema_editor, from_state, to_state)

    def database_backwards(self, app_label, schema_editor, from_state, to_state):
        return


class Migration(migrations.Migration):

    dependencies = [
        ('pedido', '0007_pedidoproduto_product_snapshot'),
    ]

    operations = [
        AddFieldIfMissing(
            model_name='pedido',
            name='percentual_desconto_comercial',
            field=models.DecimalField(
                decimal_places=4,
                default=Decimal('0.00'),
                max_digits=6,
            ),
        ),
        AddFieldIfMissing(
            model_name='pedido',
            name='valor_desconto_comercial',
            field=models.DecimalField(
                decimal_places=4,
                default=Decimal('0.00'),
                max_digits=12,
            ),
        ),
        AddFieldIfMissing(
            model_name='pedido',
            name='valor_com_desconto',
            field=models.DecimalField(
                decimal_places=4,
                default=Decimal('0.00'),
                max_digits=12,
            ),
        ),
        AddFieldIfMissing(
            model_name='pedido',
            name='ajuste_pagamento',
            field=models.DecimalField(
                decimal_places=4,
                default=Decimal('0.00'),
                max_digits=12,
            ),
        ),
        AddFieldIfMissing(
            model_name='pedido',
            name='valor_final',
            field=models.DecimalField(
                decimal_places=2,
                default=Decimal('0.00'),
                max_digits=10,
            ),
        ),
    ]
