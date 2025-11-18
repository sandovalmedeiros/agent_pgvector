# crewai_service.py
"""
Serviço CrewAI - Lógica de negócio separada da interface
Responsável por toda a orquestração dos agentes inteligentes
"""

import os
from datetime import datetime
from typing import Dict, Any, Optional, Callable
from dataclasses import dataclass
import logging

from dotenv import load_dotenv
import psycopg2
from openai import OpenAI
from crewai import Agent, Task, Crew

# Configurar logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# === Configurações ===
@dataclass
class CrewAIConfig:
    """Configurações do sistema CrewAI"""
    openai_api_key: str
    database_url: str
    top_k: int = 5
    schema_name: str = "docs_pdf"
    table_name: str = "documentos"
    embedding_model: str = "text-embedding-ada-002"
    max_iterations: int = 3
    memory_enabled: bool = True

class DatabaseService:
    """Serviço de acesso ao banco de dados"""
    
    def __init__(self, config: CrewAIConfig):
        self.config = config
        self.db_url = self._normalize_url(config.database_url)
    
    def _normalize_url(self, url: str) -> str:
        """Normaliza URL do banco para psycopg2"""
        if url.startswith("postgresql+psycopg2://"):
            return url.replace("postgresql+psycopg2://", "postgresql://")
        return url
    
    def buscar_similares(self, texto_consulta: str, client: OpenAI, top_k: int = None) -> str:
        """Executa busca vetorial no PostgreSQL"""
        
        if top_k is None:
            top_k = self.config.top_k
        
        try:
            logger.info(f"Executando busca vetorial para: {texto_consulta[:50]}...")
            
            # Gerar embedding
            embedding = client.embeddings.create(
                model=self.config.embedding_model,
                input=texto_consulta
            ).data[0].embedding
            
            # Conectar ao banco
            conn = psycopg2.connect(self.db_url)
            cur = conn.cursor()
            
            # Query com estrutura correta
            full_table_name = f"{self.config.schema_name}.{self.config.table_name}"
            
            cur.execute(f"""
                SELECT texto, 1 - (embedding <=> %s::vector) AS similaridade, nome_arquivo
                FROM {full_table_name}
                WHERE embedding IS NOT NULL
                ORDER BY embedding <=> %s::vector
                LIMIT %s
            """, (f"[{','.join(map(str, embedding))}]", 
                  f"[{','.join(map(str, embedding))}]", 
                  top_k))
            
            resultados = cur.fetchall()
            cur.close()
            conn.close()
            
            if not resultados:
                return "Nenhum documento encontrado na base de dados."
            
            # Formatar resultados
            documentos_formatados = []
            for texto, similaridade, nome_arquivo in resultados:
                texto_resumido = texto[:200] + "..." if len(texto) > 200 else texto
                documentos_formatados.append(
                    f"- {texto_resumido} (similaridade: {similaridade:.3f}) [Arquivo: {nome_arquivo}]"
                )
            
            resultado = "\n\n".join(documentos_formatados)
            logger.info(f"Encontrados {len(resultados)} documentos similares")
            
            return resultado
            
        except Exception as e:
            error_msg = f"Erro na busca vetorial: {str(e)}"
            logger.error(error_msg)
            return error_msg
    
    def get_database_stats(self) -> Dict[str, Any]:
        """Obtém estatísticas do banco de dados"""
        try:
            conn = psycopg2.connect(self.db_url)
            cur = conn.cursor()
            
            full_table_name = f"{self.config.schema_name}.{self.config.table_name}"
            
            # Total de documentos
            cur.execute(f"SELECT COUNT(*) FROM {full_table_name}")
            total = cur.fetchone()[0]
            
            # Documentos com embedding
            cur.execute(f"SELECT COUNT(*) FROM {full_table_name} WHERE embedding IS NOT NULL")
            com_embedding = cur.fetchone()[0]
            
            cur.close()
            conn.close()
            
            return {
                "total_documentos": total,
                "com_embedding": com_embedding,
                "sem_embedding": total - com_embedding,
                "status": "conectado"
            }
            
        except Exception as e:
            logger.error(f"Erro ao obter estatísticas: {e}")
            return {
                "total_documentos": 0,
                "com_embedding": 0,
                "sem_embedding": 0,
                "status": f"erro: {str(e)}"
            }

class AgentFactory:
    """Factory para criação de agentes especializados"""
    
    @staticmethod
    def create_coordenador(tema_pesquisa: str) -> Agent:
        """Cria agente coordenador"""
        return Agent(
            role="Coordenador de Pesquisa",
            goal=f"Coordenar pesquisa abrangente sobre: '{tema_pesquisa}'",
            backstory="""
            Líder estratégico experiente em coordenação de equipes multidisciplinares.
            Especialista em definir escopos de pesquisa e estabelecer diretrizes claras
            para maximizar a eficiência e qualidade dos resultados.
            """,
            verbose=True,
            memory=False
        )
    
    @staticmethod
    def create_pesquisador(tema_pesquisa: str) -> Agent:
        """Cria agente pesquisador"""
        return Agent(
            role="Pesquisador Especialista",
            goal=f"Executar busca vetorial abrangente sobre: '{tema_pesquisa}'",
            backstory="""
            Especialista em recuperação de informação com domínio avançado em:
            - Sistemas de busca vetorial e embeddings semânticos
            - Análise de relevância e similaridade de documentos
            - Estratégias de busca otimizada em bases PostgreSQL
            - Interpretação de métricas de similaridade
            
            Capaz de encontrar documentos altamente relevantes usando técnicas
            de busca semântica avançada e análise de embeddings.
            """,
            verbose=True,
            memory=True
        )
    
    @staticmethod
    def create_redator(tema_pesquisa: str) -> Agent:
        """Cria agente redator"""
        return Agent(
            role="Redator Científico Especializado",
            goal=f"Criar relatório estruturado sobre: '{tema_pesquisa}' baseado exclusivamente nos documentos encontrados",
            backstory="""
            Jornalista científico com expertise em:
            - Síntese de informações técnicas complexas
            - Redação acadêmica e científica
            - Estruturação lógica de conteúdo
            - Análise crítica de documentos
            
            Especializado em transformar resultados de pesquisa vetorial em
            narrativas coerentes, informativas e cientificamente rigorosas.
            """,
            verbose=True,
            memory=True
        )
    
    @staticmethod
    def create_revisor() -> Agent:
        """Cria agente revisor"""
        return Agent(
            role="Revisor Editorial Técnico",
            goal="Aprimorar qualidade, coesão e precisão técnica mantendo fidelidade aos dados",
            backstory="""
            Editor técnico com formação em linguística e experiência em:
            - Revisão de conteúdo científico e técnico
            - Correção linguística e estilística
            - Melhoria de coesão textual
            - Verificação de precisão factual
            
            Foco na excelência linguística sem alterar o conteúdo substantivo.
            """,
            verbose=True,
            memory=True
        )
    
    @staticmethod
    def create_publicador() -> Agent:
        """Cria agente publicador"""
        return Agent(
            role="Gestor de Publicação Digital",
            goal="Formatar e finalizar conteúdo com excelência profissional",
            backstory="""
            Especialista em apresentação de conteúdo técnico-científico com foco em:
            - Formatação profissional de documentos
            - Estruturação visual e hierárquica
            - Otimização da experiência de leitura
            - Padrões de publicação científica
            
            Garante apresentação final impecável e profissional.
            """,
            verbose=True,
            memory=False
        )

class TaskFactory:
    """Factory para criação de tarefas especializadas"""
    
    @staticmethod
    def create_coordenacao_task(tema_pesquisa: str, coordenador: Agent) -> Task:
        """Cria tarefa de coordenação"""
        return Task(
            description=f"""
            Coordenar pesquisa abrangente sobre: "{tema_pesquisa}"
            
            Responsabilidades:
            1. Definir escopo detalhado da pesquisa
            2. Estabelecer objetivos claros e mensuráveis
            3. Criar diretrizes para a equipe
            4. Validar alinhamento com o tema proposto
            
            Entregável: Plano de pesquisa estruturado e diretrizes claras.
            """,
            expected_output=f"Coordenação estabelecida para pesquisa abrangente sobre: {tema_pesquisa}",
            agent=coordenador
        )
    
    @staticmethod
    def create_pesquisa_task(tema_pesquisa: str, pesquisador: Agent) -> Task:
        """Cria tarefa de pesquisa"""
        return Task(
            description=f"""
            Executar busca vetorial abrangente sobre: "{tema_pesquisa}"
            
            Metodologia:
            1. Realizar busca semântica na base vetorial PostgreSQL
            2. Analisar relevância dos documentos por similaridade
            3. Selecionar documentos mais pertinentes (similaridade > 0.7)
            4. Organizar resultados por ordem de relevância
            5. Identificar padrões e temas recorrentes
            6. Compilar síntese dos principais achados
            
            Critério de qualidade: Encontrar documentos altamente relevantes
            que forneçam base sólida para análise do tema.
            """,
            expected_output="Relatório detalhado com documentos encontrados, organizados por relevância, incluindo análise de padrões e síntese dos achados principais",
            agent=pesquisador
        )
    
    @staticmethod
    def create_redacao_task(tema_pesquisa: str, redator: Agent, pesquisa_task: Task) -> Task:
        """Cria tarefa de redação"""
        return Task(
            description=f"""
            Criar relatório científico estruturado sobre: "{tema_pesquisa}"
            
            REGRA FUNDAMENTAL: Basear-se EXCLUSIVAMENTE nos documentos encontrados na busca vetorial.
            
            Estrutura obrigatória:
            1. **Resumo Executivo** (100 palavras)
               - Síntese dos principais achados
               - Conclusões mais relevantes
            
            2. **Introdução** (150 palavras)
               - Contextualização do tema
               - Relevância baseada nos documentos
            
            3. **Análise dos Documentos** (300 palavras)
               - Principais achados da busca vetorial
               - Padrões identificados nos documentos
               - Evidências encontradas
            
            4. **Síntese e Implicações** (150 palavras)
               - Integração dos achados
               - Implicações dos resultados
            
            5. **Conclusões** (100 palavras)
               - Síntese final baseada exclusivamente nos dados
               - Limitações identificadas
            
            Requisitos:
            - Linguagem técnica mas acessível
            - Citações implícitas dos documentos
            - Rigor científico
            - Coerência argumentativa
            """,
            expected_output="Relatório científico de 700-800 palavras, estruturado conforme especificado, baseado exclusivamente nos documentos da busca vetorial",
            agent=redator,
            context=[pesquisa_task]
        )
    
    @staticmethod
    def create_revisao_task(revisor: Agent, redacao_task: Task) -> Task:
        """Cria tarefa de revisão"""
        return Task(
            description="""
            Revisar e aprimorar o relatório científico garantindo excelência editorial
            
            Focos de revisão:
            1. **Qualidade Linguística**
               - Correção gramatical e ortográfica
               - Precisão terminológica
               - Clareza e fluidez textual
            
            2. **Estrutura e Coerência**
               - Organização lógica das ideias
               - Transições entre seções
               - Consistência argumentativa
            
            3. **Rigor Científico**
               - Verificação de afirmações
               - Precisão das interpretações
               - Adequação do tom acadêmico
            
            4. **Apresentação**
               - Formatação consistente
               - Hierarquia clara de informações
               - Legibilidade otimizada
            
            Critério: Manter 100% de fidelidade ao conteúdo substantivo
            enquanto aprimora forma e apresentação.
            """,
            expected_output="Relatório científico revisado com excelente qualidade linguística, estrutura impecável e rigor acadêmico, mantendo total fidelidade aos dados da busca vetorial",
            agent=revisor,
            context=[redacao_task]
        )
    
    @staticmethod
    def create_publicacao_task(publicador: Agent, revisao_task: Task) -> Task:
        """Cria tarefa de publicação"""
        return Task(
            description="""
            Finalizar e formatar o relatório para apresentação profissional
            
            Responsabilidades:
            1. **Formatação Final**
               - Aplicar padrões de apresentação profissional
               - Estruturar hierarquia visual clara
               - Otimizar legibilidade
            
            2. **Elementos de Apresentação**
               - Título impactante e descritivo
               - Subtítulos informativos
               - Formatação consistente
            
            3. **Controle de Qualidade**
               - Verificação final de formatação
               - Consistência de estilo
               - Adequação para publicação
            
            4. **Metadados**
               - Informações de autoria (sistema)
               - Data e hora de geração
               - Identificação da metodologia
            
            Entregável: Documento final pronto para distribuição e uso.
            """,
            expected_output="Relatório científico formatado profissionalmente, pronto para publicação, com excelente apresentação visual e estrutura otimizada para leitura",
            agent=publicador,
            context=[revisao_task]
        )

class CrewAIService:
    """Serviço principal para orquestração do CrewAI"""
    
    def __init__(self, config: CrewAIConfig):
        self.config = config
        self.openai_client = OpenAI(api_key=config.openai_api_key)
        self.db_service = DatabaseService(config)
        self.agent_factory = AgentFactory()
        self.task_factory = TaskFactory()
        
        logger.info("CrewAI Service inicializado")
    
    def create_search_function(self, tema_pesquisa: str) -> Callable[[str], str]:
        """Cria função de busca específica para o tema"""
        
        def buscar_documentos(consulta: str = None) -> str:
            """Função de busca personalizada para o pesquisador"""
            if consulta is None:
                consulta = tema_pesquisa
            
            return self.db_service.buscar_similares(
                consulta, 
                self.openai_client, 
                self.config.top_k
            )
        
        return buscar_documentos
    
    def execute_research(self, tema_pesquisa: str, progress_callback: Optional[Callable] = None) -> Dict[str, Any]:
        """Executa pesquisa completa com CrewAI"""
        
        try:
            logger.info(f"Iniciando pesquisa CrewAI para: {tema_pesquisa}")
            
            if progress_callback:
                progress_callback("Criando agentes especializados...", 0.1)
            
            # Criar agentes
            coordenador = self.agent_factory.create_coordenador(tema_pesquisa)
            pesquisador = self.agent_factory.create_pesquisador(tema_pesquisa)
            redator = self.agent_factory.create_redator(tema_pesquisa)
            revisor = self.agent_factory.create_revisor()
            publicador = self.agent_factory.create_publicador()
            
            if progress_callback:
                progress_callback("Configurando tarefas especializadas...", 0.2)
            
            # Criar tarefas
            task_coordenacao = self.task_factory.create_coordenacao_task(tema_pesquisa, coordenador)
            task_pesquisa = self.task_factory.create_pesquisa_task(tema_pesquisa, pesquisador)
            task_redacao = self.task_factory.create_redacao_task(tema_pesquisa, redator, task_pesquisa)
            task_revisao = self.task_factory.create_revisao_task(revisor, task_redacao)
            task_publicacao = self.task_factory.create_publicacao_task(publicador, task_revisao)
            
            if progress_callback:
                progress_callback("Inicializando equipe colaborativa...", 0.3)
            
            # Criar Crew
            crew = Crew(
                agents=[coordenador, pesquisador, redator, revisor, publicador],
                tasks=[task_coordenacao, task_pesquisa, task_redacao, task_revisao, task_publicacao],
                verbose=True,
                process="sequential",
                memory=self.config.memory_enabled,
                max_iter=self.config.max_iterations
            )
            
            if progress_callback:
                progress_callback("Executando pesquisa colaborativa...", 0.5)
            
            # Executar pesquisa
            resultado = crew.kickoff()
            
            if progress_callback:
                progress_callback("Finalizando relatório...", 1.0)
            
            logger.info("Pesquisa CrewAI concluída com sucesso")
            
            return {
                "sucesso": True,
                "tema": tema_pesquisa,
                "resultado": str(resultado),
                "timestamp": datetime.now(),
                "agentes_utilizados": [
                    "Coordenador de Pesquisa",
                    "Pesquisador Especialista", 
                    "Redator Científico",
                    "Revisor Editorial",
                    "Gestor de Publicação"
                ],
                "metodologia": "Busca vetorial + Análise colaborativa",
                "total_agentes": 5,
                "total_tarefas": 5
            }
            
        except Exception as e:
            error_msg = f"Erro na execução CrewAI: {str(e)}"
            logger.error(error_msg)
            
            return {
                "sucesso": False,
                "erro": error_msg,
                "tema": tema_pesquisa,
                "timestamp": datetime.now()
            }
    
    def get_system_status(self) -> Dict[str, Any]:
        """Obtém status completo do sistema"""
        
        try:
            # Status do banco
            db_stats = self.db_service.get_database_stats()
            
            # Status da OpenAI
            try:
                # Teste simples da API
                self.openai_client.embeddings.create(
                    model="text-embedding-ada-002",
                    input="teste"
                )
                openai_status = "conectado"
            except Exception as e:
                openai_status = f"erro: {str(e)}"
            
            return {
                "database": db_stats,
                "openai": {"status": openai_status},
                "config": {
                    "top_k": self.config.top_k,
                    "memory_enabled": self.config.memory_enabled,
                    "max_iterations": self.config.max_iterations
                },
                "timestamp": datetime.now()
            }
            
        except Exception as e:
            logger.error(f"Erro ao obter status: {e}")
            return {
                "erro": str(e),
                "timestamp": datetime.now()
            }

# === Factory para criação do serviço ===
def create_crewai_service() -> Optional[CrewAIService]:
    """Factory function para criar serviço CrewAI"""
    
    try:
        # Carregar configurações
        load_dotenv()
        
        config = CrewAIConfig(
            openai_api_key=os.getenv("OPENAI_API_KEY"),
            database_url=os.getenv("DATABASE_URL"),
            top_k=int(os.getenv("TOP_K", 5)),
            schema_name=os.getenv("SCHEMA_NAME", "docs_pdf"),
            table_name=os.getenv("TABLE_NAME", "documentos")
        )
        
        # Validar configurações essenciais
        if not config.openai_api_key:
            raise ValueError("OPENAI_API_KEY não encontrada no .env")
        
        if not config.database_url:
            raise ValueError("DATABASE_URL não encontrada no .env")
        
        return CrewAIService(config)
        
    except Exception as e:
        logger.error(f"Erro ao criar CrewAI Service: {e}")
        return None

# === Função de conveniência para uso simples ===
def execute_simple_research(tema: str, progress_callback: Optional[Callable] = None) -> Dict[str, Any]:
    """Função simples para executar pesquisa sem instanciar serviço"""
    
    service = create_crewai_service()
    if not service:
        return {
            "sucesso": False,
            "erro": "Não foi possível inicializar o serviço CrewAI",
            "tema": tema,
            "timestamp": datetime.now()
        }
    
    return service.execute_research(tema, progress_callback)
