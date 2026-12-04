import { ChangeDetectorRef, Component, OnInit, inject } from '@angular/core';
import { FormControl, FormGroup, FormsModule, ReactiveFormsModule, Validators } from '@angular/forms';
import { ClientApi } from '../api/client-api';
import { ApiErrorMapper } from '../api/http-api';
import { Cliente, Pedido } from '../models';

@Component({
  standalone: true,
  selector: 'app-clients',
  imports: [FormsModule, ReactiveFormsModule],
  templateUrl: './clients.html',
})
export class Clients implements OnInit {
  private clientsApi = inject(ClientApi);
  private errors = inject(ApiErrorMapper);
  private cdr = inject(ChangeDetectorRef);
  clientes: Cliente[] = [];
  showForm = false;
  saving = false;
  error = '';
  success = '';
  loading = false;
  loadError = false;
  buscaNome = '';
  form = new FormGroup({
    nome: new FormControl('', {
      nonNullable: true,
      validators: [Validators.required, Validators.pattern(/\S/), Validators.maxLength(100)],
    }),
    cpf: new FormControl('', {
      nonNullable: true,
      validators: [Validators.maxLength(11)],
    }),
    email: new FormControl('', {
      nonNullable: true,
      validators: [Validators.required, Validators.email, Validators.maxLength(100)],
    }),
    telefone: new FormControl('', {
      nonNullable: true,
      validators: [Validators.maxLength(20)],
    }),
    tipo: new FormControl<'COMUM' | 'VIP'>('COMUM', { nonNullable: true }),
  });
  clienteSelecionado: Cliente | null = null;
  pedidosCliente: Pedido[] = [];
  loadingPedidos = false;
  errorPedidos = '';

  ngOnInit(): void {
    this.carregar();
  }

  carregar(nome = this.buscaNome): void {
    this.error = '';
    this.loadError = false;
    this.loading = true;
    this.clientsApi.list(nome).subscribe({
      next: clientes => {
        this.clientes = clientes;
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
  }

  pesquisar(): void {
    this.carregar();
  }

  limparPesquisa(): void {
    this.buscaNome = '';
    this.carregar();
  }

  criar(): void {
    this.error = '';
    this.success = '';
    this.form.markAllAsTouched();
    if (this.form.invalid || this.saving) return;

    this.saving = true;
    this.clientsApi.create(this.form.getRawValue()).subscribe({
      next: () => {
        this.success = 'Cliente criado.';
        this.form.reset({
          nome: '',
          cpf: '',
          email: '',
          telefone: '',
          tipo: 'COMUM',
        });
        this.saving = false;
        this.showForm = false;
        this.carregar();
      },
      error: error => {
        this.error = this.errors.map(error);
        this.aplicarErrosServidor(error);
        this.saving = false;
        this.cdr.detectChanges();
      },
    });
  }

  erroCampo(campo: keyof typeof this.form.controls): string {
    const control = this.form.controls[campo];
    if (!control.touched && !control.getError('server')) return '';
    if (control.getError('server')) return control.getError('server');
    if (control.hasError('required')) return 'Este campo é obrigatório.';
    if (control.hasError('email')) return 'Informe um email válido.';
    if (control.hasError('pattern')) return 'Informe um valor válido.';
    if (control.hasError('maxlength')) return 'O valor excede o limite de caracteres.';
    return '';
  }

  private aplicarErrosServidor(error: unknown): void {
    for (const [campo, mensagem] of Object.entries(this.errors.fieldErrors(error))) {
      const control = this.form.get(campo);
      if (control) control.setErrors({ ...control.errors, server: mensagem });
    }
  }

  limparErroServidor(): void {
    this.error = '';
  }

  excluir(cliente: Cliente): void {
    if (!confirm(`Excluir ${cliente.nome}?`)) return;
    this.clientsApi.delete(cliente.id).subscribe({
      next: () => this.carregar(),
      error: error => this.error = this.errors.map(error),
    });
  }

  consultarPedidos(cliente: Cliente): void {
    this.clienteSelecionado = cliente;
    this.loadingPedidos = true;
    this.errorPedidos = '';
    this.pedidosCliente = [];
    this.clientsApi.orders(cliente.id).subscribe({
      next: pedidos => {
        this.pedidosCliente = pedidos;
        this.loadingPedidos = false;
        this.cdr.detectChanges();
      },
      error: error => {
        this.errorPedidos = this.errors.map(error);
        this.loadingPedidos = false;
        this.cdr.detectChanges();
      },
    });
  }
}
