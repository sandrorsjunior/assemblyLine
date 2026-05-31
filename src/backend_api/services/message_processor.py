"""Serviço de processamento de mensagens"""

from typing import Dict, Any
from src.backend_api.core.ollama_client import ollama_client
from src.backend_api.services.prompt_template import PROMPT_TEMPLATE, get_format_instructions
from src.backend_api.schemas.llm import ProducaoPecasResponse
from sources.LLM_Material import llm_material


class MessageProcessor:
    """Processador de mensagens usando Ollama"""
    
    @staticmethod
    async def process_with_langchain(
        mensagem: str, 
        contexto_adicional: str = ""
    ) -> ProducaoPecasResponse:
        """
        Processa mensagem usando LangChain com structured output
        
        Args:
            mensagem: Mensagem do cliente
            contexto_adicional: Contexto adicional
            
        Returns:
            ProducaoPecasResponse: Resposta estruturada
        """
        try:
            # Formatar prompt com instruções
            prompt = PROMPT_TEMPLATE.invoke({
                "mensagem": mensagem,
                "contexto": contexto_adicional if contexto_adicional else "Nenhum contexto adicional",
                "materiais": llm_material,
                "format_instructions": get_format_instructions()
            })
            
            # Obter cliente estruturado
            structured_llm = ollama_client.get_structured_client()
            
            # Processar mensagem
            resultado = structured_llm.invoke(prompt)
            
            # Converter para dicionário e validar
            resultado_dict = resultado.dict()
            
            return ProducaoPecasResponse(**resultado_dict)
            
        except Exception as e:
            raise Exception(f"Erro no processamento LangChain: {str(e)}")


# Instância global do processador
message_processor = MessageProcessor()