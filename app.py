# streamlit_frontend.py
"""
Frontend Streamlit - Interface de usuário separada da lógica de negócio
Responsável apenas pela apresentação e interação com o usuário
"""

# -*- coding: utf-8 -*-
import os
import sys

# Configurar encoding para Windows
if sys.platform.startswith('win'):
    os.environ['PYTHONIOENCODING'] = 'utf-8'

import streamlit as st
import time
from datetime import datetime
import json
from typing import Dict, Any, Optional

# Configuração da página
st.set_page_config(
    page_title="Sistema de Pesquisa IA - CrewAI",
    page_icon="🧠",
    layout="wide",
    initial_sidebar_state="expanded",
    menu_items={
        'Get Help': None,
        'Report a bug': None,
        'About': "Sistema de Pesquisa IA com CrewAI - Agentes Colaborativos"
    }
)

# Import do serviço de backend (separado)
try:
    from crewai_service import create_crewai_service, execute_simple_research
    BACKEND_DISPONIVEL = True
except ImportError as e:
    st.error(f"❌ Erro ao importar serviço backend: {e}")
    BACKEND_DISPONIVEL = False

# CSS e estilos
st.markdown("""
<style>
    .main-header {
        text-align: center;
        padding: 2.5rem 0;
        background: linear-gradient(135deg, #667eea 0%, #764ba2 50%, #f093fb 100%);
        color: white;
        margin: -1rem -1rem 2rem -1rem;
        border-radius: 0 0 25px 25px;
        box-shadow: 0 4px 6px rgba(0,0,0,0.1);
    }
    
    .agent-card {
        background: linear-gradient(135deg, #f8f9fa 0%, #e9ecef 100%);
        padding: 1.2rem;
        border-radius: 12px;
        border-left: 5px solid #667eea;
        margin: 0.8rem 0;
        transition: transform 0.2s;
        box-shadow: 0 2px 4px rgba(0,0,0,0.05);
    }
    
    .agent-card:hover {
        transform: translateY(-2px);
        box-shadow: 0 4px 8px rgba(0,0,0,0.1);
    }
    
    .progress-container {
        background: #f8f9fa;
        padding: 1.5rem;
        border-radius: 12px;
        border: 1px solid #e9ecef;
        margin: 1rem 0;
    }
    
    .resultado-card {
        background: linear-gradient(135deg, #ffffff 0%, #f8f9fa 100%);
        padding: 2rem;
        border-radius: 15px;
        border: 2px solid #667eea;
        margin: 1.5rem 0;
        box-shadow: 0 6px 12px rgba(0,0,0,0.1);
    }
    
    .metric-card {
        background: white;
        padding: 1rem;
        border-radius: 10px;
        border-left: 4px solid #28a745;
        box-shadow: 0 2px 4px rgba(0,0,0,0.05);
        margin: 0.5rem 0;
        text-align: center;
    }
    
    .status-card {
        padding: 1rem;
        border-radius: 10px;
        margin: 0.5rem 0;
        text-align: center;
    }
    
    .status-success {
        background: #d4edda;
        color: #155724;
        border: 1px solid #c3e6cb;
    }
    
    .status-warning {
        background: #fff3cd;
        color: #856404;
        border: 1px solid #ffeaa7;
    }
    
    .status-error {
        background: #f8d7da;
        color: #721c24;
        border: 1px solid #f5c6cb;
    }
    
    .download-section {
        background: #f0f8ff;
        padding: 1.5rem;
        border-radius: 12px;
        border: 1px solid #cce7ff;
        margin: 1rem 0;
    }
    
    .info-panel {
        background: linear-gradient(135deg, #e3f2fd 0%, #bbdefb 100%);
        padding: 1.5rem;
        border-radius: 12px;
        border-left: 5px solid #2196f3;
        margin: 1rem 0;
    }
    
    .workflow-step {
        background: #e8f5e8;
        padding: 0.8rem;
        border-radius: 8px;
        margin: 0.5rem 0;
        border-left: 3px solid #4caf50;
    }
    
    .tech-badge {
        display: inline-block;
        background: #667eea;
        color: white;
        padding: 0.3rem 0.8rem;
        border-radius: 15px;
        font-size: 0.8rem;
        margin: 0.2rem;
    }
</style>
""", unsafe_allow_html=True)

class FrontendState:
    """Gerenciador de estado da interface"""
    
    @staticmethod
    def init_session_state():
        """Inicializa estado da sessão"""
        if 'historico_pesquisas' not in st.session_state:
            st.session_state.historico_pesquisas = []
        
        if 'tema_atual' not in st.session_state:
            st.session_state.tema_atual = ""
        
        if 'configuracoes' not in st.session_state:
            st.session_state.configuracoes = {
                'incluir_detalhes': True,
                'salvar_historico': True,
                'formato_relatorio': 'Estruturado'
            }
    
    @staticmethod
    def add_to_history(resultado: Dict[str, Any]):
        """Adiciona resultado ao histórico"""
        if st.session_state.configuracoes['salvar_historico']:
            st.session_state.historico_pesquisas.append(resultado)
            # Manter apenas últimas 10 pesquisas
            if len(st.session_state.historico_pesquisas) > 10:
                st.session_state.historico_pesquisas = st.session_state.historico_pesquisas[-10:]

class SidebarComponents:
    """Componentes da sidebar"""
    
    @staticmethod
    def render_agent_info():
        """Renderiza informações dos agentes"""
        st.markdown("### 🤖 Equipe de Agentes IA")
        
        agentes = [
            {
                "nome": "👨‍💼 Coordenador de Pesquisa",
                "descricao": "Define estratégia e coordena equipe",
                "especialidade": "Gestão de projetos de pesquisa"
            },
            {
                "nome": "🔍 Pesquisador Especialista", 
                "descricao": "Busca vetorial avançada PostgreSQL",
                "especialidade": "Recuperação de informação"
            },
            {
                "nome": "✍️ Redator Científico",
                "descricao": "Cria relatórios estruturados",
                "especialidade": "Comunicação técnica"
            },
            {
                "nome": "📝 Revisor Editorial",
                "descricao": "Aprimora qualidade e clareza",
                "especialidade": "Edição e linguística"
            },
            {
                "nome": "📢 Gestor de Publicação",
                "descricao": "Finaliza apresentação profissional", 
                "especialidade": "Formatação e apresentação"
            }
        ]
        
        for agente in agentes:
            st.markdown(f"""
            <div class="agent-card">
                <strong>{agente['nome']}</strong><br>
                <span style="color: #666;">{agente['descricao']}</span><br>
                <small><em>{agente['especialidade']}</em></small>
            </div>
            """, unsafe_allow_html=True)
    
    @staticmethod
    def render_system_status():
        """Renderiza status do sistema"""
        st.markdown("### 📊 Status do Sistema")
        
        if not BACKEND_DISPONIVEL:
            st.markdown("""
            <div class="status-card status-error">
                ❌ Backend indisponível
            </div>
            """, unsafe_allow_html=True)
            return
        
        # Tentar obter status do backend
        try:
            service = create_crewai_service()
            if service:
                status = service.get_system_status()
                
                # Status do banco
                db_stats = status.get('database', {})
                if db_stats.get('status') == 'conectado':
                    st.markdown(f"""
                    <div class="status-card status-success">
                        ✅ PostgreSQL: {db_stats.get('com_embedding', 0)} documentos
                    </div>
                    """, unsafe_allow_html=True)
                else:
                    st.markdown("""
                    <div class="status-card status-error">
                        ❌ PostgreSQL: Erro de conexão
                    </div>
                    """, unsafe_allow_html=True)
                
                # Status da OpenAI
                openai_status = status.get('openai', {}).get('status', 'erro')
                if openai_status == 'conectado':
                    st.markdown("""
                    <div class="status-card status-success">
                        ✅ OpenAI: API ativa
                    </div>
                    """, unsafe_allow_html=True)
                else:
                    st.markdown("""
                    <div class="status-card status-error">
                        ❌ OpenAI: Erro na API
                    </div>
                    """, unsafe_allow_html=True)
                
                # Status do CrewAI
                st.markdown("""
                <div class="status-card status-success">
                    ✅ CrewAI: 5 agentes ativos
                </div>
                """, unsafe_allow_html=True)
                
            else:
                st.markdown("""
                <div class="status-card status-error">
                    ❌ Serviço não inicializado
                </div>
                """, unsafe_allow_html=True)
                
        except Exception as e:
            st.markdown(f"""
            <div class="status-card status-error">
                ❌ Erro: {str(e)[:30]}...
            </div>
            """, unsafe_allow_html=True)
    
    @staticmethod
    def render_configurations():
        """Renderiza configurações"""
        st.markdown("### ⚙️ Configurações")
        
        # Configurações da pesquisa
        with st.expander("🔧 Opções de Pesquisa"):
            st.session_state.configuracoes['incluir_detalhes'] = st.checkbox(
                "Incluir detalhes técnicos", 
                value=st.session_state.configuracoes['incluir_detalhes']
            )
            
            st.session_state.configuracoes['salvar_historico'] = st.checkbox(
                "Salvar no histórico",
                value=st.session_state.configuracoes['salvar_historico']
            )
            
            st.session_state.configuracoes['formato_relatorio'] = st.selectbox(
                "Formato do relatório",
                ["Estruturado", "Resumido", "Detalhado"],
                index=["Estruturado", "Resumido", "Detalhado"].index(
                    st.session_state.configuracoes['formato_relatorio']
                )
            )
    
    @staticmethod
    def render_history():
        """Renderiza histórico de pesquisas"""
        if st.session_state.historico_pesquisas:
            st.markdown("### 📚 Histórico Recente")
            
            for i, pesquisa in enumerate(reversed(st.session_state.historico_pesquisas[-5:])):
                with st.expander(f"🔍 {pesquisa['tema'][:30]}..."):
                    st.write(f"**Data:** {pesquisa['timestamp'].strftime('%d/%m %H:%M')}")
                    
                    if pesquisa.get('sucesso'):
                        st.success("✅ Concluída com sucesso")
                        if st.button(f"🔄 Repetir pesquisa", key=f"repeat_{i}"):
                            st.session_state.tema_atual = pesquisa['tema']
                            st.rerun()
                    else:
                        st.error("❌ Erro na execução")
                        st.caption(f"Erro: {pesquisa.get('erro', 'N/A')[:50]}...")

class MainComponents:
    """Componentes da área principal"""
    
    @staticmethod
    def render_header():
        """Renderiza cabeçalho principal"""
        st.markdown("""
        <div class="main-header">
            <h1>🧠 Sistema de Pesquisa IA</h1>
            <h3>Agentes Colaborativos + Busca Vetorial Avançada</h3>
            <p>Pesquisa inteligente com equipe especializada de 5 agentes IA</p>
        </div>
        """, unsafe_allow_html=True)
    
    @staticmethod
    def render_research_form():
        """Renderiza formulário de pesquisa"""
        st.markdown("### 🎯 Nova Pesquisa Colaborativa")
        
        with st.form("form_pesquisa_principal", clear_on_submit=False):
            # Campo principal
            tema_pesquisa = st.text_input(
                "📝 Tema da Pesquisa",
                value=st.session_state.tema_atual,
                placeholder="Ex: Impactos das mudanças climáticas na biodiversidade amazônica",
                help="Descreva o tema que você deseja pesquisar. A equipe de agentes IA irá colaborar para encontrar e analisar documentos relevantes."
            )
            
            # Opções em colunas
            col1, col2 = st.columns(2)
            
            with col1:
                st.markdown("**🔍 Escopo da Pesquisa:**")
                escopo = st.selectbox(
                    "",
                    ["Abrangente", "Focado", "Exploratório"],
                    help="Abrangente: busca ampla; Focado: específico; Exploratório: descoberta"
                )
            
            with col2:
                st.markdown("**📊 Profundidade:**")
                profundidade = st.selectbox(
                    "",
                    ["Detalhada", "Resumida", "Executiva"],
                    help="Detalhada: análise completa; Resumida: síntese; Executiva: pontos-chave"
                )
            
            # Botões de ação
            st.markdown("---")
            col_btn1, col_btn2, col_btn3, col_btn4 = st.columns(4)
            
            with col_btn1:
                executar = st.form_submit_button("🚀 Executar Pesquisa", type="primary")
            
            with col_btn2:
                exemplo = st.form_submit_button("💡 Usar Exemplo")
            
            with col_btn3:
                validar = st.form_submit_button("✔️ Validar Tema")
            
            with col_btn4:
                limpar = st.form_submit_button("🧹 Limpar")
        
        return tema_pesquisa, escopo, profundidade, executar, exemplo, validar, limpar
    
    @staticmethod
    def render_example_themes():
        """Renderiza temas de exemplo"""
        st.markdown("### 💡 Temas de Exemplo")
        
        exemplos = [
            {
                "titulo": "🌿 Sustentabilidade Ambiental",
                "descricao": "Tecnologias sustentáveis e economia circular",
                "tema": "Tecnologias de sustentabilidade ambiental e economia circular"
            },
            {
                "titulo": "🌡️ Mudanças Climáticas", 
                "descricao": "Impactos na agricultura e biodiversidade",
                "tema": "Impactos das mudanças climáticas na agricultura e biodiversidade"
            },
            {
                "titulo": "⚡ Energia Renovável",
                "descricao": "Implementação no Brasil e desafios",
                "tema": "Implementação de energia renovável no Brasil e principais desafios"
            },
            {
                "titulo": "🏛️ Políticas Públicas",
                "descricao": "Desenvolvimento sustentável e meio ambiente",
                "tema": "Políticas públicas para desenvolvimento sustentável e conservação ambiental"
            }
        ]
        
        cols = st.columns(2)
        
        for i, exemplo in enumerate(exemplos):
            with cols[i % 2]:
                if st.button(f"{exemplo['titulo']}", help=exemplo['descricao'], key=f"ex_{i}"):
                    st.session_state.tema_atual = exemplo['tema']
                    st.rerun()
    
    @staticmethod
    def render_how_it_works():
        """Renderiza explicação do funcionamento"""
        st.markdown("### ℹ️ Como Funciona")
        
        st.markdown("""
        <div class="info-panel">
            <strong>🎯 Processo Colaborativo em 5 Etapas:</strong>
        </div>
        """, unsafe_allow_html=True)
        
        etapas = [
            ("1️⃣ Coordenação", "Define estratégia e escopo da pesquisa"),
            ("2️⃣ Pesquisa", "Busca vetorial avançada na base PostgreSQL"),
            ("3️⃣ Redação", "Cria relatório estruturado e científico"),
            ("4️⃣ Revisão", "Aprimora qualidade e clareza do conteúdo"),
            ("5️⃣ Publicação", "Finaliza formatação profissional")
        ]
        
        for etapa, descricao in etapas:
            st.markdown(f"""
            <div class="workflow-step">
                <strong>{etapa}</strong><br>
                <span style="color: #666;">{descricao}</span>
            </div>
            """, unsafe_allow_html=True)
        
        # Tecnologias utilizadas
        st.markdown("### 🔧 Stack Tecnológico")
        
        tecnologias = [
            "CrewAI", "PostgreSQL", "pgvector", "OpenAI", "Streamlit", "Python"
        ]
        
        tech_html = "".join([f'<span class="tech-badge">{tech}</span>' for tech in tecnologias])
        st.markdown(tech_html, unsafe_allow_html=True)
    
    @staticmethod
    def render_progress_tracking(status_text: str, progress_value: float):
        """Renderiza acompanhamento de progresso"""
        st.markdown("### 🔄 Pesquisa em Andamento")
        
        st.markdown(f"""
        <div class="progress-container">
            <h4>🤖 Agentes Trabalhando em Equipe</h4>
            <p><strong>Status atual:</strong> {status_text}</p>
        </div>
        """, unsafe_allow_html=True)
        
        # Barra de progresso
        progress_bar = st.progress(progress_value)
        
        # Indicadores de etapa
        etapas = ["Coordenação", "Pesquisa", "Redação", "Revisão", "Publicação"]
        cols = st.columns(5)
        
        for i, (col, etapa) in enumerate(zip(cols, etapas)):
            with col:
                if progress_value > i * 0.2:
                    st.markdown(f"✅ {etapa}")
                else:
                    st.markdown(f"⏳ {etapa}")
        
        return progress_bar
    
    @staticmethod
    def render_results(resultado: Dict[str, Any]):
        """Renderiza resultados da pesquisa"""
        if resultado.get("sucesso"):
            MainComponents._render_success_results(resultado)
        else:
            MainComponents._render_error_results(resultado)
    
    @staticmethod
    def _render_success_results(resultado: Dict[str, Any]):
        """Renderiza resultados de sucesso"""
        st.markdown("### ✅ Pesquisa Concluída com Sucesso!")
        
        # Métricas principais
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.markdown("""
            <div class="metric-card">
                <h3>🎯</h3>
                <p><strong>Tema</strong></p>
                <p>Processado</p>
            </div>
            """, unsafe_allow_html=True)
        
        with col2:
            agentes_count = len(resultado.get("agentes_utilizados", []))
            st.markdown(f"""
            <div class="metric-card">
                <h3>🤖</h3>
                <p><strong>Agentes</strong></p>
                <p>{agentes_count} Ativos</p>
            </div>
            """, unsafe_allow_html=True)
        
        with col3:
            st.markdown("""
            <div class="metric-card">
                <h3>⏱️</h3>
                <p><strong>Status</strong></p>
                <p>Concluído</p>
            </div>
            """, unsafe_allow_html=True)
        
        with col4:
            metodologia = resultado.get("metodologia", "N/A")
            st.markdown(f"""
            <div class="metric-card">
                <h3>🔬</h3>
                <p><strong>Método</strong></p>
                <p>{metodologia}</p>
            </div>
            """, unsafe_allow_html=True)
        
        # Resultado principal
        st.markdown("### 📋 Relatório Final")
        
        resultado_texto = resultado['resultado']
        timestamp = resultado['timestamp'].strftime('%d/%m/%Y às %H:%M')
        agentes = ', '.join(resultado.get('agentes_utilizados', []))
        
        st.markdown(f"""
        <div class="resultado-card">
            <h4>🎯 {resultado['tema']}</h4>
            <p><strong>📅 Data:</strong> {timestamp}</p>
            <p><strong>🤖 Agentes:</strong> {agentes}</p>
            <p><strong>🔬 Metodologia:</strong> {resultado.get('metodologia', 'Busca vetorial colaborativa')}</p>
            <hr>
            <div style="white-space: pre-wrap; line-height: 1.8; font-size: 1.1em;">
            {resultado_texto}
            </div>
        </div>
        """, unsafe_allow_html=True)
        
        # Seção de downloads
        MainComponents._render_download_section(resultado)
        
        # Ações adicionais
        MainComponents._render_action_buttons()
    
    @staticmethod
    def _render_error_results(resultado: Dict[str, Any]):
        """Renderiza resultados de erro"""
        st.markdown("### ❌ Erro na Pesquisa")
        
        erro = resultado.get('erro', 'Erro desconhecido')
        timestamp = resultado['timestamp'].strftime('%d/%m/%Y às %H:%M')
        
        st.markdown(f"""
        <div class="status-card status-error">
            <h4>❌ Erro Encontrado</h4>
            <p><strong>Descrição:</strong> {erro}</p>
            <p><strong>Tema:</strong> {resultado.get('tema', 'N/A')}</p>
            <p><strong>Horário:</strong> {timestamp}</p>
        </div>
        """, unsafe_allow_html=True)
        
        # Soluções sugeridas
        with st.expander("🔧 Soluções Sugeridas"):
            st.markdown("""
            **Possíveis causas e soluções:**
            
            1. **🔌 Problema de conexão:**
               - Verifique se PostgreSQL está rodando
               - Confirme configurações no arquivo .env
            
            2. **🤖 Erro na API:**
               - Verifique sua API key da OpenAI
               - Confirme se há créditos disponíveis
            
            3. **📊 Base de dados:**
               - Confirme se existem documentos na base
               - Verifique se embeddings foram gerados
            
            4. **🎯 Tema da pesquisa:**
               - Tente um tema mais específico
               - Use palavras-chave diferentes
            
            5. **🔄 Sistema:**
               - Reinicie a aplicação
               - Verifique logs do sistema
            """)
        
        # Botão para nova tentativa
        if st.button("🔄 Tentar Novamente", type="primary"):
            st.rerun()
    
    @staticmethod
    def _render_download_section(resultado: Dict[str, Any]):
        """Renderiza seção de downloads"""
        st.markdown("### 💾 Opções de Download")
        
        st.markdown("""
        <div class="download-section">
            <h4>📥 Baixar Relatório</h4>
            <p>Escolha o formato desejado para download do relatório completo:</p>
        </div>
        """, unsafe_allow_html=True)
        
        col1, col2, col3 = st.columns(3)
        
        # Preparar conteúdo
        resultado_texto = resultado['resultado']
        timestamp = resultado['timestamp']
        tema = resultado['tema']
        agentes = resultado.get('agentes_utilizados', [])
        
        # TXT
        with col1:
            txt_content = f"""RELATÓRIO DE PESQUISA IA - CREWAI
{'='*60}

TEMA: {tema}
DATA: {timestamp.strftime('%d/%m/%Y às %H:%M')}
AGENTES: {', '.join(agentes)}
METODOLOGIA: {resultado.get('metodologia', 'Busca vetorial colaborativa')}

{'='*60}
RESULTADO:
{'='*60}

{resultado_texto}

{'='*60}
Gerado pelo Sistema de Pesquisa IA com CrewAI
Agentes Colaborativos + Busca Vetorial PostgreSQL
"""
            st.download_button(
                "📄 Baixar TXT",
                txt_content,
                file_name=f"pesquisa_crewai_{timestamp.strftime('%Y%m%d_%H%M')}.txt",
                mime="text/plain",
                use_container_width=True
            )
        
        # JSON
        with col2:
            json_content = json.dumps({
                "metadata": {
                    "tema": tema,
                    "timestamp": timestamp.isoformat(),
                    "sistema": "CrewAI Pesquisa IA",
                    "versao": "2.0"
                },
                "execucao": {
                    "agentes_utilizados": agentes,
                    "metodologia": resultado.get('metodologia', 'Busca vetorial colaborativa'),
                    "total_agentes": len(agentes),
                    "sucesso": resultado.get('sucesso', False)
                },
                "resultado": {
                    "conteudo": resultado_texto,
                    "tamanho_caracteres": len(resultado_texto),
                    "formato": "texto_estruturado"
                }
            }, indent=2, ensure_ascii=False)
            
            st.download_button(
                "📊 Baixar JSON", 
                json_content,
                file_name=f"pesquisa_crewai_{timestamp.strftime('%Y%m%d_%H%M')}.json",
                mime="application/json",
                use_container_width=True
            )
        
        # Markdown
        with col3:
            md_content = f"""# Relatório de Pesquisa IA - CrewAI

## 📋 Metadados

- **🎯 Tema:** {tema}
- **📅 Data:** {timestamp.strftime('%d/%m/%Y às %H:%M')}
- **🤖 Agentes:** {', '.join(agentes)}
- **🔬 Metodologia:** {resultado.get('metodologia', 'Busca vetorial colaborativa')}

---

## 📊 Resultado da Pesquisa

{resultado_texto}

---

## 🔧 Informações Técnicas

- **Sistema:** CrewAI Pesquisa IA v2.0
- **Tecnologias:** CrewAI + PostgreSQL + pgvector + OpenAI
- **Agentes ativos:** {len(agentes)}
- **Processo:** Colaborativo sequencial

---

*Relatório gerado automaticamente pelo Sistema de Pesquisa IA*
"""
            st.download_button(
                "📝 Baixar MD",
                md_content,
                file_name=f"pesquisa_crewai_{timestamp.strftime('%Y%m%d_%H%M')}.md",
                mime="text/markdown",
                use_container_width=True
            )
    
    @staticmethod
    def _render_action_buttons():
        """Renderiza botões de ação"""
        st.markdown("### 🔄 Próximas Ações")
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            if st.button("🔍 Nova Pesquisa", type="primary", use_container_width=True):
                st.session_state.tema_atual = ""
                st.rerun()
        
        with col2:
            if st.button("📚 Ver Histórico", type="secondary", use_container_width=True):
                if st.session_state.historico_pesquisas:
                    st.session_state.show_history = True
        
        with col3:
            if st.button("🔄 Repetir Pesquisa", type="secondary", use_container_width=True):
                st.rerun()

def main():
    """Função principal da interface"""
    
    # Inicializar estado
    FrontendState.init_session_state()
    
    # Verificar disponibilidade do backend
    if not BACKEND_DISPONIVEL:
        st.error("❌ Serviço backend não disponível. Verifique a instalação do crewai_service.py")
        st.stop()
    
    # Renderizar cabeçalho
    MainComponents.render_header()
    
    # Layout principal
    with st.sidebar:
        SidebarComponents.render_agent_info()
        SidebarComponents.render_system_status()
        SidebarComponents.render_configurations()
        SidebarComponents.render_history()
    
    # Área principal
    col_main, col_info = st.columns([2, 1])
    
    with col_main:
        # Formulário de pesquisa
        tema, escopo, profundidade, executar, exemplo, validar, limpar = MainComponents.render_research_form()
        
        # Tratar ações do formulário
        if exemplo:
            MainComponents.render_example_themes()
        
        if validar and tema.strip():
            if len(tema.strip()) >= 10:
                st.success("✅ Tema válido para pesquisa!")
            else:
                st.warning("⚠️ Tema muito curto. Use pelo menos 10 caracteres.")
        
        if limpar:
            st.session_state.tema_atual = ""
            st.rerun()
        
        # Executar pesquisa
        if executar and tema.strip():
            if len(tema.strip()) < 10:
                st.warning("⚠️ Por favor, insira um tema mais específico (mínimo 10 caracteres)")
            else:
                # Área de progresso
                st.markdown("---")
                
                # Callback de progresso
                progress_container = st.empty()
                status_container = st.empty()
                
                def update_progress(message: str, value: float):
                    with progress_container.container():
                        MainComponents.render_progress_tracking(message, value)
                
                # Executar pesquisa via backend
                with st.spinner("🧠 Iniciando equipe de agentes IA..."):
                    resultado = execute_simple_research(tema, update_progress)
                
                # Adicionar ao histórico
                FrontendState.add_to_history(resultado)
                
                # Mostrar resultados
                MainComponents.render_results(resultado)
    
    with col_info:
        MainComponents.render_how_it_works()
    
    # Footer
    st.markdown("---")
    st.markdown("""
    <div style="text-align: center; color: #666; padding: 2rem 0;">
        <p><strong>🧠 Sistema de Pesquisa IA v2.0</strong></p>
        <p>Arquitetura: Frontend (Streamlit) + Backend (CrewAI Service)</p>
        <p>Tecnologias: CrewAI • PostgreSQL • pgvector • OpenAI • Python</p>
    </div>
    """, unsafe_allow_html=True)

if __name__ == "__main__":
    main()