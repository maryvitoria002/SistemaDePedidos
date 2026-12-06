import { HttpClient, HttpParams } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable } from 'rxjs';
import { PaginatedResponse, Pedido, PedidoOrcamento } from '../models';
import { HttpApiConfig } from './http-api';

@Injectable({ providedIn: 'root' })
export class OrderApi {
  private readonly http = inject(HttpClient);
  private readonly config = inject(HttpApiConfig);

  list(cliente = '', status = '', page = 1): Observable<PaginatedResponse<Pedido>> {
    let params = new HttpParams().set('page', page);
    if (cliente) params = params.set('cliente', cliente);
    if (status) params = params.set('status', status);
    return this.http.get<PaginatedResponse<Pedido>>(
      `${this.config.baseUrl}/pedido/`,
      { params },
    );
  }

  get(id: string): Observable<Pedido> {
    return this.http.get<Pedido>(`${this.config.baseUrl}/pedido/${id}/`);
  }

  create(body: Record<string, unknown>): Observable<Pedido> {
    return this.http.post<Pedido>(`${this.config.baseUrl}/pedido/create/`, body);
  }

  review(body: Record<string, unknown>): Observable<PedidoOrcamento> {
    return this.http.post<PedidoOrcamento>(
      `${this.config.baseUrl}/pedido/revisar/`,
      body,
    );
  }

  update(id: string, body: Record<string, unknown>): Observable<Pedido> {
    return this.http.put<Pedido>(`${this.config.baseUrl}/pedido/${id}/update/`, body);
  }

  delete(id: string): Observable<void> {
    return this.http.delete<void>(`${this.config.baseUrl}/pedido/${id}/delete/`);
  }

  pay(id: string, formaPagamento: string): Observable<Pedido> {
    return this.http.post<Pedido>(
      `${this.config.baseUrl}/pedido/${id}/pagar/`,
      { forma_pagamento: formaPagamento },
    );
  }

  cancel(id: string): Observable<Pedido> {
    return this.http.post<Pedido>(`${this.config.baseUrl}/pedido/${id}/cancelar/`, {});
  }
}
