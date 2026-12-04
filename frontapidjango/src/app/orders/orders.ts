import { ChangeDetectorRef, Component, OnInit, inject } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { RouterLink } from '@angular/router';
import { OrderApi } from '../api/order-api';
import { ClientApi } from '../api/client-api';
import { ProductApi } from '../api/product-api';
import { ApiErrorMapper } from '../api/http-api';
import { Cliente, Pedido, PedidoItem, Produto } from '../models';

@Component({
  standalone: true,
  selector: 'app-orders',
  imports: [FormsModule, RouterLink],
  templateUrl: './orders.html',
})
export class Orders implements OnInit {
  private ordersApi = inject(OrderApi);
  private clientsApi = inject(ClientApi);
  private productsApi = inject(ProductApi);
  private errors = inject(ApiErrorMapper);
  private cdr = inject(ChangeDetectorRef);
  pedidos: Pedido[] = [];
  clientes: Cliente[] = [];
  produtos: Produto[] = [];
  showForm = false;
  error = '';
  success = '';
  clienteId = '';
  produtoId = '';
  quantidade = 1;
  itens: PedidoItem[] = [{ produto: '', quantidade: 1 }];
  loading = false;
  loadError = false;
  filtroCliente = '';
  filtroStatus: '' | Pedido['status'] = '';
  paginaAtual = 1;
  totalPedidos = 0;
  readonly tamanhoPagina = 10;
  temPaginaAnterior = false;
  temProximaPagina = false;

  get totalPaginas(): number {
    return Math.max(1, Math.ceil(this.totalPedidos / this.tamanhoPagina));
  }

  ngOnInit(): void {
    this.carregar();
  }

  carregar(
    cliente = this.filtroCliente,
    status = this.filtroStatus,
    pagina = this.paginaAtual,
  ): void {
    this.error = '';
    this.loadError = false;
    this.loading = true;
    this.ordersApi.list(cliente, status, pagina).subscribe({
      next: resposta => {
        this.pedidos = resposta.results;
        this.paginaAtual = pagina;
        this.totalPedidos = resposta.count;
        this.temPaginaAnterior = resposta.previous !== null;
        this.temProximaPagina = resposta.next !== null;
        this.loading = false;
        this.cdr.detectChanges();
      },
      error: error => {
        this.error = this.errors.map(error);
        this.loadError = true;
        this.loading = false;
        this.cdr.detectChanges();
      },
    });
    this.clientsApi.list().subscribe({
      next: clientes => this.clientes = clientes,
      error: error => this.error = this.errors.map(error),
    });
    this.productsApi.list().subscribe({
      next: produtos => this.produtos = produtos,
      error: error => this.error = this.errors.map(error),
    });
  }

  filtrar(): void {
    this.carregar(this.filtroCliente, this.filtroStatus, 1);
  }

  limparFiltros(): void {
    this.filtroCliente = '';
    this.filtroStatus = '';
    this.carregar('', '', 1);
  }

  irParaPagina(pagina: number): void {
    if (pagina < 1 || pagina > this.totalPaginas) return;
    this.carregar(this.filtroCliente, this.filtroStatus, pagina);
  }

  criar(): void {
    if (!this.clienteId || this.itens.some(item => !item.produto || item.quantidade <= 0)) {
      this.error = 'Selecione cliente e produtos válidos.';
      return;
    }
    // Soma itens repetidos e impede o envio quando o estoque não atende ao total.
    const totaisPorProduto = new Map<string, number>();
    for (const item of this.itens) {
      totaisPorProduto.set(item.produto, (totaisPorProduto.get(item.produto) ?? 0) + item.quantidade);
    }
    for (const [produtoId, quantidadeTotal] of totaisPorProduto) {
      const produto = this.produtos.find(produtoAtual => produtoAtual.id === produtoId);
      if (produto?.tipo === 'FISICO') {
        const estoque = produto.estoque ?? 0;
        if (estoque < quantidadeTotal) {
          this.error = `Estoque insuficiente para ${produto.nome}. Disponível: ${estoque}; solicitado: ${quantidadeTotal}.`;
          return;
        }
      }
    }
    this.ordersApi.create({
      cliente: this.clienteId,
      itens: this.itens,
    }).subscribe({
      next: () => {
        this.success = 'Pedido criado.';
        this.showForm = false;
        this.itens = [{ produto: '', quantidade: 1 }];
        this.carregar(this.filtroCliente, this.filtroStatus, 1);
      },
      error: error => this.error = this.errors.map(error),
    });
  }

  cancelar(pedido: Pedido): void {
    this.ordersApi.cancel(pedido.id).subscribe({
      next: () => this.carregar(this.filtroCliente, this.filtroStatus, 1),
      error: error => this.error = this.errors.map(error),
    });
  }

  excluir(pedido: Pedido): void {
    if (!confirm('Excluir este pedido?')) return;
    this.ordersApi.delete(pedido.id).subscribe({
      next: () => this.carregar(this.filtroCliente, this.filtroStatus, 1),
      error: error => this.error = this.errors.map(error),
    });
  }

  nomeCliente(clienteId: string): string {
    return this.clientes.find(cliente => cliente.id === clienteId)?.nome ?? clienteId.slice(0, 8);
  }

  adicionarItem(): void {
    this.itens.push({ produto: '', quantidade: 1 });
  }

  removerItem(index: number): void {
    if (this.itens.length > 1) this.itens.splice(index, 1);
  }
}
