import os
import sys
import subprocess
from dotenv import load_dotenv

def main():
    # Carrega as variáveis do arquivo .env para o ambiente atual
    load_dotenv()
    
    # Busca a variável RUN_TESTS. Se não existir, assume 'False'
    # Converte para minúsculas para aceitar 'True', 'true', '1', etc.
    run_tests_str = os.getenv("RUN_TESTS", "False").lower()
    should_run_tests = run_tests_str in ("true", "1", "yes", "t")

    if should_run_tests:
        print("Flag 'RUN_TESTS=True' detectada no .env.")
        print("Executando suíte de testes com pytest...\n")
        
        # Executa o pytest como um subprocesso
        # sys.executable garante que estamos usando o mesmo Python do ambiente virtual (uv)
        result = subprocess.run([sys.executable, "-m", "pytest", "tests/", "-v", "--color=yes"])
        
        # Encerra o script com o mesmo código de saída dos testes (0 = Sucesso, 1 = Falha)
        sys.exit(result.returncode)
        
    else:
        print("Flag 'RUN_TESTS' é False ou não definida.")
        print("Iniciando o Coletor de Dados do CLP...\n")
        
        # Importa a função principal do seu projeto e a executa
        # Assumindo que seu main.py original foi movido para src/main.py ou similar,
        # ou se ele ainda está na raiz como main.py:
        try:
            import main
            main.main()
        except ImportError:
            print("Erro: Não foi possível encontrar o módulo 'main.py' para iniciar o projeto.")
            sys.exit(1)

if __name__ == "__main__":
    main()