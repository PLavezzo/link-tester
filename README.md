# 🔗 Testador Inteligente de Links

Script Python para testar links em massa e exportar resultados detalhados.

## 📋 Funcionalidades

✅ **Testa múltiplos cenários:**
- Sites que abrem normalmente (200)
- Erros 404 e outros códigos HTTP
- Redirecionamentos (captura URL final)
- Timeouts
- Erros de conexão
- Problemas SSL
- Domínios inexistentes
- URLs inválidas

✅ **Recursos inteligentes:**
- Normaliza URLs automaticamente (adiciona https:// se necessário)
- Tenta novamente em caso de falhas temporárias
- User-Agent customizado para evitar bloqueios
- Pausa entre requisições para não sobrecarregar servidores
- Tempo de resposta em milissegundos

✅ **Exportação completa:**
- Planilha Excel (.xlsx) ou CSV
- Colunas: URL Original, Status, Código HTTP, Mensagem, URL Redirecionado, Tempo de Resposta
- Resumo estatístico no terminal

## 🚀 Como Usar

### 1. Instalar dependências
```bash
pip install -r requirements.txt
```

### 2. Preparar arquivo de links
Crie ou edite o arquivo `links.txt` com seus links (um por linha):
```
https://www.exemplo.com
http://outrosite.com.br
siteseemprotocolo.com
```

### 3. Executar o script
```bash
python link_tester.py
```

### 4. Ver resultados
O script gera:
- `resultados_links.xlsx` - Planilha com todos os resultados
- Resumo no terminal com estatísticas

## ⚙️ Configurações

Você pode ajustar no código:
- `timeout`: Tempo máximo de espera (padrão: 10s)
- `max_retries`: Tentativas em caso de falha (padrão: 2)
- `delay`: Pausa entre requisições (padrão: 0.5s)
- `input_file`: Nome do arquivo de entrada
- `output_file`: Nome do arquivo de saída

## 📊 Exemplo de Saída

```
[1/10] Testando: https://www.google.com...
   ✅ SUCESSO: Site acessível e funcionando normalmente

[2/10] Testando: http://google.com...
   🔄 REDIRECIONADO: Redirecionado de http://google.com para https://www.google.com/ (1 saltos)
   ↪️  Redirecionado para: https://www.google.com/

[3/10] Testando: https://www.google.com/paginaqueNaoexiste...
   ❌ ERRO 404: Página não encontrada
```

## 🛡️ Status Detectados

- **SUCESSO**: Site carrega normalmente (200)
- **REDIRECIONADO**: Site redireciona para outro endereço
- **ERRO 404**: Página não encontrada
- **ERRO 403**: Acesso proibido
- **ERRO 500/502/503**: Erros do servidor
- **TIMEOUT**: Tempo limite excedido
- **ERRO DE CONEXÃO**: Falha ao conectar
- **ERRO SSL**: Problema com certificado
- **URL INVÁLIDA**: Formato incorreto

## 💡 Dicas

- Adicione `#` no início de uma linha no links.txt para comentários
- O script detecta automaticamente redirecionamentos múltiplos
- Funciona com URLs com ou sem protocolo (http/https)
- Trata certificados SSL inválidos sem travar
