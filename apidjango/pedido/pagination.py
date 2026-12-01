from rest_framework.pagination import PageNumberPagination


class PedidoPagination(PageNumberPagination):
    page_size = 10 #aparecer 10 pedidos por página
