import { ChangeDetectorRef, Component, OnInit, inject } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { ActivatedRoute, Router, RouterLink } from '@angular/router';
import { OrderApi } from '../api/order-api';
import { ClientApi } from '../api/client-api';
import { ApiErrorMapper } from '../api/http-api';
import { Cliente, Pedido, PedidoItemDetalhe } from '../models';
import { forkJoin, of, switchMap } from 'rxjs';

@Component({
  standalone: true,
  selector: 'app-payment',
  imports: [FormsModule, RouterLink],
  templateUrl: './payment.html',
})
export class Payment implements OnInit {
  private route = inject(ActivatedRoute);
  private router = inject(Router);
  private ordersApi = inject(OrderApi);
  private clientsApi = inject(ClientApi);
  private errors = inject(ApiErrorMapper);
  private cdr = inject(ChangeDetectorRef);
  pedido?: Pedido;
  cliente?: Cliente;
  itens: PedidoItemDetalhe[] = [];
  formaPagamento: 'PIX' | 'CARTAO_CREDITO' | 'BOLETO' = 'PIX';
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
    this.ordersApi.get(id).pipe(
      switchMap(pedido => forkJoin({
        pedido: of(pedido),
        cliente: this.clientsApi.get(pedido.cliente),
      })),
    ).subscribe({
      next: ({ pedido, cliente }) => {
        this.pedido = pedido;
        this.cliente = cliente;
        this.itens = pedido.itens ?? [];
        this.formaPagamento = pedido.forma_pagamento ?? 'PIX';
        this.loading = false;
        this.cdr.detectChanges();
      },
      error: error => {
        this.loadError = this.errors.map(error);
        this.loading = false;
        this.cdr.detectChanges();
      },
    });
  }

  get percentualDescontoComercial(): number {
    if (this.cliente?.tipo === 'VIP') return 10;
    return Number(this.pedido?.valor_total ?? 0) >= 500 ? 5 : 0;
  }

  valorDescontoComercial(): number {
    return this.arredondarFracao(
      this.valorSubtotalCentavos() * this.percentualDescontoComercial,
      100,
    ) / 100;
  }

  valorSubtotal(): number {
    return Number(this.pedido?.valor_total ?? 0);
  }

  private valorSubtotalCentavos(): number {
    return Math.round(this.valorSubtotal() * 100);
  }

  valorComDesconto(): number {
    return this.arredondarFracao(
      this.valorSubtotalCentavos() * (100 - this.percentualDescontoComercial),
      100,
    ) / 100;
  }

  valorFinal(): number {
    const fatorPagamento = this.formaPagamento === 'PIX'
      ? 95
      : this.formaPagamento === 'CARTAO_CREDITO'
        ? 103
        : 100;
    return this.arredondarFracao(
      this.valorSubtotalCentavos()
        * (100 - this.percentualDescontoComercial)
        * fatorPagamento,
      10000,
    ) / 100;
  }

  private arredondarFracao(numerador: number, denominador: number): number {
    const inteiro = Math.floor(numerador / denominador);
    const resto = numerador - inteiro * denominador;
    if (resto * 2 < denominador) return inteiro;
    if (resto * 2 > denominador) return inteiro + 1;
    return inteiro % 2 === 0 ? inteiro : inteiro + 1;
  }

  ajustePagamento(): string {
    const ajuste = this.valorFinal() - this.valorComDesconto();
    const sinal = ajuste < 0 ? '− ' : ajuste > 0 ? '+ ' : '';
    return `${sinal}R$ ${this.formatarValor(Math.abs(ajuste))}`;
  }

  formatarValor(valor: number): string {
    return (Math.round((valor + Number.EPSILON) * 100) / 100).toFixed(2);
  }

  totalItem(item: PedidoItemDetalhe): string {
    return this.formatarValor(Number(item.preco_unitario) * item.quantidade);
  }

  pagar(): void {
    if (!this.pedido) return;
    this.error = '';
    this.ordersApi.pay(this.pedido.id, this.formaPagamento).subscribe({
      next: pedido => {
        this.pedido = pedido;
        this.router.navigate(['/pedidos']);
      },
      error: error => this.error = this.errors.map(error),
    });
  }
}
