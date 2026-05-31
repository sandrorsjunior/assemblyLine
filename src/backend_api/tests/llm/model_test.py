#!/usr/bin/env python
"""Teste simples para verificar modelos Ollama"""

import ollama
import json

def main():
    print("🔍 Verificando conexão com Ollama...\n")
    
    try:
        # Testar listagem de modelos
        response = ollama.list()
        print("✅ Conectado ao Ollama!")
        print(f"📦 Resposta bruta: {json.dumps(response, indent=2)}\n")
        
        # Extrair modelos corretamente
        models = response.get('models', [])
        
        if not models:
            print("⚠️ Nenhum modelo encontrado!")
            print("Instale um modelo com: ollama pull gemma3:270m")
            return
        
        print("📦 Modelos instalados:")
        for model in models:
            # Acessar corretamente os campos
            model_name = model.get('name', model.get('model', 'desconhecido'))
            model_size = model.get('size', 0)
            size_gb = model_size / 1024 / 1024 / 1024
            
            print(f"  - {model_name} ({size_gb:.2f} GB)")
        
        print("\n" + "="*50)
        
        # Testar cada modelo com chat simples
        for model in models:
            model_name = model.get('name', model.get('model'))
            print(f"\n🧪 Testando modelo: {model_name}")
            
            try:
                # Teste simples sem format='json' primeiro
                response = ollama.chat(
                    model=model_name,
                    messages=[
                        {'role': 'user', 'content': 'Responda apenas: OK'}
                    ]
                )
                
                print(f"✅ Modelo {model_name} está funcionando!")
                print(f"Resposta: {response['message']['content']}")
                
                # Teste com JSON
                print(f"   Testando formato JSON...")
                response_json = ollama.chat(
                    model=model_name,
                    messages=[
                        {'role': 'system', 'content': 'Você responde apenas com JSON.'},
                        {'role': 'user', 'content': 'Retorne: {"teste": "funcionando"}'}
                    ],
                    format='json'
                )
                print(f"   ✅ JSON funcionou: {response_json['message']['content']}")
                
            except Exception as e:
                print(f"❌ Erro: {str(e)}")
        
        # Recomendar configuração
        print("\n" + "="*50)
        print("\n📝 Configure seu .env com:")
        
        first_model = models[0].get('name', models[0].get('model'))
        print(f"OLLAMA_MODEL={first_model}")
        
    except Exception as e:
        print(f"❌ Erro ao conectar ao Ollama: {e}")
        print("\nVerifique:")
        print("1. Ollama está rodando: sudo systemctl status ollama")
        print("2. Teste manual: ollama list")

if __name__ == "__main__":
    main()