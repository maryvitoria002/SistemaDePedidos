from django.test import TestCase
from rest_framework.test import APITestCase
from .serializers import ProdutoSerializer
from .models import Produto


class ProdutoSearchTests(APITestCase):
    def test_filtra_produtos_por_nome_parcial_sem_diferenciar_maiusculas(self):
        Produto.objects.create(nome='Livro de Django', preco='10.00')
        Produto.objects.create(nome='Caneca', preco='5.00')

        response = self.client.get('/produto/', {'nome': 'livro'})

        self.assertEqual(response.status_code, 200)
        self.assertEqual([produto['nome'] for produto in response.data], ['Livro de Django'])


class ProdutoSerializerTests(TestCase):
    def test_exige_dados_especificos_para_produto_fisico(self):
        serializer = ProdutoSerializer(data={
            'nome': 'Livro',
            'preco': '10.00',
            'tipo': 'FISICO',
        })

        self.assertFalse(serializer.is_valid())
        self.assertIn('peso', serializer.errors)

    def test_rejeita_preco_negativo(self):
        serializer = ProdutoSerializer(data={
            'nome': 'Livro',
            'preco': '-1.00',
            'tipo': 'FISICO',
            'peso': '1.00',
            'estoque': 1,
        })

        self.assertFalse(serializer.is_valid())
        self.assertIn('preco', serializer.errors)