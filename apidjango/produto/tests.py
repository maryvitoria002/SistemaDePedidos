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

    def test_api_rejeita_produto_fisico_sem_peso_e_estoque(self):
        response = self.client.post('/produto/create/', {
            'nome': 'Livro',
            'preco': '10.00',
            'tipo': 'FISICO',
        }, format='json')

        self.assertEqual(response.status_code, 400)
        self.assertIn('peso', response.data)
        self.assertIn('estoque', response.data)

    def test_api_rejeita_produto_digital_sem_tamanho_positivo(self):
        response = self.client.post('/produto/create/', {
            'nome': 'Curso',
            'preco': '10.00',
            'tipo': 'DIGITAL',
            'tamanho_arquivo': 0,
        }, format='json')

        self.assertEqual(response.status_code, 400)
        self.assertIn('tamanho_arquivo', response.data)

    def test_api_rejeita_nome_em_branco(self):
        response = self.client.post('/produto/create/', {
            'nome': '   ',
            'preco': '10.00',
            'tipo': 'DIGITAL',
            'tamanho_arquivo': 1,
        }, format='json')

        self.assertEqual(response.status_code, 400)
        self.assertIn('nome', response.data)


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