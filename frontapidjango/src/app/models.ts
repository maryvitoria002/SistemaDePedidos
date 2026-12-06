export interface Produto {
  id: string;
  nome: string;
  preco: string;
  tipo: 'FISICO' | 'DIGITAL';
  estoque: number | null;
  tamanho_arquivo: number | null;
  peso: string | null;
}

export interface Cliente {
  id: string;
  nome: string;
  cpf: string;
  email: string;
  telefone: string;
  tipo: 'COMUM' | 'VIP';
}

export interface Pedido {
  id: string;
  cliente: string;
  status: 'CRIADO' | 'PAGO' | 'CANCELADO';
  produtos: string[];
  itens?: PedidoItem[];
  valor_total: string;
  percentual_desconto_comercial: string;
  valor_desconto_comercial: string;
  valor_com_desconto: string;
  ajuste_pagamento: string;
  valor_final: string;
  status_pagamento: 'PENDENTE' | 'PAGO' | 'CANCELADO';
  forma_pagamento: 'PIX' | 'CARTAO_CREDITO' | 'BOLETO' | null;
  valor_pago: string;
}

export interface PedidoOrcamento {
  valor_total: string;
  percentual_desconto_comercial: string;
  valor_desconto_comercial: string;
  valor_com_desconto: string;
  forma_pagamento: 'PIX' | 'CARTAO_CREDITO' | 'BOLETO';
  ajuste_pagamento: string;
  valor_final: string;
  itens: PedidoItem[];
}

export interface PaginatedResponse<T> {
  count: number;
  next: string | null;
  previous: string | null;
  results: T[];
}

export interface PedidoItem {
  produto: string;
  nome_produto?: string;
  quantidade: number;
  preco_unitario?: string;
  valor_total?: string;
}
