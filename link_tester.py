import pandas as pd
from urllib.parse import urlparse
import time
from typing import Dict, List
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, WebDriverException
import warnings
import signal
import sys
import os
warnings.filterwarnings('ignore')

class LinkTester:
    def __init__(self, timeout=10, max_retries=2, headless=False):
        """
        Inicializa o testador de links
        
        Args:
            timeout: Tempo máximo de espera por resposta (segundos)
            max_retries: Número máximo de tentativas em caso de falha
            headless: Se True, roda sem interface gráfica (mais rápido)
        """
        self.timeout = timeout
        self.max_retries = max_retries
        self.headless = headless
        self.driver = None
        self.interrupted = False
        
    def normalize_url(self, url: str) -> str:
        """Normaliza a URL adicionando http:// se necessário"""
        url = url.strip()
        if not url.startswith(('http://', 'https://')):
            url = 'https://' + url
        return url
    
    def _setup_driver(self):
        """Configura o navegador Selenium"""
        try:
            chrome_options = Options()
            
            if self.headless:
                chrome_options.add_argument('--headless=new')
            
            # Opções para melhor compatibilidade
            chrome_options.add_argument('--no-sandbox')
            chrome_options.add_argument('--disable-dev-shm-usage')
            chrome_options.add_argument('--disable-gpu')
            chrome_options.add_argument('--window-size=1920,1080')
            chrome_options.add_argument('--ignore-certificate-errors')
            chrome_options.add_argument('--ignore-ssl-errors')
            chrome_options.add_argument('--disable-blink-features=AutomationControlled')
            chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
            chrome_options.add_experimental_option('useAutomationExtension', False)
            
            # Desabilita logs desnecessários
            chrome_options.add_experimental_option('excludeSwitches', ['enable-logging'])
            chrome_options.add_argument('--log-level=3')
            
            self.driver = webdriver.Chrome(options=chrome_options)
            self.driver.set_page_load_timeout(self.timeout)
            
            print("✅ Navegador Chrome iniciado\n")
            
        except Exception as e:
            print(f"❌ Erro ao iniciar navegador: {e}")
            print("💡 Certifique-se de ter o Chrome e chromedriver instalados")
            raise
    
    def _close_driver(self):
        """Fecha o navegador"""
        if self.driver:
            try:
                self.driver.quit()
                print("\n✅ Navegador fechado")
            except:
                pass
            finally:
                self.driver = None
    
    def _check_driver_alive(self) -> bool:
        """Verifica se o navegador ainda está aberto"""
        if not self.driver:
            return False
        try:
            # Tenta pegar o título da janela atual
            _ = self.driver.window_handles
            return True
        except:
            return False
    
    def test_link(self, url: str) -> Dict:
        """
        Testa um link abrindo no navegador e retorna informações detalhadas
        
        Returns:
            Dict com: url_original, status, codigo_http, mensagem, url_redirecionado, tempo_resposta
        """
        # Verifica se foi interrompido
        if self.interrupted:
            return None
        
        # Verifica se o navegador ainda está aberto
        if not self._check_driver_alive():
            print("\n❌ Navegador foi fechado manualmente!")
            self.interrupted = True
            return None
        
        url = self.normalize_url(url)
        result = {
            'url_original': url,
            'status': '',
            'codigo_http': None,
            'mensagem': '',
            'url_redirecionado': None,
            'tempo_resposta_ms': None,
            'titulo_pagina': None
        }
        
        for attempt in range(self.max_retries):
            try:
                start_time = time.time()
                
                # Abre a URL no navegador
                self.driver.get(url)
                
                elapsed_time = (time.time() - start_time) * 1000
                result['tempo_resposta_ms'] = round(elapsed_time, 2)
                
                # Pega a URL final (após redirecionamentos)
                final_url = self.driver.current_url
                
                # Pega o título da página
                try:
                    result['titulo_pagina'] = self.driver.title
                except:
                    result['titulo_pagina'] = 'N/A'
                
                # Verifica se houve redirecionamento
                if final_url != url:
                    # Remove trailing slashes para comparação mais justa
                    url_clean = url.rstrip('/')
                    final_url_clean = final_url.rstrip('/')
                    
                    if url_clean != final_url_clean:
                        result['url_redirecionado'] = final_url
                        
                        # Verifica se redirecionou para outro domínio
                        from urllib.parse import urlparse
                        original_domain = urlparse(url).netloc
                        final_domain = urlparse(final_url).netloc
                        
                        # Detecta redirecionamentos para login/autenticação
                        if 'login.microsoftonline.com' in final_url or 'login.microsoft.com' in final_url:
                            result['status'] = 'AUTENTICAÇÃO MICROSOFT'
                            result['mensagem'] = f'Site requer autenticação Microsoft (SSO/Azure AD)'
                        elif 'accounts.google.com' in final_url:
                            result['status'] = 'AUTENTICAÇÃO GOOGLE'
                            result['mensagem'] = f'Site requer autenticação Google'
                        elif original_domain != final_domain and original_domain not in final_domain and final_domain not in original_domain:
                            result['status'] = 'REDIRECIONADO (DOMÍNIO DIFERENTE)'
                            result['mensagem'] = f'Redirecionou para outro domínio: {final_domain}'
                        else:
                            result['status'] = 'REDIRECIONADO'
                            result['mensagem'] = f'Site redirecionou internamente'
                
                # Verifica se é uma página de erro 404
                page_source = self.driver.page_source.lower()
                title_lower = result['titulo_pagina'].lower() if result['titulo_pagina'] else ''
                
                if ('404' in title_lower or 'not found' in title_lower or 
                    'página não encontrada' in page_source or '404' in page_source[:2000]):
                    result['status'] = 'ERRO 404'
                    result['codigo_http'] = 404
                    result['mensagem'] = 'Página não encontrada (404 detectado no conteúdo)'
                    
                elif 'access denied' in title_lower or '403' in title_lower or 'forbidden' in title_lower:
                    result['status'] = 'ERRO 403'
                    result['codigo_http'] = 403
                    result['mensagem'] = 'Acesso proibido/negado'
                    
                elif 'error' in title_lower or 'erro' in title_lower:
                    result['status'] = 'ERRO'
                    result['mensagem'] = f'Página com erro detectado: {result["titulo_pagina"]}'
                    
                elif not result['status']:  # Se não foi marcado como redirecionado
                    result['status'] = 'SUCESSO'
                    result['codigo_http'] = 200
                    result['mensagem'] = f'Site abriu normalmente - "{result["titulo_pagina"]}"'
                
                return result
                
            except TimeoutException:
                result['status'] = 'TIMEOUT'
                result['mensagem'] = f'Site não carregou em {self.timeout}s'
                if attempt < self.max_retries - 1:
                    print(f"   ⚠️  Tentando novamente ({attempt + 2}/{self.max_retries})...")
                    time.sleep(2)
                    continue
                    
            except WebDriverException as e:
                error_msg = str(e).lower()
                
                # Verifica se o navegador foi fechado
                if 'invalid session id' in error_msg or 'no such window' in error_msg or 'chrome not reachable' in error_msg:
                    print("\n❌ Navegador foi fechado!")
                    self.interrupted = True
                    return None
                
                if 'net::err_name_not_resolved' in error_msg or 'dns' in error_msg:
                    result['status'] = 'DOMÍNIO NÃO EXISTE'
                    result['mensagem'] = 'Domínio não pode ser resolvido (não existe)'
                    return result
                    
                elif 'net::err_connection_refused' in error_msg:
                    result['status'] = 'CONEXÃO RECUSADA'
                    result['mensagem'] = 'Servidor recusou a conexão'
                    return result
                    
                elif 'net::err_connection_timed_out' in error_msg:
                    result['status'] = 'TIMEOUT DE CONEXÃO'
                    result['mensagem'] = 'Tempo esgotado ao tentar conectar'
                    return result
                    
                elif 'net::err_ssl' in error_msg or 'certificate' in error_msg:
                    result['status'] = 'ERRO SSL'
                    result['mensagem'] = 'Problema com certificado SSL/HTTPS'
                    return result
                    
                elif 'net::err_' in error_msg:
                    result['status'] = 'ERRO DE REDE'
                    result['mensagem'] = f'Erro de rede: {error_msg[:100]}'
                    return result
                else:
                    result['status'] = 'ERRO DO NAVEGADOR'
                    result['mensagem'] = f'Erro ao acessar: {str(e)[:150]}'
                    if attempt < self.max_retries - 1:
                        time.sleep(2)
                        continue
                    
            except Exception as e:
                result['status'] = 'ERRO DESCONHECIDO'
                result['mensagem'] = f'Erro inesperado: {str(e)[:100]}'
                if attempt < self.max_retries - 1:
                    time.sleep(2)
                    continue
        
        return result
    
    def test_links_from_file(self, input_file: str, output_file: str = 'resultados.xlsx', delay: float = 0.5):
        """
        Lê links de um arquivo e testa todos
        
        Args:
            input_file: Arquivo txt com links (um por linha)
            output_file: Arquivo de saída (.xlsx ou .csv)
            delay: Pausa entre requisições (para não sobrecarregar servidores)
        """
        print(f"📖 Lendo links de: {input_file}")
        
        # Lê o arquivo
        try:
            with open(input_file, 'r', encoding='utf-8') as f:
                urls = [line.strip() for line in f if line.strip() and not line.startswith('#')]
        except FileNotFoundError:
            print(f"❌ Arquivo não encontrado: {input_file}")
            return
        except Exception as e:
            print(f"❌ Erro ao ler arquivo: {e}")
            return
        
        if not urls:
            print("❌ Nenhum link encontrado no arquivo")
            return
        
        print(f"🔍 Encontrados {len(urls)} links para testar\n")
        
        # Inicia o navegador
        self._setup_driver()
        
        results = []
        
        try:
            # Testa cada link
            for i, url in enumerate(urls, 1):
                # Verifica se foi interrompido
                if self.interrupted:
                    print("\n⚠️  Script interrompido!\n")
                    break
                
                print(f"[{i}/{len(urls)}] Testando: {url[:60]}... (Ctrl+C para cancelar)")
                
                try:
                    result = self.test_link(url)
                    
                    # Se retornou None, significa que foi interrompido
                    if result is None:
                        break
                    
                    results.append(result)
                    
                    # Mostra resultado
                    status_emoji = {
                        'SUCESSO': '✅',
                        'REDIRECIONADO': '🔄',
                        'REDIRECIONADO (DOMÍNIO DIFERENTE)': '🔀',
                        'AUTENTICAÇÃO MICROSOFT': '🔐',
                        'AUTENTICAÇÃO GOOGLE': '🔐',
                        'ERRO 404': '❌',
                        'TIMEOUT': '⏱️',
                        'ERRO DE CONEXÃO': '🔌',
                    }.get(result['status'], '⚠️')
                    
                    if 'AUTENTICAÇÃO' in result['status']:
                            print(f"   💡 Este site requer login corporativo - o redirecionamento é esperado")
                    print(f"   {status_emoji} {result['status']}: {result['mensagem']}")
                    if result['url_redirecionado']:
                        print(f"   ↪️  Redirecionado para: {result['url_redirecionado']}")
                    print()
                    
                    # Pausa entre requisições
                    if i < len(urls):
                        time.sleep(delay)
                
                except KeyboardInterrupt:
                    self.interrupted = True
                    raise
        
        except KeyboardInterrupt:
            print("\n\n⚠️  Cancelado pelo usuário (Ctrl+C)! Salvando resultados parciais...\n")
            self.interrupted = True
        
        finally:
            # Fecha o navegador
            self._close_driver()
        
        # Salva resultados (mesmo que tenha sido cancelado)
        if results:
            self._save_results(results, output_file)
            self._print_summary(results)
        else:
            print("❌ Nenhum resultado para salvar.")
    
    def _save_results(self, results: List[Dict], output_file: str):
        """Salva resultados em arquivo Excel ou CSV"""
        df = pd.DataFrame(results)
        
        # Reordena colunas
        column_order = ['url_original', 'status', 'codigo_http', 'mensagem', 'url_redirecionado', 'titulo_pagina', 'tempo_resposta_ms']
        df = df[column_order]
        
        try:
            if output_file.endswith('.xlsx'):
                df.to_excel(output_file, index=False, engine='openpyxl')
            elif output_file.endswith('.csv'):
                df.to_csv(output_file, index=False, encoding='utf-8-sig')
            else:
                output_file += '.xlsx'
                df.to_excel(output_file, index=False, engine='openpyxl')
            
            print(f"💾 Resultados salvos em: {output_file}")
        except Exception as e:
            # Tenta salvar como CSV se falhar com Excel
            csv_file = output_file.replace('.xlsx', '.csv')
            df.to_csv(csv_file, index=False, encoding='utf-8-sig')
            print(f"💾 Resultados salvos em: {csv_file}")
    
    def _print_summary(self, results: List[Dict]):
        """Imprime resumo dos resultados"""
        print("\n" + "="*60)
        print("📊 RESUMO DOS TESTES")
        print("="*60)
        
        total = len(results)
        status_counts = {}
        
        for result in results:
            status = result['status']
            status_counts[status] = status_counts.get(status, 0) + 1
        
        print(f"\n✅ Total de links testados: {total}")
        print("\n📈 Distribuição por status:")
        for status, count in sorted(status_counts.items(), key=lambda x: x[1], reverse=True):
            percentage = (count / total) * 100
            print(f"   {status}: {count} ({percentage:.1f}%)")
        
        redirected = sum(1 for r in results if r['url_redirecionado'])
        if redirected:
            print(f"\n🔄 Links com redirecionamento: {redirected}")
        
        print("="*60 + "\n")


def main():
    """Função principal"""
    # Limpa a tela
    os.system('cls' if os.name == 'nt' else 'clear')
    
    print("="*60)
    print("🔗 TESTADOR DE LINKS - VERSÃO INTELIGENTE")
    print("="*60 + "\n")
    
    # Descobre o diretório onde o executável está rodando
    if getattr(sys, 'frozen', False):
        # Se estiver rodando como executável (PyInstaller)
        app_dir = os.path.dirname(sys.executable)
    else:
        # Se estiver rodando como script Python normal
        app_dir = os.path.dirname(os.path.abspath(__file__))
    
    # Muda o diretório de trabalho para onde o executável está
    os.chdir(app_dir)
    
    print(f"📂 Pasta de trabalho: {app_dir}\n")
    
    # Verifica se o arquivo links.txt existe
    input_file = 'links.txt'
    input_path = os.path.join(app_dir, input_file)
    
    if not os.path.exists(input_path):
        print(f"❌ ERRO: Arquivo '{input_file}' não encontrado!")
        print(f"💡 Crie um arquivo 'links.txt' na mesma pasta deste programa")
        print(f"   Caminho esperado: {input_path}")
        print(f"   com os links que deseja testar (um por linha).\n")
        input("Pressione ENTER para sair...")
        sys.exit(1)
    
    # Configura o testador
    tester = LinkTester(
        timeout=10,      # 10 segundos de timeout
        max_retries=2,   # Tenta 2 vezes em caso de falha
        headless=False   # False = mostra o navegador | True = invisível (mais rápido)
    )
    
    # Handler para Ctrl+C
    def signal_handler(sig, frame):
        print("\n\n⚠️  Interrompendo... Aguarde o fechamento do navegador...\n")
        tester.interrupted = True
    
    signal.signal(signal.SIGINT, signal_handler)
    
    # Nome do arquivo de saída (também no diretório do executável)
    output_file = os.path.join(app_dir, 'resultados_links.xlsx')
    
    try:
        # Testa os links
        tester.test_links_from_file(
            input_file=input_path,
            output_file=output_file,
            delay=0.5  # Pausa de 0.5s entre cada requisição
        )
        
        print("\n" + "="*60)
        print("✅ TESTE CONCLUÍDO COM SUCESSO!")
        print("="*60)
        print(f"\n📁 Resultados salvos em: {output_file}")
        print(f"📂 Localização: {os.path.abspath(output_file)}\n")
        
    except Exception as e:
        print(f"\n\n❌ ERRO DURANTE EXECUÇÃO: {e}\n")
        import traceback
        traceback.print_exc()
    
    finally:
        # Pausa no final para o usuário ver os resultados
        print("\n" + "="*60)
        input("Pressione ENTER para fechar...")


if __name__ == '__main__':
    main()
    
    # Nome do arquivo de entrada
    input_file = 'links.txt'
    output_file = 'resultados_links.xlsx'
    
    # Testa os links
    tester.test_links_from_file(
        input_file=input_file,
        output_file=output_file,
        delay=0.5  # Pausa de 0.5s entre cada requisição
    )


if __name__ == '__main__':
    main()
