import { ChangeDetectorRef, Component, OnInit, inject } from '@angular/core';
import { FormControl, FormGroup, FormsModule, ReactiveFormsModule, Validators } from '@angular/forms';
import { RouterLink } from '@angular/router';
import { ProductApi } from '../api/product-api';
import { ApiErrorMapper } from '../api/http-api';
import { Produto } from '../models';

@Component({
  standalone: true,
  selector: 'app-products',
  imports: [FormsModule, ReactiveFormsModule, RouterLink],
  templateUrl: './products.html',
})
export class Products implements OnInit {
  private productsApi = inject(ProductApi);
  private errors = inject(ApiErrorMapper);
  private cdr = inject(ChangeDetectorRef);
  produtos: Produto[] = [];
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
    preco: new FormControl('', {
      nonNullable: true,
      validators: [
        Validators.required,
        Validators.pattern(/^\d+(?:\.\d{1,2})?$/),
        Validators.min(0),
        Validators.max(99999999.99),
      ],
    }),
    tipo: new FormControl<'FISICO' | 'DIGITAL'>('FISICO', { nonNullable: true }),
    peso: new FormControl('', { nonNullable: true }),
    estoque: new FormControl<number | null>(0),
    tamanho_arquivo: new FormControl<number | null>(null),
  });

  ngOnInit(): void {
    this.atualizarValidadoresTipo();
    this.carregar();
  }

  carregar(nome = this.buscaNome): void {
    this.error = '';
    this.loadError = false;
    this.loading = true;
    this.productsApi.list(nome).subscribe({
      next: produtos => {
        this.produtos = produtos;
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

  tipoAlterado(): void {
    this.error = '';
    this.atualizarValidadoresTipo();
  }

  criar(): void {
    this.error = '';
    this.success = '';
    this.form.markAllAsTouched();
    if (this.form.invalid || this.saving) return;

    const valores = this.form.getRawValue();
    const body: Record<string, unknown> = {
      nome: valores.nome,
      preco: valores.preco,
      tipo: valores.tipo,
    };
    if (valores.tipo === 'FISICO') {
      body['peso'] = valores.peso;
      body['estoque'] = valores.estoque;
    } else {
      body['tamanho_arquivo'] = valores.tamanho_arquivo;
    }

    this.saving = true;
    this.productsApi.create(body).subscribe({
      next: () => {
        this.success = 'Produto criado.';
        this.form.reset({
          nome: '',
          preco: '',
          tipo: 'FISICO',
          peso: '',
          estoque: 0,
          tamanho_arquivo: null,
        });
        this.atualizarValidadoresTipo();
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
    if (control.hasError('pattern')) {
      if (campo === 'nome') return 'O nome não pode ficar vazio.';
      if (campo === 'estoque' || campo === 'tamanho_arquivo') {
        return 'Informe um número inteiro.';
      }
      return 'Informe um número com no máximo duas casas decimais.';
    }
    if (control.hasError('min')) {
      return campo === 'peso' || campo === 'tamanho_arquivo'
        ? 'O valor deve ser maior que zero.'
        : 'O valor não pode ser negativo.';
    }
    if (control.hasError('max')) return 'O valor excede o limite permitido.';
    if (control.hasError('maxlength')) return 'O nome excede 100 caracteres.';
    return '';
  }

  limparErroServidor(): void {
    this.error = '';
  }

  private atualizarValidadoresTipo(): void {
    const fisico = this.form.controls.tipo.value === 'FISICO';
    const { peso, estoque, tamanho_arquivo } = this.form.controls;

    if (fisico) {
      peso.setValidators([
        Validators.required,
        Validators.pattern(/^\d+(?:\.\d{1,2})?$/),
        Validators.min(0.01),
        Validators.max(99999999.99),
      ]);
      estoque.setValidators([
        Validators.required,
        Validators.pattern(/^\d+$/),
        Validators.min(0),
        Validators.max(2147483647),
      ]);
      tamanho_arquivo.clearValidators();
      tamanho_arquivo.setValue(null, { emitEvent: false });
    } else {
      tamanho_arquivo.setValidators([
        Validators.required,
        Validators.pattern(/^\d+$/),
        Validators.min(1),
        Validators.max(2147483647),
      ]);
      peso.clearValidators();
      peso.setValue('', { emitEvent: false });
      estoque.clearValidators();
      estoque.setValue(null, { emitEvent: false });
    }

    peso.updateValueAndValidity({ emitEvent: false });
    estoque.updateValueAndValidity({ emitEvent: false });
    tamanho_arquivo.updateValueAndValidity({ emitEvent: false });
  }

  private aplicarErrosServidor(error: unknown): void {
    for (const [campo, mensagem] of Object.entries(this.errors.fieldErrors(error))) {
      const control = this.form.get(campo);
      if (control) control.setErrors({ ...control.errors, server: mensagem });
    }
  }
}
