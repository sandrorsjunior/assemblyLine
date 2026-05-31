"""Cliente para comunicação com Ollama"""

from typing import Optional, Dict, Any
import json
import ollama
from langchain_ollama import ChatOllama
from langchain_core.language_models import BaseChatModel
from src.backend_api.core.config import settings
from src.backend_api.models.production import ProducaoPecasLangChain


class OllamaClient:
    """Cliente para gerenciar conexões com Ollama"""
    
    def __init__(self):
        self.model = settings.OLLAMA_MODEL
        self.temperature = settings.OLLAMA_TEMPERATURE
        self.num_predict = settings.OLLAMA_NUM_PREDICT
        self.host = settings.OLLAMA_HOST
        self._langchain_client: Optional[ChatOllama] = None
        
    @property
    def langchain_client(self) -> ChatOllama:
        """Obtém cliente LangChain (lazy loading)"""
        if self._langchain_client is None:
            self._langchain_client = ChatOllama(
                model=self.model,
                temperature=self.temperature,
                num_predict=self.num_predict,
                base_url=self.host
            )
        return self._langchain_client
    
    def get_structured_client(self) -> BaseChatModel:
        """Obtém cliente com structured output"""
        return self.langchain_client.with_structured_output(
            ProducaoPecasLangChain
        )
    
    async def process_with_ollama_direct(
        self, 
        prompt: str, 
        context: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Processa mensagem usando biblioteca ollama diretamente
        
        Args:
            prompt: Prompt formatado
            context: Contexto adicional
            
        Returns:
            Dict com resultado processado
        """
        try:
            response = ollama.chat(
                model=self.model,
                messages=[
                    {
                        'role': 'system', 
                        'content': 'Você retorna apenas JSON válido sem explicações extras.'
                    },
                    {
                        'role': 'user', 
                        'content': prompt
                    }
                ],
                options={
                    'temperature': self.temperature,
                    'num_predict': self.num_predict
                },
                format='json'  # Força formato JSON
            )
            
            return json.loads(response['message']['content'])
            
        except Exception as e:
            raise Exception(f"Erro ao processar com Ollama: {str(e)}")
    
    async def health_check(self) -> bool:
        """Verifica se Ollama está respondendo"""
        try:
            # CORREÇÃO 1: Acessa os modelos corretamente sem tentar serializar
            response = ollama.list()
            # Verifica se tem modelos e retorna True se conseguiu acessar
            return hasattr(response, 'models') or isinstance(response, dict)
        except Exception:
            return False


# Instância global do cliente
ollama_client = OllamaClient()