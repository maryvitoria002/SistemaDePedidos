import { ChangeDetectorRef, Component, OnInit, inject } from '@angular/core';
import { ActivatedRoute, RouterLink } from '@angular/router';
import { OrderApi } from '../api/order-api';
import { ClientApi } from '../api/client-api';
import { ApiErrorMapper } from '../api/http-api';
import { Cliente, Pedido, PedidoItemDetalhe } from '../models';

@Component({
  standalone: true,
  selector: 'app-order-detail',
  imports: [RouterLink],
  templateUrl: './order-detail.html',
})
export class OrderDetail implements OnInit {
  private route = inject(ActivatedRoute);
  private ordersApi = inject(OrderApi);
  private clientsApi = inject(ClientApi);
  private errors = inject(ApiErrorMapper);
  private cdr = inject(ChangeDetectorRef);
  pedido?: Pedido;
  cliente?: Cliente;
  error = '';
  loadError = '';
  loading = false;

  ngOnInit(): void {
    this.carregar();
  }

  carregar(): void {
    const id = this.route.snapshot.paramMap.get('id');
    this.error = '';
    this.loadError = '';
    if (!id) {
      this.loadError = 'Pedido não informado.';
      return;
    }

    this.loading = true;
    this.ordersApi.get(id).subscribe({
      next: pedido => {
        this.pedido = pedido;
        this.loading = false;
        this.clientsApi.get(pedido.cliente).subscribe({
          next: cliente => {
            this.cliente = cliente;
            this.cdr.detectChanges();
          },
          error: error => this.error = this.errors.map(error),
        });
        this.cdr.detectChanges();
      },
      error: error => {
        this.loadError = this.errors.map(error);
        this.loading = false;
        this.cdr.detectChanges();
      },
    });

  }

  nomeProduto(item: PedidoItemDetalhe): string {
    return item.nome_produto;
  }

  precoUnitario(item: PedidoItemDetalhe): string {
    return item.preco_unitario;
  }

  totalProduto(item: PedidoItemDetalhe): string {
    return (Number(item.preco_unitario) * item.quantidade).toFixed(2);
  }
}
