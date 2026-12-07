import { HttpErrorResponse } from '@angular/common/http';
import { ComponentFixture, TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { Observable, of, throwError } from 'rxjs';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { ApiErrorMapper } from '../api/http-api';
import { ClientApi } from '../api/client-api';
import { OrderApi } from '../api/order-api';
import { ProductApi } from '../api/product-api';
import { Pedido, Produto } from '../models';
import { Orders } from './orders';

const pedidoExemplo: Pedido = {
  id: 'pedido-1',
  cliente: 'cliente-1',
  status: 'CRIADO',
  produtos: [],
  itens: [],
  valor_total: '0.00',
  status_pagamento: 'PENDENTE',
  forma_pagamento: null,
  valor_pago: '0.00',
};

describe('Orders form', () => {
  let fixture: ComponentFixture<Orders>;
  let component: Orders;
  let orderApiMock: {
    list: ReturnType<typeof vi.fn>;
    create: ReturnType<typeof vi.fn>;
  };
  let createResult: Observable<Pedido>;

  beforeEach(async () => {
    createResult = of(pedidoExemplo);
    orderApiMock = {
      list: vi.fn(() => of({
        count: 0,
        next: null,
        previous: null,
        results: [],
      })),
      create: vi.fn(() => createResult),
    };

    await TestBed.configureTestingModule({
      imports: [Orders],
      providers: [
        provideRouter([]),
        { provide: OrderApi, useValue: orderApiMock },
        { provide: ClientApi, useValue: { list: vi.fn(() => of([])) } },
        { provide: ProductApi, useValue: { list: vi.fn(() => of([])) } },
        { provide: ApiErrorMapper, useClass: ApiErrorMapper },
      ],
    }).compileComponents();

    fixture = TestBed.createComponent(Orders);
    component = fixture.componentInstance;
    fixture.detectChanges();
  });

  it('requires a client selection before submitting', () => {
    component.itens = [{ produto: 'produto-1', quantidade: 1 }];

    component.criar();
    fixture.detectChanges();

    expect(component.error).toBe('Selecione cliente e produtos válidos.');
    expect(orderApiMock.create).not.toHaveBeenCalled();
    expect(fixture.nativeElement.querySelector('.error')?.textContent)
      .toContain('Selecione cliente e produtos válidos.');
  });

  it('requires a product selection before submitting', () => {
    component.clienteId = 'cliente-1';
    component.itens = [{ produto: '', quantidade: 1 }];

    component.criar();

    expect(component.error).toBe('Selecione cliente e produtos válidos.');
    expect(orderApiMock.create).not.toHaveBeenCalled();
  });

  it('blocks quantities less than one before calling the API', () => {
    component.clienteId = 'cliente-1';
    component.itens = [{ produto: 'produto-1', quantidade: 0 }];

    component.criar();

    expect(component.error).toBe('Selecione cliente e produtos válidos.');
    expect(orderApiMock.create).not.toHaveBeenCalled();
  });

  it('sums repeated product lines when checking available stock', () => {
    const produto: Produto = {
      id: 'produto-1',
      nome: 'Livro',
      preco: '10.00',
      tipo: 'FISICO',
      estoque: 5,
      tamanho_arquivo: null,
      peso: '1.00',
    };
    component.clienteId = 'cliente-1';
    component.produtos = [produto];
    component.itens = [
      { produto: produto.id, quantidade: 3 },
      { produto: produto.id, quantidade: 3 },
    ];

    component.criar();

    expect(component.error).toBe(
      'Estoque insuficiente para Livro. Disponível: 5; solicitado: 6.',
    );
    expect(orderApiMock.create).not.toHaveBeenCalled();
  });

  it('shows a mapped backend error when order creation is rejected', () => {
    createResult = throwError(() => new HttpErrorResponse({
      status: 400,
      error: { error: 'Estoque insuficiente para o produto Livro.' },
    }));
    component.clienteId = 'cliente-1';
    component.itens = [{ produto: 'produto-1', quantidade: 1 }];

    component.criar();
    fixture.detectChanges();

    expect(orderApiMock.create).toHaveBeenCalledOnce();
    expect(component.error).toBe('Estoque insuficiente para este produto.');
    expect(fixture.nativeElement.querySelector('.error')?.textContent)
      .toContain('Estoque insuficiente para este produto.');
  });
});
