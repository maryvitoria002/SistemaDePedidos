from django.test import TestCase
from rest_framework.test import APITestCase
from .serializers import ClienteSerializer
from .models import Cliente
from pedido.models import Pedido


class ClienteSearchTests(APITestCase):
    def test_filtra_clientes_por_nome_parcial_sem_diferenciar_maiusculas(self):
        Cliente.objects.create(nome='Maria Silva', email='maria@example.com')
        Cliente.objects.create(nome='Joao Souza', email='joao@example.com')

        response = self.client.get('/cliente/', {'nome': 'maria'})

        self.assertEqual(response.status_code, 200)
        self.assertEqual([cliente['nome'] for cliente in response.data], ['Maria Silva'])


class ClienteSerializerTests(TestCase):
    def test_rejeita_nome_em_branco(self):
        serializer = ClienteSerializer(data={'nome': ' ', 'email': 'a@a.com'})

        self.assertFalse(serializer.is_valid())
        self.assertIn('nome', serializer.errors)

    def test_cliente_pode_acessar_seus_pedidos(self):
        cliente = Cliente.objects.create(
            nome='Maria',
            email='maria@example.com',
        )
        Pedido.objects.create(cliente=cliente)

        self.assertEqual(cliente.pedidos.count(), 1)
