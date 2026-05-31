"""Templates de prompts para o Ollama"""

from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import PydanticOutputParser
from src.backend_api.models.production import ProducaoPecasLangChain

# Inicializar parser
parser = PydanticOutputParser(pydantic_object=ProducaoPecasLangChain)

# Template principal
PROMPT_TEMPLATE = ChatPromptTemplate.from_messages([
    ("system", """Você é um assistente especializado em planejamento de produção industrial.
Sua tarefa é analisar a mensagem do usuário e determinar quais peças devem ser fabricadas.

Você DEVE retornar APENAS um JSON com EXATAMENTE esta estrutura:
{{
    "primeira_peca_id": NUMERO,
    "quantidade_primeira_peca": NUMERO,
    "segunda_peca_id": NUMERO,
    "quantidade_segunda_peca": NUMERO
}}

Regras importantes:
1. As quantidades devem ser números inteiros positivos (mínimo 1)
4. Baseie sua decisão nas necessidades descritas na mensagem e a caracteristica de cada peça, buscando otimizar a produção
3. Se a mensagem mencionar apenas um tipo de peça, distribua a produção entre duas peças relacionadas
5. Use as seguintes Ids disponíveis: 16, 32
"""),
    ("system", """Materiais disponíveis: {materiais}"""),
    ("human", """Mensagem do cliente: {mensagem}

Contexto adicional: {contexto}

{format_instructions}
""")
])


def get_format_instructions() -> str:
    """Retorna instruções de formatação do parser"""
    return parser.get_format_instructions()