import streamlit as st
import sqlite3
import pandas as pd
from fpdf import FPDF
from datetime import datetime
import tempfile

# --- CONFIGURAÇÃO DA PÁGINA ---
st.set_page_config(page_title="Gestão Societária Digital", layout="wide")

# --- BANCO DE DADOS (SQLite) ---
def init_db():
    conn = sqlite3.connect('societario.db')
    c = conn.cursor()
    # Tabela Empresa
    c.execute('''CREATE TABLE IF NOT EXISTS empresa 
                 (id INTEGER PRIMARY KEY, razao_social TEXT, cnpj TEXT, nire TEXT, endereco TEXT)''')
    # Tabela Registros
    c.execute('''CREATE TABLE IF NOT EXISTS registros 
                 (id INTEGER PRIMARY KEY, data TEXT, nome TEXT, tipo TEXT, classe TEXT, qtd INTEGER, operacao TEXT, valor REAL)''')
    # Tabela Transferencias
    c.execute('''CREATE TABLE IF NOT EXISTS transferencias 
                 (id INTEGER PRIMARY KEY, data TEXT, cedente TEXT, cessionario TEXT, qtd INTEGER, tipo TEXT, valor REAL)''')
    conn.commit()
    return conn

conn = init_db()

# --- CLASSE GERADORA DE PDF ---
class PDFGenerator(FPDF):
    def __init__(self, empresa_dados, titulo):
        super().__init__(orientation='L', unit='mm', format='A4')
        self.empresa = empresa_dados
        self.titulo = titulo
    
    def header(self):
        self.set_font('Arial', 'B', 12)
        self.cell(0, 10, f"{self.empresa['razao_social']} - CNPJ: {self.empresa['cnpj']}", 0, 1, 'C')
        self.set_font('Arial', 'I', 10)
        self.cell(0, 10, self.titulo, 0, 1, 'C')
        self.line(10, 30, 287, 30)
        self.ln(10)
    
    def footer(self):
        self.set_y(-15)
        self.set_font('Arial', 'I', 8)
        self.cell(0, 10, f'Pagina {self.page_no()}', 0, 0, 'C')

def gerar_pdf_registro(df_registros, dados_empresa):
    pdf = PDFGenerator(dados_empresa, "LIVRO DE REGISTRO DE AÇÕES NOMINATIVAS")
    pdf.add_page()
    
    # Termo de Abertura Simplificado
    pdf.set_font('Arial', 'B', 12)
    pdf.cell(0, 10, "TERMO DE ABERTURA", 0, 1, 'L')
    pdf.set_font('Arial', '', 10)
    pdf.multi_cell(0, 5, f"Livro destinado ao registro de acoes da empresa {dados_empresa['razao_social']}, NIRE {dados_empresa['nire']}.")
    pdf.ln(10)

    # Tabela
    headers = ["Data", "Acionista", "Tipo", "Classe", "Qtd", "Operacao", "Valor"]
    widths = [25, 80, 20, 20, 25, 60, 40]
    
    pdf.set_fill_color(200, 220, 255)
    pdf.set_font('Arial', 'B', 9)
    for i, h in enumerate(headers):
        pdf.cell(widths[i], 10, h, 1, 0, 'C', fill=True)
    pdf.ln()
    
    pdf.set_font('Arial', '', 9)
    for _, row in df_registros.iterrows():
        pdf.cell(widths[0], 10, str(row['data']), 1)
        pdf.cell(widths[1], 10, str(row['nome']), 1)
        pdf.cell(widths[2], 10, str(row['tipo']), 1)
        pdf.cell(widths[3], 10, str(row['classe']), 1)
        pdf.cell(widths[4], 10, str(row['qtd']), 1)
        pdf.cell(widths[5], 10, str(row['operacao']), 1)
        pdf.cell(widths[6], 10, f"R$ {row['valor']:,.2f}", 1)
        pdf.ln()

    # Salvar em temp para download
    temp_file = tempfile.NamedTemporaryFile(delete=False, suffix=".pdf")
    pdf.output(temp_file.name)
    return temp_file.name

# --- INTERFACE DO SISTEMA ---
st.title("📚 Sistema de Gestão Societária Online")

# Sidebar - Cadastro da Empresa
st.sidebar.header("Configuração da Empresa")
with st.sidebar.form("form_empresa"):
    razao = st.text_input("Razão Social")
    cnpj_in = st.text_input("CNPJ")
    nire_in = st.text_input("NIRE")
    end_in = st.text_input("Endereço Completo")
    submitted_empresa = st.form_submit_button("Salvar Dados da Empresa")
    
    if submitted_empresa:
        c = conn.cursor()
        # Limpa anterior e salva novo (simplificação para exemplo)
        c.execute("DELETE FROM empresa")
        c.execute("INSERT INTO empresa (razao_social, cnpj, nire, endereco) VALUES (?,?,?,?)", 
                  (razao, cnpj_in, nire_in, end_in))
        conn.commit()
        st.sidebar.success("Empresa Salva!")

# Carregar dados da empresa
df_empresa = pd.read_sql("SELECT * FROM empresa", conn)
empresa_atual = df_empresa.iloc[0].to_dict() if not df_empresa.empty else None

if not empresa_atual:
    st.warning("⚠️ Por favor, cadastre a empresa no menu lateral para começar.")
else:
    st.info(f"Gerenciando: **{empresa_atual['razao_social']}** | CNPJ: {empresa_atual['cnpj']}")

    tab1, tab2 = st.tabs(["📖 Livro de Registro", "🔄 Livro de Transferência"])

    # --- TAB 1: REGISTRO DE AÇÕES ---
    with tab1:
        st.subheader("Lançar Nova Ação / Subscrição")
        with st.form("form_registro"):
            col1, col2, col3 = st.columns(3)
            data_reg = col1.date_input("Data do Registro")
            nome_ac = col2.text_input("Nome do Acionista")
            operacao = col3.selectbox("Operação", ["Subscrição Inicial", "Aumento de Capital", "Bonificação", "Conversão"])
            
            col4, col5, col6, col7 = st.columns(4)
            tipo_acao = col4.selectbox("Tipo", ["ON", "PN"])
            classe = col5.text_input("Classe", value="Única")
            qtd = col6.number_input("Quantidade", min_value=1, step=1)
            valor = col7.number_input("Valor Total (R$)", min_value=0.0)
            
            submit_reg = st.form_submit_button("Adicionar Registro")
            
            if submit_reg:
                c = conn.cursor()
                c.execute("INSERT INTO registros (data, nome, tipo, classe, qtd, operacao, valor) VALUES (?,?,?,?,?,?,?)",
                          (data_reg.strftime('%d/%m/%Y'), nome_ac, tipo_acao, classe, qtd, operacao, valor))
                conn.commit()
                st.success("Registro adicionado!")
                st.rerun()

        st.divider()
        st.subheader("Visualização do Livro")
        df_reg = pd.read_sql("SELECT * FROM registros", conn)
        st.dataframe(df_reg, use_container_width=True)

        if not df_reg.empty:
            caminho_pdf = gerar_pdf_registro(df_reg, empresa_atual)
            with open(caminho_pdf, "rb") as pdf_file:
                st.download_button(
                    label="📥 Baixar Livro de Registro em PDF (Oficial)",
                    data=pdf_file,
                    file_name="Livro_Registro_Acoes.pdf",
                    mime="application/pdf"
                )

    # --- TAB 2: TRANSFERÊNCIAS (Exemplo Simplificado) ---
    with tab2:
        st.write("Funcionalidade similar à aba anterior, focada em Cedente/Cessionário.")
        # A lógica seria idêntica à TAB 1, apenas mudando os campos do formulário e a tabela SQL.